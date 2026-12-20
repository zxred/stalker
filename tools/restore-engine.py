#!/usr/bin/env python3
"""Install exact vendor packages from Flax itself. Never overwrite an existing tree."""
import hashlib, os, shutil, stat, subprocess, sys, tempfile, urllib.request, zipfile
from pathlib import Path, PurePosixPath
root = Path(__file__).resolve().parents[1]
state = root / ".flax-stage"
state.mkdir(exist_ok=True)
target = root / "engine/linux"
audit = [sys.executable, str(root / "tools/audit_repo.py")]
if target.exists():
    sys.exit(subprocess.run(audit, cwd=root).returncode)
base = "https://vps3.flaxengine.com/store/builds/Package_1_13_07015/"
archives = [
    ("FlaxEditorLinux.zip", "ee1406c35e0048ba11423e2ec52978d28e18da5fd02a42db96963ac3100b80fc", ""),
    ("Windows.zip", "01780dd721143092c31d42210835cb7868b38b02ba3b835db0b02ae981138e4c", "Source/Platforms/Windows")
]
with tempfile.TemporaryDirectory(dir=state) as d:
    d = Path(d)
    tree = d / "tree"
    for filename, sha, dest in archives:
        pkg = state / filename
        if not pkg.exists():
            pkg = d / filename
            with urllib.request.urlopen(base+filename, timeout=90) as s, pkg.open("wb") as w: shutil.copyfileobj(s,w)
        with pkg.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != sha: raise ValueError("unexpected archive: "+filename)
        with zipfile.ZipFile(pkg) as z:
            for info in z.infolist():
                rel=PurePosixPath(info.filename)
                mode=info.external_attr >> 16
                if rel.is_absolute() or ".." in rel.parts or "\\" in info.filename or stat.S_ISLNK(mode):
                    raise ValueError("unsafe archive entry: "+info.filename)
                p=tree/dest/rel
                if info.is_dir(): p.mkdir(parents=True,exist_ok=True); continue
                p.parent.mkdir(parents=True,exist_ok=True)
                with z.open(info) as s,p.open("xb") as w:shutil.copyfileobj(s,w)
                if mode & 0o111 or p.name in ("FlaxEditor","Flax.Build"):p.chmod(0o755)
    manifest=(root/"tools/engine-package.sha256").read_text().splitlines()
    for entry in manifest:
        expected,rel=entry.split("  ",1)
        with (tree/rel).open("rb") as f:
            if hashlib.file_digest(f,"sha256").hexdigest() != expected:raise ValueError(rel)
    target.parent.mkdir(exist_ok=True)
    tree.rename(target)
subprocess.run(audit,cwd=root,check=True)
