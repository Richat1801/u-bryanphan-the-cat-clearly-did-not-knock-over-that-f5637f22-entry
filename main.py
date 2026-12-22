#!/usr/bin/env python3
"""The Halo Alibi.

A procedural square picture for the make.fun competition
"The Cat Clearly Did Not Knock Over That Mug".

Scene, readable at a glance: a serene house cat sits primly beside a
freshly tipped coffee mug. A tilted golden halo and huge upward-looking
eyes sell total innocence -- while a trail of coffee paw prints leads
from the spill straight to the cat's one coffee-brown paw.

Pure Python 3 standard library, deterministic, no network, no assets.
Everything is painted with scanline polygons/ellipses at 2x size and
box-downsampled for anti-aliasing, then written with a small hand-rolled
PNG encoder to /output/entry.png (1024x1024).
"""

import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024               # final size
CW, CH = W * S, H * S      # canvas size

# ---------------------------------------------------------------- canvas
px = bytearray(CW * CH * 3)


def _set(x, y, rgb):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i], px[i + 1], px[i + 2] = rgb


def _span(y, x0, x1, rgb):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    row = bytes(rgb) * (x1 - x0 + 1)
    i = (y * CW + x0) * 3
    px[i:i + len(row)] = row


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


def mix(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


# ------------------------------------------------------------ primitives
def poly(points, rgb):
    """Scanline even-odd polygon fill. Points in final-image coords."""
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    y0, y1 = max(0, int(min(ys))), min(CH - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(y, int(round(xs[i])), int(round(xs[i + 1])), rgb)


def ellipse(cx, cy, rx, ry, rgb, rot=0.0):
    """Filled ellipse, optionally rotated (degrees)."""
    if rot == 0.0:
        y0 = max(0, int((cy - ry) * S))
        y1 = min(CH - 1, int((cy + ry) * S))
        for y in range(y0, y1 + 1):
            dy = (y / S - cy) / ry
            if abs(dy) >= 1:
                continue
            dx = rx * math.sqrt(1 - dy * dy)
            _span(y, int((cx - dx) * S), int((cx + dx) * S), rgb)
    else:
        a = math.radians(rot)
        pts = []
        for k in range(72):
            t = 2 * math.pi * k / 72
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * math.cos(a) - ey * math.sin(a),
                        cy + ex * math.sin(a) + ey * math.cos(a)))
        poly(pts, rgb)


def blob(cx, cy, rx, ry, wobble, rgb, seed=0.0):
    """Irregular puddle-ish blob."""
    pts = []
    for k in range(64):
        t = 2 * math.pi * k / 64
        r = 1 + wobble * math.sin(3 * t + seed) + 0.5 * wobble * math.sin(7 * t + seed * 2)
        pts.append((cx + rx * r * math.cos(t), cy + ry * r * math.sin(t)))
    poly(pts, rgb)


def capsule(x1, y1, x2, y2, r, rgb):
    """Thick line segment with round caps."""
    ang = math.atan2(y2 - y1, x2 - x1)
    pts = []
    for k in range(13):
        t = ang - math.pi / 2 + math.pi * k / 12
        pts.append((x2 + r * math.cos(t), y2 + r * math.sin(t)))
    for k in range(13):
        t = ang + math.pi / 2 + math.pi * k / 12
        pts.append((x1 + r * math.cos(t), y1 + r * math.sin(t)))
    poly(pts, rgb)


def curve(points, r, rgb):
    for i in range(len(points) - 1):
        capsule(points[i][0], points[i][1], points[i + 1][0],
                 points[i + 1][1], r, rgb)


def arc(cx, cy, rx, ry, a0, a1, r, rgb, rot=0.0):
    """Elliptical arc stroke, angles in degrees."""
    steps = max(8, int(abs(a1 - a0) / 4))
    pts = []
    ra = math.radians(rot)
    for k in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * k / steps)
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * math.cos(ra) - ey * math.sin(ra),
                    cy + ex * math.sin(ra) + ey * math.cos(ra)))
    curve(pts, r, rgb)


