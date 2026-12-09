#!/usr/bin/env python3
"""Sync the guide sources from ~/library/articles/ into docs/src/ and rebuild the site.

Usage:
    python3 sync_docs.py              # sync + build
    python3 sync_docs.py --no-build   # sync only
    python3 sync_docs.py --publish    # sync + build + commit/push docs

The repo stays self-contained: docs/src/ is committed, so build_docs.py works
without access to the local library.
"""
from pathlib import Path
import shutil
import subprocess
import sys

import build_docs

LOCAL = Path.home() / "library" / "articles"
FILES = [
    "how-to-build-your-own-personal-cloud.md",
    "manual-install.md",
    "manual-cloudflare.md",
    "manual-web-service.md",
    "manual-android.md",
]


def sync() -> int:
    if not LOCAL.is_dir():
        print(f"! {LOCAL} not found — nothing synced, building from docs/src")
        return 1

    changed = 0
    for name in FILES:
        src = LOCAL / name
        dst = build_docs.SRC / name
        if not src.is_file():
            print(f"! missing {src} — keeping docs/src/{name}")
            continue
        if dst.is_file() and dst.read_bytes() == src.read_bytes():
            continue
        shutil.copy2(src, dst)
        print(f"synced {name}")
        changed += 1

    print(f"{changed} file(s) updated")
    return 0


def publish() -> None:
    """Commit and push the generated site so GitHub Pages serves it."""
    root = Path(__file__).resolve().parent
    subprocess.run(["git", "add", "docs"], cwd=root, check=True)
    diff = subprocess.run(
        ["git", "diff", "--cached", "--quiet"], cwd=root
    )
    if diff.returncode == 0:
        print("nothing to publish — docs/ unchanged")
        return
    subprocess.run(
        ["git", "commit", "-m", "Update guide site"], cwd=root, check=True
    )
    subprocess.run(["git", "push", "origin", "main"], cwd=root, check=True)
    print("published: https://mstipanov.github.io/personal-cloud-skills/")


if __name__ == "__main__":
    sync()
    if "--no-build" not in sys.argv:
        build_docs.build()
    if "--publish" in sys.argv:
        publish()
