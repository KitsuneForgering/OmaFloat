"""Finished build outputs only. The installer holds the state lock."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile


def fingerprint(root, paths, cutoff=None):
    result = {}
    for name in paths:
        path = root / name
        if (not path.is_file() or path.is_symlink()
                or any((root / parent).is_symlink() for parent in Path(name).parents)):
            raise ValueError(f"Invalid build artifact: {path}")
        stat = path.stat()
        if not stat.st_size:
            raise ValueError(f"Empty build artifact: {path}")
        if cutoff is not None and stat.st_ctime_ns > cutoff:
            raise ValueError(f"Modified build artifact: {path}")
        with path.open("rb") as stream:
            result[name] = [hashlib.file_digest(stream, "sha256").hexdigest(), stat.st_mode]
    return result


def copy_outputs(source, dest, paths):
    for name in paths:
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / name, dest / name)


class BuildCache:
    def __init__(self, store, profile, abi, project):
        self.root = store / "build-cache"
        self.profile = profile
        self.abi = abi
        self.project = project

    def legacy_profiles(self, name, optional):
        # Earlier installers kept completed builds only in the rollback backup.
        for backup in self.root.parent.glob("backup-*"):
            profile = backup / "after/profile"
            inventory = backup / "inventory.json"
            try:
                if backup.is_symlink() or profile.parent.is_symlink() or profile.is_symlink():
                    continue
                info = json.loads(inventory.read_text())
                if (not isinstance(info, dict) or "build_cache" in info
                        or info["hyprland"]["abiHash"] != self.abi
                        or json.loads((profile / "abi.json").read_text())["abi"] != self.abi):
                    continue
                if optional:
                    if info["integrations"][name] is not None:
                        continue
                    lock = self.project / "profile/integrations.lock"
                else:
                    lock = self.project / "plugins.lock"
                if (backup / lock.name).read_bytes() == lock.read_bytes():
                    yield profile, inventory.stat().st_mtime_ns
            except (OSError, ValueError, KeyError, TypeError):
                continue

    def component(self, name, method, repo, revision, outputs, *, optional=False):
        abi = self.abi if not optional and method in ("make", "cmake") else None
        key = dict(version=1, machine=os.uname().machine, method=method, repo=repo,
                   revision=revision, abi=abi)
        return Component(self, name, key, outputs, optional)


class Component:
    def __init__(self, cache, name, key, outputs, optional):
        self.cache = cache
        self.name = name
        self.entry = cache.root / name
        self.key = key
        self.outputs = outputs
        self.optional = optional

    def reuse(self):
        if self.entry.exists():
            try:
                manifest = json.loads((self.entry / "manifest.json").read_text())
                if (manifest["key"] != self.key or
                        manifest["files"] != fingerprint(self.entry, self.outputs)):
                    return False
            except (OSError, ValueError, KeyError, TypeError):
                return False
            copy_outputs(self.entry, self.cache.profile, self.outputs)
        else:
            for profile, cutoff in self.cache.legacy_profiles(self.name, self.optional):
                try:
                    fingerprint(profile, self.outputs, cutoff)
                    executables = self.outputs[:1] if self.optional or self.key["method"] == "go" else self.outputs[1:]
                    if not all(os.access(profile / path, os.X_OK) for path in executables):
                        continue
                except (OSError, ValueError):
                    continue
                copy_outputs(profile, self.cache.profile, self.outputs)
                self.save()
                break
            else:
                return False
        print(f"Reusing {self.name}", flush=True)
        return True

    def save(self):
        self.cache.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=self.cache.root) as tmp:
            entry = Path(tmp) / "new"
            copy_outputs(self.cache.profile, entry, self.outputs)
            manifest = {"key": self.key, "files": fingerprint(entry, self.outputs)}
            (entry / "manifest.json").write_text(json.dumps(manifest))
            if os.path.lexists(self.entry):
                self.entry.rename(Path(tmp) / "old")
            entry.rename(self.entry)