def rrect(x, y, w, h, r, rgb, rot=0.0, cx=None, cy=None):
    pts = []
    for (ccx, ccy, a0) in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0),
                           (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for k in range(9):
            t = math.radians(a0 + 90 * k / 8)
            pts.append((ccx + r * math.cos(t), ccy + r * math.sin(t)))
    if rot:
        cx = x + w / 2 if cx is None else cx
        cy = y + h / 2 if cy is None else cy
        a = math.radians(rot)
        pts = [(cx + (p[0] - cx) * math.cos(a) - (p[1] - cy) * math.sin(a),
                cy + (p[0] - cx) * math.sin(a) + (p[1] - cy) * math.cos(a))
               for p in pts]
    poly(pts, rgb)


# ------------------------------------------------------------- tiny font
FONT = {
    'N': ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    'O': ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    'T': ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    'M': ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    'E': ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    '!': ["00100", "00100", "00100", "00100", "00100", "00000", "00100"],
    ' ': ["00000"] * 7,
}


def text(s, cx, cy, scale, rgb, rot=0.0):
    w = len(s) * 6 * scale - scale
    a = math.radians(rot)
    for ci, ch in enumerate(s):
        glyph = FONT[ch]
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    lx = -w / 2 + (ci * 6 + gx) * scale
                    ly = -3.5 * scale + gy * scale
                    x = cx + lx * math.cos(a) - ly * math.sin(a)
                    y = cy + lx * math.sin(a) + ly * math.cos(a)
                    ellipse(x + scale / 2, y + scale / 2,
                            scale * 0.62, scale * 0.62, rgb)


# ---------------------------------------------------------------- palette
WALL_T, WALL_B = C("f7e3c2"), C("f2cf9e")
FLOOR_T, FLOOR_B = C("b5793f"), C("8a5527")
RUG, RUG_D = C("7fb3a8"), C("5d9488")
FUR, FUR_D, FUR_L = C("8d99ae"), C("6b7a90"), C("aeb9c9")
CREAM, PINK = C("fdf3e3"), C("f2a7a7")
INK = C("2b2b33")
COFFEE, COFFEE_L = C("4a2a16"), C("7a4a24")
MUG, MUG_D = C("d64545"), C("b03333")
GOLD, GOLD_L = C("f2b63c"), C("ffd873")
WHITE = C("ffffff")


def scene():
    # ---- room: warm wall, wooden floor, rug
    for y in range(0, 700, 4):
        poly([(0, y), (1024, y), (1024, y + 4), (0, y + 4)],
             mix(WALL_T, WALL_B, y / 700))
    poly([(0, 692), (1024, 692), (1024, 716), (0, 716)], C("e8bd85"))
    for y in range(716, 1024, 4):
        poly([(0, y), (1024, y), (1024, y + 4), (0, y + 4)],
             mix(FLOOR_T, FLOOR_B, (y - 716) / 308))
    for i, y in enumerate((770, 838, 912)):
        capsule(0, y, 1024, y - 6, 2.5, C("7c4c22"))
    for x in (180, 520, 860):
        capsule(x, 716, x - 30, 1024, 2.5, C("7c4c22"))
    # window on the right wall, daylight spilling in
    rrect(688, 64, 272, 330, 10, C("8a5a2e"))
    rrect(706, 82, 236, 294, 6, C("cfeaf2"))
    ellipse(884, 150, 34, 34, GOLD_L)
    poly([(706, 376), (800, 262), (872, 376)], C("8fc7a0"))
    poly([(812, 376), (888, 292), (942, 376)], C("6fae82"))
    capsule(824, 82, 824, 376, 7, C("8a5a2e"))
    capsule(706, 229, 942, 229, 7, C("8a5a2e"))
    poly([(688, 64), (742, 64), (724, 394), (688, 394)], C("d64545"))
    poly([(960, 64), (906, 64), (924, 394), (960, 394)], C("d64545"))
    # crooked picture frame (something else got bumped, too)
    rrect(96, 84, 210, 160, 8, C("7a4a24"), rot=-7)
    rrect(112, 100, 178, 128, 4, C("bfe0ea"), rot=-7)
    ellipse(172, 148, 24, 24, GOLD_L)
    poly([(128, 218), (192, 152), (246, 218)], C("7fb069"))
    poly([(196, 218), (250, 166), (282, 218)], C("5d8f4e"))
    # rug
    ellipse(512, 880, 470, 128, RUG_D)
    ellipse(512, 872, 452, 118, RUG)
    ellipse(512, 872, 380, 92, C("93c2b8"))

    # ---- coffee spill (under everything else on the floor)
    blob(756, 902, 268, 86, 0.15, COFFEE, seed=1.3)
    blob(728, 894, 220, 68, 0.17, COFFEE_L, seed=2.1)
    blob(712, 888, 162, 48, 0.14, COFFEE, seed=0.4)
    ellipse(640, 868, 64, 14, C("9a6535"), rot=-8)     # glossy sheen
    ellipse(820, 920, 46, 10, C("9a6535"), rot=6)
    for (x, y, r) in ((452, 884, 13), (488, 910, 9), (930, 790, 11),
                      (962, 824, 8), (540, 786, 8), (420, 848, 7)):
        ellipse(x, y, r, r * 0.55, COFFEE)

    # paw-print trail: from the spill, straight to the cat
    def paw(x, y, s, ang, rgb):
        ellipse(x, y, 15 * s, 12 * s, rgb, rot=ang)
        for dx, dy in ((-17, -13), (-6, -19), (6, -19), (17, -13)):
            a = math.radians(ang)
            ellipse(x + (dx * math.cos(a) - dy * math.sin(a)) * s,
                    y + (dx * math.sin(a) + dy * math.cos(a)) * s,
                    6 * s, 8 * s, rgb, rot=ang)
    paw(648, 952, 1.2, -28, COFFEE)
    paw(556, 928, 1.1, 20, COFFEE)
    paw(492, 956, 1.0, -22, mix(COFFEE, RUG, 0.1))

    # ---- cat shadow
    ellipse(360, 908, 220, 36, C("5d9488"))

    # ---- tail: curls around the front, tip pointing at the mug
    curve([(528, 892), (636, 928), (724, 920), (766, 884)], 29, FUR_D)
    curve([(528, 884), (634, 920), (718, 912), (758, 880)], 23, FUR)
    for (x, y) in ((610, 916), (668, 922), (718, 908)):
        capsule(x, y - 17, x + 7, y + 15, 7, FUR_D)
    ellipse(764, 878, 27, 22, CREAM, rot=-32)

    # ---- body: a prim pear, sitting bolt upright
    ellipse(378, 668, 196, 238, FUR)
    ellipse(378, 700, 168, 210, FUR_L)
    ellipse(378, 716, 118, 178, CREAM)                 # chest/belly
    # haunches
    ellipse(222, 820, 92, 84, FUR)
    ellipse(534, 820, 92, 84, FUR)
    ellipse(222, 826, 66, 60, FUR_L)
    ellipse(534, 826, 66, 60, FUR_L)
    # side stripes
    for i, y in enumerate((596, 650, 704)):
        capsule(206, y, 252, y + 16, 9, FUR_D)
        capsule(550, y, 504, y + 16, 9, FUR_D)

    # ---- front legs, paws placed with exaggerated neatness
    rrect(300, 712, 56, 168, 26, FUR_L)
    rrect(400, 712, 56, 168, 26, FUR_L)
    ellipse(328, 884, 44, 26, CREAM)                   # clean paw
    ellipse(428, 884, 50, 29, COFFEE_L)                # THE paw
    ellipse(428, 875, 41, 21, COFFEE)
    for (x, y, r) in ((416, 848, 8), (432, 824, 6), (414, 802, 5), (438, 852, 5)):
        ellipse(x, y, r, r * 1.3, COFFEE)  # splatter up the guilty leg
    for dx in (-18, 0, 18):                            # toe beans lines
        capsule(328 + dx, 866, 328 + dx, 884, 3, C("d9c9ae"))
        capsule(428 + dx, 866, 428 + dx, 884, 3, C("2e1a0c"))
    # hind paws peeking out
    ellipse(216, 896, 52, 24, CREAM, rot=8)
    ellipse(542, 896, 52, 24, CREAM, rot=-8)

    # ---- head: big, round, turned pointedly away from the mug
    # ears
    poly([(252, 392), (238, 238), (356, 318)], FUR)
    poly([(504, 392), (518, 238), (400, 318)], FUR)
    poly([(268, 366), (260, 272), (332, 322)], PINK)
    poly([(488, 366), (496, 272), (424, 322)], PINK)
    ellipse(378, 438, 176, 156, FUR)
    ellipse(378, 452, 158, 140, FUR_L)
    # forehead stripes
    for dx in (-52, 0, 52):
        capsule(378 + dx, 306, 378 + dx, 344, 8, FUR_D)
    # muzzle
    ellipse(378, 512, 96, 62, CREAM)
    # blush: the picture of innocence
    ellipse(272, 500, 34, 20, PINK, rot=-12)
    ellipse(484, 500, 34, 20, PINK, rot=12)

    # HUGE innocent eyes, gazing up and AWAY from the mug (to the left)
    for cx in (308, 448):
        ellipse(cx, 438, 46, 56, WHITE)
        ellipse(cx - 16, 418, 27, 34, C("3a6ea5"))     # iris, up-left
        ellipse(cx - 18, 414, 15, 20, INK)             # pupil
        ellipse(cx - 26, 400, 10, 12, WHITE)           # sparkle
        ellipse(cx - 4, 430, 5, 6, WHITE)
        arc(cx, 436, 48, 58, 195, 345, 6, INK)         # upper lash line
    # raised, angelic brows
    arc(308, 372, 44, 26, 200, 340, 7, FUR_D)
    arc(448, 372, 44, 26, 200, 340, 7, FUR_D)
    # nose + tiny pursed "who, me?" mouth, offset away from the mug
    poly([(362, 492), (394, 492), (378, 510)], C("e2798a"))
    arc(360, 514, 20, 15, 15, 165, 5, INK)
    arc(398, 514, 20, 15, 15, 165, 5, INK)
    ellipse(430, 540, 13, 16, C("b3546a"))             # small o of surprise
    ellipse(430, 540, 7, 10, C("7c3547"))
    # whiskers, serenely unbothered
    for dy, tilt in ((-14, -10), (2, 0), (18, 12)):
        capsule(292, 500 + dy, 176, 492 + dy + tilt, 3.5, C("e8e2d4"))
        capsule(464, 500 + dy, 580, 492 + dy + tilt, 3.5, C("e8e2d4"))

    # one nervous sweat drop betrays the act
    poly([(566, 372), (546, 420), (586, 420)], C("7ec8e3"))
    ellipse(566, 424, 21, 17, C("7ec8e3"))
    ellipse(558, 416, 6, 9, WHITE, rot=-20)

    # ---- the halo: tilted, because of course it is
    arc(378, 216, 104, 30, 0, 360, 13, GOLD, rot=-9)
    arc(378, 212, 104, 30, 150, 330, 6, GOLD_L, rot=-9)
    for (x, y, s) in ((548, 168, 13), (500, 258, 10),
                      (252, 272, 10)):
        poly([(x, y - s), (x + s * 0.28, y - s * 0.28), (x + s, y),
              (x + s * 0.28, y + s * 0.28), (x, y + s),
              (x - s * 0.28, y + s * 0.28), (x - s, y),
              (x - s * 0.28, y - s * 0.28)], GOLD_L)

    # ---- the mug: big, on its side, mouth toward the spill, still steaming
    ellipse(856, 908, 150, 26, C("5d9488"))            # shadow
    # handle, sticking up behind the body where everyone can see it
    arc(948, 606, 62, 88, -95, 175, 19, MUG_D, rot=16)
    arc(948, 606, 62, 88, -95, 175, 12, MUG, rot=16)
    # body: a tapered cylinder lying down, opening at lower-left
    poly([(706, 672), (916, 596), (972, 786), (762, 864)], MUG)
    poly([(706, 672), (916, 596), (938, 682), (728, 760)], C("e86060"))
    poly([(762, 864), (972, 786), (954, 830), (780, 904)], MUG_D)
    # base end (right)
    ellipse(944, 691, 38, 98, MUG_D, rot=20)
    ellipse(944, 691, 27, 82, C("c94040"), rot=20)
    # mouth rim + coffee still inside
    ellipse(734, 768, 46, 98, CREAM, rot=20)
    ellipse(734, 768, 36, 85, COFFEE, rot=20)
    ellipse(727, 736, 16, 36, COFFEE_L, rot=20)
    # label, helpfully denying everything
    rrect(806, 660, 152, 66, 12, CREAM, rot=-20)
    text("NOT ME!", 882, 693, 3.3, MUG_D, rot=-20)
    # drip running from the mouth into the puddle
    curve([(716, 848), (700, 872), (676, 884)], 10, COFFEE)
    # steam curls: it JUST happened
    for x0 in (678, 738):
        pts = [(x0 + 17 * math.sin(t / 26), 636 - t) for t in range(0, 128, 10)]
        curve(pts, 7, C("ffffff"))
    for x0 in (678, 738):
        pts = [(x0 + 17 * math.sin(t / 26), 636 - t) for t in range(0, 128, 10)]
        curve(pts, 3.5, C("e8ddc8"))

    # foreground spill washing toward the viewer, paw prints leading home
    blob(796, 948, 246, 56, 0.14, COFFEE, seed=3.1)
    blob(772, 942, 190, 42, 0.16, COFFEE_L, seed=0.9)
    ellipse(700, 930, 52, 10, C("9a6535"), rot=-6)
    paw(636, 962, 1.15, -28, COFFEE)
    paw(548, 938, 1.05, 20, COFFEE)
    paw(486, 964, 0.95, -22, mix(COFFEE, RUG, 0.08))

# ------------------------------------------------------------------- PNG
def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(S):
                base = ((y * S + dy) * CW + x * S) * 3
                for dx in range(S):
                    i = base + dx * 3
                    r += px[i]
                    g += px[i + 1]
                    b += px[i + 2]
            j = (y * W + x) * 3
            n = S * S
            out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
    return out


def write_png(path, rgb):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += rgb[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    scene()
    rgb = downsample()
    out_dir = "/output" if os.path.isdir("/output") else "output"
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = write_png(path, rgb)
    print(f"wrote {path}: {W}x{H}, {size} bytes")


if __name__ == "__main__":
    main()
