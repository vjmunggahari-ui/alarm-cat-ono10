#!/usr/bin/env python3
"""World's Worst Alarm Clock: Wake the Cat.

One 1024x1024 PNG (entry.png), drawn with a tiny pure-stdlib rasteriser:
supersampled span fills, thick outlines, flat colour, no text anywhere.
Deterministic: no random, no clock, no network.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor, box-downsampled at the end
FW, FH = W * SS, H * SS
FB = bytearray(FW * FH * 3)

# palette
INK = (34, 38, 64)          # outline navy
WALL = (43, 53, 96)
FLOOR = (31, 39, 73)
RUG = (110, 53, 96)
RUG_IN = (128, 64, 105)
SHADOW = (90, 43, 79)
MOON = (246, 231, 184)
RED = (214, 69, 65)
RED_DK = (176, 48, 48)
CREAM = (255, 243, 214)
GOLD = (242, 179, 61)
GOLD_DK = (217, 145, 38)
PAN = (58, 65, 82)
PAN_IN = (82, 91, 112)
SILVER = (205, 214, 228)
WHITE = (255, 255, 255)
CAT = (245, 154, 60)
CAT_DK = (217, 122, 38)
CAT_LT = (255, 201, 138)
PINK = (244, 141, 160)
BLUSH = (240, 138, 107)
MOUTH = (122, 36, 54)
TONGUE = (238, 110, 130)
SWEAT = (154, 214, 245)
BUBBLE = (191, 227, 247)
YELLOW = (255, 209, 71)


def _span(y, x0, x1, col):
    if y < 0 or y >= FH:
        return
    x0 = max(0, x0)
    x1 = min(FW - 1, x1)
    if x1 < x0:
        return
    i = (y * FW + x0) * 3
    FB[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)


def fill_ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    y0, y1 = int(cy - ry), int(cy + ry)
    for y in range(y0, y1 + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), col)


def fill_rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, int(x0 * SS), int(x1 * SS), col)


def fill_poly(pts, col):
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(p)):
            x1, y1 = p[i]
            x2, y2 = p[(i + 1) % len(p)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(xs[i]), int(xs[i + 1]), col)


def rot_ellipse_pts(cx, cy, rx, ry, deg, n=64):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + rx * math.cos(t) * ca - ry * math.sin(t) * sa,
             cy + rx * math.cos(t) * sa + ry * math.sin(t) * ca)
            for t in (2 * math.pi * i / n for i in range(n))]


def ellipse(cx, cy, rx, ry, col, ow=0, rot=0):
    if ow:
        if rot:
            fill_poly(rot_ellipse_pts(cx, cy, rx + ow, ry + ow, rot), INK)
        else:
            fill_ellipse(cx, cy, rx + ow, ry + ow, INK)
    if rot:
        fill_poly(rot_ellipse_pts(cx, cy, rx, ry, rot), col)
    else:
        fill_ellipse(cx, cy, rx, ry, col)


def thick_line(pts, width, col):
    r = width / 2
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(2.0, r * 0.6)))
        for s in range(steps + 1):
            t = s / steps
            fill_ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, col)


def capsule(pts, width, col, ow=0):
    if ow:
        thick_line(pts, width + 2 * ow, INK)
    thick_line(pts, width, col)


def arc(cx, cy, r, a0, a1, width, col):
    n = max(8, int(abs(a1 - a0) * r / 6))
    pts = [(cx + r * math.cos(a0 + (a1 - a0) * i / n),
            cy + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]
    thick_line(pts, width, col)


def poly(pts, col, ow=0):
    if ow:
        cx = sum(p[0] for p in pts) / len(pts)
        cy = sum(p[1] for p in pts) / len(pts)
        big = []
        for x, y in pts:
            d = math.hypot(x - cx, y - cy) or 1
            big.append((x + (x - cx) / d * ow, y + (y - cy) / d * ow))
        fill_poly(big, INK)
    fill_poly(pts, col)


def sparkle(cx, cy, r, col):
    poly([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28), (cx + r, cy),
          (cx + r * 0.28, cy + r * 0.28), (cx, cy + r),
          (cx - r * 0.28, cy + r * 0.28), (cx - r, cy),
          (cx - r * 0.28, cy - r * 0.28)], col)


def draw():
    # ---- room -------------------------------------------------------------
    fill_rect(0, 0, W, H, WALL)
    fill_rect(0, 795, W, H, FLOOR)
    ellipse(105, 105, 52, 52, MOON)                 # crescent moon
    ellipse(134, 90, 46, 46, WALL)
    for x, y, r in [(250, 90, 13), (905, 70, 11), (70, 300, 10),
                    (960, 420, 12), (880, 560, 9)]:
        sparkle(x, y, r, MOON)
    ellipse(512, 888, 445, 102, RUG, ow=8)
    ellipse(512, 888, 362, 78, RUG_IN)
    ellipse(445, 852, 300, 44, SHADOW)

    # ---- clock legs, arms, pan (behind body) ------------------------------
    capsule([(355, 780), (335, 852)], 34, INK)
    ellipse(325, 868, 60, 27, (24, 26, 40), ow=7)
    capsule([(515, 780), (562, 842)], 34, INK)
    ellipse(580, 856, 60, 27, (24, 26, 40), ow=7)
    arc(648, 838, 34, -0.9, 0.7, 9, YELLOW)         # tapping foot
    arc(648, 838, 58, -0.9, 0.7, 9, YELLOW)

    capsule([(225, 615), (162, 578), (160, 530)], 30, INK)      # left arm
    capsule([(640, 635), (798, 592), (846, 530)], 30, INK)      # right arm
    capsule([(848, 520), (862, 502)], 26, PAN, ow=6)            # pan handle
    ellipse(878, 428, 88, 88, PAN, ow=9)                        # frying pan
    ellipse(878, 428, 68, 68, PAN_IN)
    arc(878, 428, 52, math.pi * 0.55, math.pi * 0.95, 12, SILVER)
    ellipse(160, 526, 31, 31, WHITE, ow=8)                      # gloves
    ellipse(848, 524, 31, 31, WHITE, ow=8)

    # ---- clock body and face ----------------------------------------------
    ellipse(430, 575, 248, 248, RED, ow=10)
    ellipse(430, 575, 206, 206, CREAM, ow=8)
    for i in range(12):                             # tick marks, no numerals
        a = math.pi * i / 6
        thick_line([(430 + 168 * math.cos(a), 575 + 168 * math.sin(a)),
                    (430 + 192 * math.cos(a), 575 + 192 * math.sin(a))],
                   12, INK)
    capsule([(430, 575), (366, 614)], 17, INK)      # hands = droopy moustache
    capsule([(430, 575), (494, 602)], 17, INK)
    ellipse(430, 575, 15, 15, RED_DK, ow=5)
    thick_line([(316, 486), (354, 504), (316, 522)], 14, INK)   # squeezed eye
    thick_line([(310, 460), (362, 478)], 13, INK)               # strained brow
    ellipse(320, 602, 35, 24, BLUSH)                            # hot cheeks
    ellipse(542, 602, 35, 24, BLUSH)
    ellipse(430, 674, 57, 69, MOUTH, ow=8)                      # shouting mouth
    poly([(384, 628), (476, 628), (468, 656), (392, 656)], WHITE)  # teeth
    ellipse(430, 716, 37, 27, TONGUE)                           # tongue
    for x, y, s in [(182, 618, 1), (702, 648, -1)]:             # sweat drops
        poly([(x, y - 34), (x + 20 * s, y + 16), (x - 20 * s, y + 16)], SWEAT, ow=6)
        ellipse(x, y + 14, 20, 20, SWEAT, ow=6)
        ellipse(x - 6 * s, y + 8, 6, 8, WHITE)

    # ---- bells and hammer ---------------------------------------------------
    capsule([(322, 398), (258, 348)], 20, INK)
    capsule([(540, 398), (612, 348)], 20, INK)
    ellipse(205, 338, 98, 74, GOLD, ow=10, rot=-30)             # bells peek out
    ellipse(188, 322, 62, 40, GOLD_DK, rot=-30)                 # from under the cat
    ellipse(652, 366, 94, 70, GOLD, ow=10, rot=30)
    ellipse(668, 352, 60, 38, GOLD_DK, rot=30)
    arc(182, 316, 44, math.pi * 1.05, math.pi * 1.5, 11, WHITE)  # bell shine

    # ---- spoon striking the left bell ---------------------------------------
    capsule([(162, 518), (188, 452)], 17, SILVER, ow=6)
    ellipse(196, 424, 27, 41, SILVER, ow=7, rot=-18)
    for a in (2.0, 2.55, 3.1, 3.65):                            # impact burst
        thick_line([(182 + 34 * math.cos(a), 402 + 34 * math.sin(a)),
                    (182 + 70 * math.cos(a), 402 + 70 * math.sin(a))],
                   11, YELLOW)

    # ---- the cat, draped over the top ---------------------------------------
    tail = [(272, 262), (208, 228), (170, 170), (190, 114), (250, 98), (290, 130)]
    capsule(tail, 52, CAT, ow=9)                                # tail curls up
    for p, q in [((196, 196), (226, 182)), ((206, 128), (234, 112))]:
        capsule([p, q], 19, CAT_DK)                             # tail stripes
    capsule([(272, 114), (290, 130)], 40, CREAM)                # tail tip
    capsule([(288, 362), (264, 472)], 66, CAT, ow=9)            # dangling leg
    ellipse(262, 492, 42, 31, CREAM, ow=8)
    arc(262, 492, 20, math.pi * 0.15, math.pi * 0.85, 7, INK)

    ellipse(302, 288, 94, 90, CAT, ow=10)                       # round haunch
    ellipse(495, 262, 258, 97, CAT, ow=10, rot=-4)              # body loaf over it
    ellipse(330, 292, 70, 78, CAT)                              # soften the join
    for pts in [[(368, 206), (380, 240), (376, 272)],           # curved stripes
                [(458, 192), (470, 228), (466, 260)],
                [(548, 194), (560, 230), (556, 260)],
                [(300, 238), (322, 268), (320, 300)]]:
        capsule(pts, 20, CAT_DK)

    poly([(655, 240), (692, 148), (738, 222)], CAT, ow=10)      # ears
    poly([(788, 218), (858, 142), (872, 244)], CAT, ow=10)
    poly([(678, 222), (696, 178), (718, 214)], PINK)
    poly([(810, 206), (844, 172), (850, 222)], PINK)
    ellipse(742, 320, 120, 116, CAT, ow=10)                     # head
    for x in (706, 742, 778):
        capsule([(x, 222), (x, 254)], 15, CAT_DK)               # forehead stripes
    ellipse(742, 376, 64, 45, CREAM)                            # muzzle
    ellipse(668, 362, 26, 17, BLUSH)
    ellipse(816, 362, 26, 17, BLUSH)
    arc(686, 318, 27, math.pi * 0.12, math.pi * 0.88, 12, INK)  # closed happy eyes
    arc(798, 318, 27, math.pi * 0.12, math.pi * 0.88, 12, INK)
    ellipse(742, 354, 18, 13, PINK, ow=5)                       # nose
    arc(726, 366, 16, math.pi * 0.05, math.pi * 0.85, 8, INK)   # tiny smile
    arc(758, 366, 16, math.pi * 0.15, math.pi * 0.95, 8, INK)
    for s in (-1, 1):                                           # whiskers
        for dy, tilt in [(-8, -14), (6, 2), (20, 18)]:
            thick_line([(742 + 52 * s, 362 + dy),
                        (742 + 128 * s, 362 + dy + tilt)], 6, MOON)

    capsule([(578, 348), (550, 502)], 74, CAT, ow=9)            # paw over face
    capsule([(566, 412), (598, 420)], 19, CAT_DK)
    ellipse(546, 530, 48, 42, CREAM, ow=9)
    arc(546, 530, 24, math.pi * 0.15, math.pi * 0.85, 8, INK)
    capsule([(648, 384), (634, 420)], 64, CAT, ow=9)            # paw hugging bell
    ellipse(632, 434, 40, 34, CREAM, ow=8)

    # ---- noise vs sleep -------------------------------------------------------
    arc(878, 428, 114, -0.68, 0.68, 13, YELLOW)
    arc(878, 428, 146, -0.56, 0.56, 13, YELLOW)
    arc(205, 338, 124, math.pi * 1.02, math.pi * 1.52, 12, YELLOW)
    for x, y, r in [(876, 272, 18), (912, 208, 26), (952, 128, 37)]:
        ellipse(x, y, r, r, BUBBLE, ow=6)                       # sleep bubbles
        ellipse(x - r * 0.34, y - r * 0.34, r * 0.26, r * 0.26, WHITE)


def png_bytes():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * FW * 3
        r1 = (2 * y + 1) * FW * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw += bytes(((FB[i0] + FB[i0 + 3] + FB[i1] + FB[i1 + 3]) // 4,
                          (FB[i0 + 1] + FB[i0 + 4] + FB[i1 + 1] + FB[i1 + 4]) // 4,
                          (FB[i0 + 2] + FB[i0 + 5] + FB[i1 + 2] + FB[i1 + 5]) // 4))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    draw()
    out = (os.environ.get("MAKEFUN_OUTPUT_DIR")
           or os.environ.get("OUTPUT_DIR") or "/output")
    if not os.path.isdir(out):
        os.makedirs(out)
    with open(os.path.join(out, "entry.png"), "wb") as f:
        f.write(png_bytes())


if __name__ == "__main__":
    main()
