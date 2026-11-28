#!/usr/bin/env python3
"""Generate the app icon (a green power symbol on dark navy) as a PNG.

Pure stdlib (zlib + struct), so it runs anywhere Python 3 is available.
Writes icon.png next to this script.
"""
import math
import os
import struct
import zlib

SIZE = 128
BG = (11, 24, 48)
GREEN = (26, 214, 138)


def px(x, y):
    cx, cy = SIZE // 2, SIZE // 2 + 4
    # Vertical bar of the power symbol (pokes above the ring, into the gap).
    if cx - 4 <= x <= cx + 4 and 16 <= y <= cy:
        return GREEN
    # Ring (open at the top).
    dx, dy = x - cx, y - cy
    r = math.hypot(dx, dy)
    if 26 <= r <= 33:
        ang = math.degrees(math.atan2(-dy, dx))  # 0=right, 90=up
        if not (52 <= ang <= 128):               # gap at the top
            return GREEN
    return BG


def write_png(path, size, getpixel):
    raw = bytearray()
    for y in range(size):
        raw.append(0)  # filter type 0 (None)
        for x in range(size):
            raw.extend(getpixel(x, y))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        c += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return c

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)  # 8-bit RGB
    idat = zlib.compress(bytes(raw), 9)
    with open(path, "wb") as f:
        f.write(sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b""))


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
    write_png(out, SIZE, px)
    print("wrote", out)
