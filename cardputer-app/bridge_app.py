#!/usr/bin/env python3
"""
CivSwitch Bridge — on-screen toggle for the M5Stack Cardputer Zero.

Draws a small status screen to the ST7789 framebuffer (/dev/fb0) and lets you
flip the CivSwitch air-gap bridge on/off from the keyboard. Press Esc to exit
back to the APPLaunch launcher.

The bridge itself is the standard CivSwitch Linux bridge (dnsmasq + the
Nintendo connectivity-check spoof server). This app only starts/stops those two
systemd services; it never touches the air-gap (net.ipv4.ip_forward stays 0).

Reads the keyboard via /dev/input (tca8418c) and writes pixels straight to
/dev/fb0 — no windowing, no X.
"""

import os
import select
import struct
import subprocess
import time

from PIL import Image, ImageDraw, ImageFont

FB = "/dev/fb0"
KBD_CANDIDATES = (
    "/dev/input/cardputer-zero-internal",   # symlink -> eventX (tca8418c)
    "/dev/input/event3",
)
W, H = 320, 170

CTL = "/usr/share/APPLaunch/bin/bridge-ctl"
SUDO = "/usr/bin/sudo"
SYSTEMCTL = "/usr/bin/systemctl"

KEY_ESC = 1
# Any key toggles; Esc exits. (Modifier keys are ignored so holding Shift etc.
# doesn't fire a toggle.) This keeps input robust across the 46-key matrix.
MODIFIER_KEYS = {29, 42, 54, 56, 97, 100, 125, 126, 464}

FONT_DIRS = (
    "/usr/share/APPLaunch/share/font",
    "/usr/share/fonts/truetype/dejavu",
)


def find_font(*names):
    for d in FONT_DIRS:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                return p
    return None


def load_font(*names, size):
    p = find_font(*names)
    if p:
        return ImageFont.truetype(p, size)
    return ImageFont.load_default()


TITLE_FONT = load_font("DejaVuSans-Bold.ttf", "DejaVuSans.ttf", size=26)
STATUS_FONT = load_font("DejaVuSans-Bold.ttf", "DejaVuSans.ttf", size=34)
SMALL_FONT = load_font("DejaVuSansMono-Bold.ttf", "DejaVuSansMono.ttf", size=13)


def bridge_on():
    r = subprocess.run(
        [SYSTEMCTL, "is-active", "--quiet", "civswitch-linux-bridge.service"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return r.returncode == 0


def render(on):
    img = Image.new("RGB", (W, H), (9, 16, 33))
    d = ImageDraw.Draw(img)

    # Header bar
    d.rectangle([0, 0, W, 34], fill=(16, 28, 52))
    d.text((W // 2, 17), "CIVSWITCH BRIDGE", font=TITLE_FONT,
           fill=(255, 255, 255), anchor="mm")

    # Status
    d.text((W // 2, 74), "STATUS", font=SMALL_FONT,
           fill=(150, 160, 180), anchor="mm")
    color = (26, 214, 138) if on else (240, 88, 88)
    d.text((W // 2, 108), "ON" if on else "OFF", font=STATUS_FONT,
           fill=color, anchor="mm")

    # Air-gap badge (never changes — this is the whole point)
    d.text((W // 2, 140), "AIR-GAP LOCKED", font=SMALL_FONT,
           fill=(96, 196, 255), anchor="mm")

    # Footer hint
    d.rectangle([0, H - 24, W, H], fill=(16, 28, 52))
    d.text((W // 2, H - 12), "ANY KEY TOGGLE   ESC EXIT", font=SMALL_FONT,
           fill=(170, 178, 190), anchor="mm")

    return img


def blit(img):
    """Convert an RGB image to RGB565 and write it to the framebuffer."""
    px = img.load()
    buf = bytearray(W * H * 2)
    i = 0
    for y in range(H):
        for x in range(W):
            r, g, b = px[x, y]
            p = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)
            buf[i] = p & 0xFF
            buf[i + 1] = (p >> 8) & 0xFF
            i += 2
    with open(FB, "wb") as f:
        f.write(buf)


def open_kbd():
    for p in KBD_CANDIDATES:
        if os.path.exists(p):
            try:
                return os.open(p, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
    return None


def main():
    kbd = open_kbd()
    if kbd is None:
        # No keyboard found: show status once, then exit.
        blit(render(bridge_on()))
        return

    shown = None
    while True:
        on = bridge_on()
        if on != shown:
            blit(render(on))
            shown = on

        try:
            r, _, _ = select.select([kbd], [], [], 1.0)
        except OSError:
            return
        if not r:
            continue

        try:
            data = os.read(kbd, 256)
        except OSError:
            continue
        data = data[: len(data) - (len(data) % 24)]
        # struct input_event (aarch64): timeval(8+8) + u16 type + u16 code + s32 value
        for _sec, _usec, typ, code, val in struct.iter_unpack("<qqHHi", data):
            if typ == 1 and val == 1:          # EV_KEY, press
                if code == KEY_ESC:
                    return
                if code in MODIFIER_KEYS:
                    continue
                subprocess.run([SUDO, "-n", CTL, "toggle"])
                shown = None                   # force an immediate redraw
                time.sleep(0.2)


if __name__ == "__main__":
    main()
