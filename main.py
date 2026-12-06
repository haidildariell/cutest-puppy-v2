#!/usr/bin/env python3
"""Draw the Cutest Puppy v2.

A program that draws one cute puppy sitting in a woven basket, with a ball
of yarn and a butterfly. Pure standard library: the picture is rasterised
into a byte buffer by hand and encoded as PNG with zlib. No outside files,
no network, fully deterministic.
"""

import math
import os
import struct
import zlib

W = 1024
H = 1024

# Warm palette.
CREAM = (255, 243, 220)
CREAM_LIGHT = (255, 248, 234)
GOLD = (233, 178, 105)
GOLD_DARK = (201, 138, 75)
BROWN = (146, 96, 52)
BROWN_DARK = (110, 70, 36)
BASKET = (176, 122, 69)
BASKET_DARK = (150, 98, 47)
BASKET_LIGHT = (203, 150, 96)
PINK = (244, 143, 168)
PINK_SOFT = (250, 183, 198)
NOSE = (122, 62, 58)
DARK = (43, 27, 18)
YARN = (232, 106, 122)
YARN_DARK = (198, 74, 96)
LEAF = (122, 168, 92)
SKY_TOP = (255, 233, 201)
SKY_BOTTOM = (255, 217, 168)
BUTTERFLY = (255, 178, 92)
BUTTERFLY_DARK = (232, 130, 60)

buf = bytearray(W * H * 3)


def px(x, y):
    return (y * W + x) * 3


def set_px(x, y, color):
    if 0 <= x < W and 0 <= y < H:
        i = px(x, y)
        buf[i] = color[0]
        buf[i + 1] = color[1]
        buf[i + 2] = color[2]


