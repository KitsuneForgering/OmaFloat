// Convert a bounded SVG or PNG on stdin into a self-contained Omarchy template.
// Never copy markup, references or metadata from the input into the output.
#include <cairo.h>
#include <librsvg/rsvg.h>
#include <png.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#include <sys/resource.h>

enum { N = 112, S = N + 1, LIMIT = 8 * 1024 * 1024, COLORS = 5 };
static unsigned char input[LIMIT + 1], labels[N*N], edges[S*S];
static uint32_t pixels[N*N];
typedef struct { double r, g, b; } Color;
static Color samples[N*N], centers[COLORS];

typedef struct { size_t offset, size; } PngReader;

static cairo_status_t read_png(void *data, unsigned char *out, unsigned int length) {
    PngReader *reader = data;
    if (length > reader->size - reader->offset) return CAIRO_STATUS_READ_ERROR;
    memcpy(out, input + reader->offset, length);
    reader->offset += length;
    return CAIRO_STATUS_SUCCESS;
}

static int render(size_t size) {
    cairo_surface_t *dst = cairo_image_surface_create_for_data(
        (unsigned char *)pixels, CAIRO_FORMAT_ARGB32, N, N, N*4);
    cairo_t *cr = cairo_create(dst);
    int ok = 0;
    if (size >= 24 && !png_sig_cmp(input, 0, 8)) {
        unsigned w = png_get_uint_32(input+16), h = png_get_uint_32(input+20);
        if (!w || !h || w > 4096 || h > 4096) return 0;
        PngReader reader = {0, size};
        cairo_surface_t *src = cairo_image_surface_create_from_png_stream(read_png, &reader);
        double scale = N / fmax(w, h);
        cairo_translate(cr, (N-w*scale)/2, (N-h*scale)/2);
        cairo_scale(cr, scale, scale);
        cairo_set_source_surface(cr, src, 0, 0);
        cairo_pattern_set_filter(cairo_get_source(cr), CAIRO_FILTER_BEST);
        cairo_paint(cr);
        ok = cairo_surface_status(src) == CAIRO_STATUS_SUCCESS;
        cairo_surface_destroy(src);
    } else {
        // No base URI: librsvg cannot resolve external file references.
        RsvgHandle *svg = rsvg_handle_new_from_data(input, size, NULL);
        if (svg) {
            RsvgRectangle viewport = {0, 0, N, N};
            ok = rsvg_handle_render_document(svg, cr, &viewport, NULL);
            g_object_unref(svg);
        }
    }
    ok = ok && cairo_status(cr) == CAIRO_STATUS_SUCCESS;
    cairo_destroy(cr);
    cairo_surface_flush(dst);
    cairo_surface_destroy(dst);
    return ok;
}

static double distance(Color a, Color b) {
    double r=a.r-b.r, g=a.g-b.g, bl=a.b-b.b;
    return r*r + g*g + bl*bl;
}

static int by_light(const void *a, const void *b) {
    const Color *x=a, *y=b;
    double d = 0.299*(x->r-y->r) + 0.587*(x->g-y->g) + 0.114*(x->b-y->b);
    return (d>0) - (d<0);
}

// Farthest-point seeds retain small, contrasting details like a white letter.
static int quantize(void) {
    int count=0;
    for (int i=0; i<N*N; ++i) {
        uint32_t p=pixels[i];
        if ((p>>24)<100) continue;
        double u=255.0/(p>>24);
        samples[i]=(Color){((p>>16)&255)*u, ((p>>8)&255)*u, (p&255)*u};
        labels[i]=1;
        if (!count) centers[count++]=samples[i];
    }
    if (!count) return 0;
    for (int pass=0; pass<14; ++pass) {
        Color sums[COLORS]={0};
        int sizes[COLORS]={0}, far=0;
        double worst=0;
        for (int i=0; i<N*N; ++i) if (labels[i]) {
            int k=0;
            double best=distance(samples[i], centers[0]);
            for (int j=1; j<count; ++j) {
                double d=distance(samples[i], centers[j]);
                if (d<best) { k=j; best=d; }
            }
            labels[i]=k+1;
            if (best>worst) { worst=best; far=i; }
            sums[k].r+=samples[i].r;
            sums[k].g+=samples[i].g;
            sums[k].b+=samples[i].b;
            sizes[k]++;
        }
        if (pass==13) break;
        for (int k=0; k<count; ++k) if (sizes[k])
            centers[k]=(Color){sums[k].r/sizes[k],sums[k].g/sizes[k],sums[k].b/sizes[k]};
        if (count<COLORS && worst>55*55) centers[count++]=samples[far];
        qsort(centers, count, sizeof(Color), by_light);
    }
    return count;
}

// Cancel shared edges. Walk remaining directed boundaries clockwise, turning
// right at diagonal contacts. Even-odd filling preserves counters and holes.
static void trace(int label, const char *role) {
    static const int step[]={1,S,-1,-S};
    for (int i=0; i<N*N; ++i) if (labels[i]==label) {
        int p=i+i/N;
        if (i<N || labels[i-N]!=label) edges[p]|=1;
        if (i%N==N-1 || labels[i+1]!=label) edges[p+1]|=2;
        if (i>=N*(N-1) || labels[i+N]!=label) edges[p+S+1]|=4;
        if (i%N==0 || labels[i-1]!=label) edges[p+S]|=8;
    }
    printf("<path fill=\"{{ icon_%s }}\" stroke=\"{{ icon_%s }}\" d=\"",role,role);
    for (int start=0; start<S*S; ++start) while (edges[start]) {
        int p=start, dir=0;
        while (!(edges[p] & (1<<dir))) dir++;
        printf("M%d %d",p%S,p/S);
        do {
            edges[p]&=~(1<<dir);
            p+=step[dir];
            if (p==start) break;
            if (edges[p] & (1<<dir)) continue;
            if (dir%2) printf("V%d",p/S); else printf("H%d",p%S);
            dir=(dir+((edges[p] & (1<<((dir+1)%4))) ? 1 : 3))%4;
        } while (p!=start);
        putchar('Z');
    }
    puts("\"/>");
}

int main(void) {
    struct rlimit cap={512*1024*1024,512*1024*1024};
    if (setrlimit(RLIMIT_AS,&cap)) return 1;
    size_t size=fread(input,1,sizeof input,stdin);
    if (!size || size>LIMIT || ferror(stdin) || !render(size)) return 1;
    int n=quantize();
    if (!n) return 1;
    const char *roles[]={"body","main_end","main","mark","paper"};
    puts("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"512\" height=\"512\" viewBox=\"-6 -6 124 124\">"
         "<g fill-rule=\"evenodd\" stroke-width=\"0.55\" stroke-linejoin=\"round\">");
    for (int i=0; i<n; ++i) trace(i+1,roles[n==1 ? 2 : (i*4)/(n-1)]);
    puts("</g></svg>");
    return 0;
}
