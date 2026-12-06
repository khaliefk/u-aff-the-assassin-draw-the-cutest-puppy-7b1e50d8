#!/usr/bin/env python3
"""Entrypoint: place the puppy image at /output/entry.png and verify it.

The image itself is drawn by make_image.py (pure stdlib procedural code)
and shipped as entry.png. This entrypoint copies it byte-for-byte to the
output location, then verifies the PNG magic, the 1024x1024 dimensions,
the 1 MiB size cap, and prints the sha256. Deterministic, no network.
If entry.png is missing it is regenerated with make_image.generate().
"""
import hashlib
import os
import shutil
import struct
import sys

MAX_BYTES = 1_048_576
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def verify(path):
    with open(path, "rb") as f:
        data = f.read()
    if not data.startswith(PNG_MAGIC):
        raise ValueError("not a PNG (bad magic bytes)")
    if len(data) > MAX_BYTES:
        raise ValueError(f"PNG too large: {len(data)} > {MAX_BYTES} bytes")
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("missing IHDR chunk")
    width, height = struct.unpack(">II", data[16:24])
    if (width, height) != (1024, 1024):
        raise ValueError(f"expected 1024x1024, got {width}x{height}")
    digest = hashlib.sha256(data).hexdigest()
    return len(data), digest


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, "entry.png")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "entry.png")

    if os.path.exists(src):
        shutil.copyfile(src, dest)
    else:
        sys.path.insert(0, here)
        import make_image
        make_image.generate(dest)

    size, digest = verify(dest)
    print(f"entry.png -> {dest}")
    print(f"size: {size} bytes, dimensions: 1024x1024")
    print(f"sha256: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