def blend_px(x, y, color, alpha):
    """Paint color over the pixel with the given opacity (0..1)."""
    if 0 <= x < W and 0 <= y < H:
        i = px(x, y)
        buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    x0 = max(0, int(cx - rx))
    x1 = min(W - 1, int(cx + rx))
    y0 = max(0, int(cy - ry))
    y1 = min(H - 1, int(cy + ry))
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem < 0:
            continue
        dx = rx * math.sqrt(rem)
        xa = max(x0, int(cx - dx))
        xb = min(x1, int(cx + dx))
        for x in range(xa, xb + 1):
            if alpha >= 1.0:
                set_px(x, y, color)
            else:
                blend_px(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def disc_outline(cx, cy, r, color, thick=3):
    for t in range(thick):
        rr = r - t
        steps = int(2 * math.pi * rr) + 8
        for s in range(steps):
            a = 2 * math.pi * s / steps
            set_px(int(cx + rr * math.cos(a)), int(cy + rr * math.sin(a)), color)


def polygon(points, color, alpha=1.0):
    """Scanline fill of a simple polygon."""
    ys = [p[1] for p in points]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(points)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = points[i]
            x2, y2p = points[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            xa = max(0, int(xs[k]))
            xb = min(W - 1, int(xs[k + 1]))
            for x in range(xa, xb + 1):
                if alpha >= 1.0:
                    set_px(x, y, color)
                else:
                    blend_px(x, y, color, alpha)


def thick_line(x1, y1, x2, y2, color, width=4):
    steps = int(math.hypot(x2 - x1, y2 - y1)) + 1
    for s in range(steps + 1):
        t = s / steps
        circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def arc(cx, cy, r, a0, a1, color, width=4):
    steps = int(abs(a1 - a0) * r) + 4
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, color)


def rounded_rect(x0, y0, x1, y1, r, color):
    polygon([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
             (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color)


def heart(cx, cy, s, color, alpha=1.0):
    circle(cx - s * 0.45, cy - s * 0.25, s * 0.55, color, alpha)
    circle(cx + s * 0.45, cy - s * 0.25, s * 0.55, color, alpha)
    polygon([(cx - s, cy - s * 0.1), (cx + s, cy - s * 0.1),
             (cx, cy + s * 1.05)], color, alpha)


def flower(cx, cy, petal, center, r=26):
    for k in range(5):
        a = 2 * math.pi * k / 5 - math.pi / 2
        ellipse(cx + r * 0.62 * math.cos(a), cy + r * 0.62 * math.sin(a),
                r * 0.55, r * 0.55, petal)
    circle(cx, cy, r * 0.5, center)


def butterfly(cx, cy, s, wing, wing_dark):
    # Upper wings.
    ellipse(cx - s * 0.75, cy - s * 0.55, s * 0.75, s * 0.6, wing)
    ellipse(cx + s * 0.75, cy - s * 0.55, s * 0.75, s * 0.6, wing)
    # Lower wings.
    ellipse(cx - s * 0.55, cy + s * 0.45, s * 0.55, s * 0.5, wing_dark)
    ellipse(cx + s * 0.55, cy + s * 0.45, s * 0.55, s * 0.5, wing_dark)
    # Wing dots.
    circle(cx - s * 0.75, cy - s * 0.55, s * 0.22, CREAM_LIGHT)
    circle(cx + s * 0.75, cy - s * 0.55, s * 0.22, CREAM_LIGHT)
    # Body and antennae.
    ellipse(cx, cy, s * 0.16, s * 0.7, DARK)
    arc(cx - s * 0.1, cy - s * 0.7, s * 0.35, math.pi * 1.05, math.pi * 1.6, DARK, 3)
    arc(cx + s * 0.1, cy - s * 0.7, s * 0.35, math.pi * 1.4, math.pi * 1.95, DARK, 3)


def draw_background():
    for y in range(H):
        t = y / (H - 1)
        r = int(SKY_TOP[0] * (1 - t) + SKY_BOTTOM[0] * t)
        g = int(SKY_TOP[1] * (1 - t) + SKY_BOTTOM[1] * t)
        b = int(SKY_TOP[2] * (1 - t) + SKY_BOTTOM[2] * t)
        for x in range(W):
            set_px(x, y, (r, g, b))
    # Warm glow top right.
    for gy in range(0, 420):
        for gx in range(620, W):
            d = math.hypot(gx - 860, gy - 120) / 420.0
            if d < 1:
                blend_px(gx, gy, (255, 250, 220), (1 - d) * 0.35)
    # Soft ground shadow under the basket.
    ellipse(512, 905, 380, 42, (214, 164, 110), 0.55)


def draw_basket():
    # Basket body: trapezoid with a gently curved bottom.
    polygon([(150, 620), (874, 620), (830, 890), (194, 890)], BASKET)
    # Weave: horizontal bands.
    for i, y in enumerate(range(640, 890, 34)):
        col = BASKET_DARK if i % 2 == 0 else BASKET_LIGHT
        thick_line(158 + (y - 620) * 0.16, y, 866 - (y - 620) * 0.16, y, col, 12)
    # Weave: vertical strands. The basket narrows toward the bottom
    # (left edge 150 -> 194, right edge 874 -> 830), so straight
    # vertical strands in x = 200..820 stay inside the body at every y.
    for x in range(200, 824, 52):
        thick_line(x, 626, x, 884, BROWN_DARK, 5)
    # Rim.
    rounded_rect(128, 596, 896, 652, 26, BROWN)
    rounded_rect(140, 606, 884, 640, 18, BASKET_LIGHT)
    # Rim weave ticks.
    for x in range(160, 880, 44):
        thick_line(x, 606, x, 640, BASKET_DARK, 4)


def draw_yarn_ball(cx, cy, r):
    circle(cx, cy, r, YARN)
    # Curved strands across the ball.
    for k, off in enumerate((-0.55, -0.18, 0.2, 0.55)):
        arc(cx, cy + off * r, r * 0.92, math.pi * 0.15, math.pi * 0.85,
            YARN_DARK, 6)
        arc(cx, cy + off * r, r * 0.7, math.pi * 1.1, math.pi * 1.9,
            (250, 150, 160), 4)
    circle(cx - r * 0.3, cy - r * 0.35, r * 0.16, (250, 170, 178))
    # One loose thread curling smoothly from the ball toward the basket.
    arc(cx - r * 0.55, cy + r * 0.75, 58, math.pi * 0.85, math.pi * 1.85,
        YARN_DARK, 5)
    arc(cx - r * 1.15, cy + r * 1.05, 40, math.pi * 1.05, math.pi * 1.95,
        YARN_DARK, 5)


def draw_puppy():
    # Chest fluff above the basket rim.
    ellipse(512, 640, 215, 95, CREAM)
    ellipse(512, 625, 150, 70, CREAM_LIGHT)
    # Floppy ears behind the head.
    ellipse(322, 420, 72, 165, GOLD_DARK)
    ellipse(702, 420, 72, 165, GOLD_DARK)
    ellipse(330, 430, 46, 130, BROWN)
    ellipse(694, 430, 46, 130, BROWN)
    # Head.
    circle(512, 430, 195, GOLD)
    # Little tuft of fur on top of the head.
    ellipse(478, 246, 34, 26, GOLD)
    ellipse(512, 234, 36, 30, GOLD)
    ellipse(546, 246, 34, 26, GOLD)
    ellipse(512, 470, 175, 150, CREAM)
    # Muzzle.
    ellipse(512, 520, 112, 72, CREAM_LIGHT)
    # Big eyes.
    for ex in (428, 596):
        circle(ex, 398, 48, DARK)
        circle(ex, 398, 40, (30, 20, 14))
        circle(ex - 15, 382, 15, (255, 255, 255))
        circle(ex + 13, 412, 6, (255, 255, 255))
    # Eyebrows.
    arc(428, 330, 52, math.pi * 1.15, math.pi * 1.85, BROWN_DARK, 7)
    arc(596, 330, 52, math.pi * 1.15, math.pi * 1.85, BROWN_DARK, 7)
    # Nose (soft heart shape).
    heart(512, 478, 34, NOSE)
    circle(502, 468, 7, (255, 255, 255))
    # Mouth and tongue.
    arc(512, 500, 42, math.pi * 0.15, math.pi * 0.85, BROWN_DARK, 6)
    ellipse(512, 556, 40, 52, PINK)
    thick_line(512, 528, 512, 592, (214, 110, 138), 4)
    # Blush.
    ellipse(362, 498, 34, 20, PINK_SOFT, 0.75)
    ellipse(662, 498, 34, 20, PINK_SOFT, 0.75)
    # Front paws draped over the rim.
    ellipse(388, 668, 62, 42, CREAM)
    ellipse(636, 668, 62, 42, CREAM)
    for px_ in (388, 636):
        thick_line(px_ - 16, 652, px_ - 16, 692, GOLD, 4)
        thick_line(px_ + 16, 652, px_ + 16, 692, GOLD, 4)
    # Tiny claws.
    for px_ in (388, 636):
        for dx in (-28, 0, 28):
            circle(px_ + dx, 700, 5, BROWN_DARK)


def draw_extras():
    butterfly(205, 205, 46, BUTTERFLY, BUTTERFLY_DARK)
    butterfly(838, 150, 30, (250, 183, 198), PINK)
    # Floating hearts near the puppy.
    heart(180, 420, 22, PINK, 0.9)
    heart(856, 380, 18, PINK_SOFT, 0.9)
    heart(250, 120, 14, PINK_SOFT, 0.85)
    # Flowers and grass at the base.
    flower(120, 930, (255, 255, 255), (255, 205, 92))
    flower(905, 940, (255, 255, 255), (255, 205, 92))
    flower(70, 880, PINK_SOFT, (255, 205, 92))
    for gx, gh in ((60, 60), (95, 44), (950, 58), (985, 42), (30, 40)):
        thick_line(gx, 985, gx + 8, 985 - gh, LEAF, 5)


def encode_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(ctype, data):
        c = struct.pack(">I", len(data)) + ctype + data
        c += struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)
        return c

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    draw_background()
    draw_basket()
    draw_yarn_ball(852, 848, 66)
    draw_puppy()
    draw_extras()
    size = encode_png("/output/entry.png")
    print("wrote /output/entry.png bytes=%d" % size)


if __name__ == "__main__":
    main()
