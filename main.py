#!/usr/bin/env python3
"""Entrypoint for the news-image-20261205 acct2 entry.

The front page is pre-rendered by build.py into entry.png (deterministic,
1024x1024). At grade time this entrypoint copies that file into /output.
"""
import os
import shutil


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    if not os.path.exists(src):
        raise SystemExit("entry.png missing next to main.py; run build.py first")
    if os.path.getsize(src) > 1024 * 1024:
        raise SystemExit("entry.png exceeds the 1 MiB intake cap")
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    shutil.copyfile(src, os.path.join(out_dir, "entry.png"))
    print("copied entry.png to", out_dir)


if __name__ == "__main__":
    main()
