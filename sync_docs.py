#!/usr/bin/env python3
"""Sync the guide sources from ~/library/articles/ into docs/src/ and rebuild the site.

Usage:
    python3 sync_docs.py            # sync + build
    python3 sync_docs.py --no-build # sync only

The repo stays self-contained: docs/src/ is committed, so build_docs.py works
without access to the local library.
"""
from pathlib import Path
import shutil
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


if __name__ == "__main__":
    sync()
    if "--no-build" not in sys.argv:
        build_docs.build()
