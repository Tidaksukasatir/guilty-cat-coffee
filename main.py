#!/usr/bin/env python3
"""Entry for the make.fun bounty "Caught Red-Handed: The Guilty Cat".

Draws one cartoon frame with nothing but the standard library: a very
guilty orange cat sitting bolt upright beside a freshly knocked-over
coffee mug, one paw still raised, coffee spreading across the floor,
eyes slid sideways toward the viewer, insisting through a speech
bubble that it was only inspecting the gravity.

The picture is painted on a supersampled canvas and box-downscaled for
smooth edges, then written as a PNG to entry.png in the output
directory ($MAKEFUN_OUTPUT_DIR, default /output).
"""

import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
W = H = 1024           # final image size
CW, CH = W * SS, H * SS

# palette (r, g, b)
WALL = (250, 238, 214)
WALL_SHADE = (243, 222, 186)
FLOOR = (196, 141, 96)
FLOOR_LINE = (172, 118, 76)
RUG = (176, 72, 72)
RUG_EDGE = (146, 54, 54)
CAT = (240, 148, 52)
CAT_DARK = (214, 116, 34)
CAT_CREAM = (255, 236, 205)
PINK = (244, 150, 150)
INK = (52, 36, 28)
WHITE = (255, 252, 246)
COFFEE = (92, 54, 30)
COFFEE_LIGHT = (128, 82, 46)
MUG = (64, 116, 178)
MUG_DARK = (46, 88, 140)
STEAM = (210, 196, 178)
BUBBLE = (255, 255, 255)

canvas = bytearray(CW * CH * 3)


def put(x, y, color):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        canvas[i:i + 3] = bytes(color)


def blend(x, y, color, alpha):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        for k in range(3):
            canvas[i + k] = int(canvas[i + k] * (1 - alpha) + color[k] * alpha)


def rect(x0, y0, x1, y1, color):
    for y in range(max(0, y0), min(CH, y1)):
        row = y * CW * 3
        seg = bytes(color) * (min(CW, x1) - max(0, x0))
        canvas[row + max(0, x0) * 3: row + min(CW, x1) * 3] = seg


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(cy - ry, cy + ry + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = int(rx * math.sqrt(1 - t * t))
        if alpha >= 1.0:
            rect(cx - dx, y, cx + dx + 1, y + 1, color)
        else:
            for x in range(cx - dx, cx + dx + 1):
                blend(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def polygon(points, color):
    ys = [p[1] for p in points]
    for y in range(min(ys), max(ys) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x0, y0 = points[i]
            x1, y1 = points[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                nodes.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(int(nodes[i]), y, int(nodes[i + 1]) + 1, y + 1, color)


def thick_line(x0, y0, x1, y1, width, color, alpha=1.0):
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    r = width // 2
    for s in range(steps + 1):
        x = x0 + (x1 - x0) * s // steps
        y = y0 + (y1 - y0) * s // steps
        circle(x, y, r, color, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, color, alpha=1.0):
    steps = 90
    prev = None
    for s in range(steps + 1):
        a = a0 + (a1 - a0) * s / steps
        x = int(cx + rx * math.cos(a))
        y = int(cy + ry * math.sin(a))
        if prev:
            thick_line(prev[0], prev[1], x, y, width, color, alpha)
        prev = (x, y)


def S(v):
    """Scale a final-image coordinate to the supersampled canvas."""
    return int(v * SS)


# ---- tiny 5x7 bitmap font (only the glyphs the caption needs) ----
FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "C": [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    "E": ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    "G": [".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."],
    "H": ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "I": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    "J": ["..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."],
    "L": ["#....", "#....", "#....", "#....", "#....", "#....", "#####"],
    "N": ["#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"],
    "O": [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "P": ["####.", "#...#", "#...#", "####.", "#....", "#....", "#...."],
    "R": ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    "S": [".####", "#....", "#....", ".###.", "....#", "....#", "####."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    "U": ["#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    "V": ["#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."],
    "W": ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    "Y": ["#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."],
    ".": [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    " ": ["....."] * 7,
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(s, cx, cy, scale, color):
    x = cx - text_width(s, scale) // 2
    y = cy - 7 * scale // 2
    for ch in s:
        glyph = FONT[ch]
        for row in range(7):
            for col in range(5):
                if glyph[row][col] == "#":
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale, y + (row + 1) * scale, color)
        x += 6 * scale


def rounded_rect(x0, y0, x1, y1, r, color):
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in [(x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)]:
        circle(cx, cy, r, color)


def paint():
    # room: wall, skirting, floorboards
    rect(0, 0, CW, S(640), WALL)
    rect(0, S(600), CW, S(640), WALL_SHADE)
    rect(0, S(640), CW, CH, FLOOR)
    for i, y in enumerate(range(700, 1024, 64)):
        rect(0, S(y), CW, S(y) + SS * 3, FLOOR_LINE)
    # window light patch on the wall
    polygon([(S(660), S(60)), (S(960), S(60)), (S(900), S(430)),
             (S(610), S(430))], (252, 244, 222))
    # rug under the scene of the crime
    ellipse(S(512), S(880), S(440), S(105), RUG_EDGE)
    ellipse(S(512), S(872), S(425), S(97), RUG)

    # coffee spill: a spreading puddle with splashes and drips
    ellipse(S(700), S(858), S(215), S(46), COFFEE)
    ellipse(S(640), S(845), S(150), S(34), COFFEE_LIGHT)
    ellipse(S(845), S(880), S(95), S(24), COFFEE)
    ellipse(S(520), S(885), S(70), S(17), COFFEE)
    for x, y, r in [(905, 845, 13), (935, 875, 9), (470, 860, 10),
                    (880, 815, 8), (500, 905, 8), (960, 905, 7)]:
        ellipse(S(x), S(y), S(r), S(r) // 2, COFFEE)
    # paw prints walking away from the puddle, evidence trailing off
    for x, y, flip in [(560, 925, 1), (640, 950, -1), (725, 928, 1),
                       (805, 955, -1)]:
        ellipse(S(x), S(y), S(17), S(12), COFFEE)
        for dx in (-16, 0, 16):
            ellipse(S(x + dx), S(y - 17), S(6), S(8), COFFEE)

    # knocked-over mug on its side, mouth toward the spill
    polygon([(S(735), S(742)), (S(875), S(718)), (S(895), S(812)),
             (S(758), S(838))], MUG)
    polygon([(S(735), S(742)), (S(875), S(718)), (S(882), S(752)),
             (S(744), S(778))], MUG_DARK)
    ellipse(S(748), S(790), S(20), S(50), MUG_DARK)          # open mouth
    ellipse(S(748), S(790), S(13), S(40), COFFEE)            # coffee inside
    arc(S(878), S(768), S(46), S(40), -1.25, 1.25, S(15), MUG_DARK)  # handle
    # steam curling up from the wreck
    for x, ph in [(745, 0.0), (800, 1.4)]:
        prev = None
        for s in range(41):
            t = s / 40
            px = S(x + 22 * math.sin(ph + t * 5.2))
            py = S(715 - t * 120)
            if prev:
                thick_line(prev[0], prev[1], px, py, S(7), STEAM, 0.75)
            prev = (px, py)

    # ---- the cat: sitting bolt upright, innocence overacted ----
    cx = S(395)
    # tail curled around the front, tip twitching up
    arc(cx + S(30), S(845), S(205), S(62), 0.15, 2.6, S(46), CAT_DARK)
    arc(cx + S(30), S(845), S(205), S(62), 0.15, 2.6, S(34), CAT)
    circle(cx + S(228), S(800), S(30), CAT)
    circle(cx + S(228), S(800), S(30), CAT_DARK, 0.0)
    # body: a guilty pear
    ellipse(cx, S(665), S(185), S(215), CAT)
    ellipse(cx, S(725), S(118), S(140), CAT_CREAM)           # belly
    # body stripes
    for y, w in [(560, 150), (615, 172), (672, 182)]:
        arc(cx, S(y), S(w), S(46), 0.5, 1.15, S(13), CAT_DARK)
        arc(cx, S(y), S(w), S(46), math.pi - 1.15, math.pi - 0.5,
            S(13), CAT_DARK)
    # front legs planted stiffly, paws together like a suspect
    for dx in (-62, 62):
        ellipse(cx + S(dx), S(790), S(42), S(105), CAT)
        ellipse(cx + S(dx), S(878), S(52), S(30), CAT_CREAM)
        for toe in (-20, 0, 20):
            thick_line(cx + S(dx + toe), S(862), cx + S(dx + toe),
                       S(884), S(5), CAT_DARK)
    # raised right paw, frozen mid-swipe, still dripping
    thick_line(cx + S(150), S(640), cx + S(255), S(520), S(64), CAT)
    circle(cx + S(268), S(500), S(52), CAT)
    circle(cx + S(268), S(500), S(34), CAT_CREAM)
    for dx, dy in [(-30, -28), (0, -40), (30, -28)]:
        circle(cx + S(268 + dx), S(500 + dy), S(15), PINK)
    circle(cx + S(268), S(512), S(19), PINK)
    ellipse(cx + S(285), S(600), S(9), S(16), COFFEE)        # drip
    ellipse(cx + S(250), S(655), S(7), S(12), COFFEE)

    # head
    hx, hy = cx, S(415)
    # ears flattened sideways in shame
    polygon([(hx - S(120), hy - S(95)), (hx - S(215), hy - S(150)),
             (hx - S(185), hy - S(35))], CAT)
    polygon([(hx + S(120), hy - S(95)), (hx + S(215), hy - S(150)),
             (hx + S(185), hy - S(35))], CAT)
    polygon([(hx - S(128), hy - S(88)), (hx - S(188), hy - S(128)),
             (hx - S(170), hy - S(52))], PINK)
    polygon([(hx + S(128), hy - S(88)), (hx + S(188), hy - S(128)),
             (hx + S(170), hy - S(52))], PINK)
    circle(hx, hy, S(168), CAT)
    # forehead stripes
    for dx in (-58, 0, 58):
        thick_line(hx + S(dx), hy - S(158), hx + S(dx), hy - S(108),
                   S(15), CAT_DARK)
    # muzzle
    ellipse(hx, hy + S(82), S(96), S(66), CAT_CREAM)
    # huge guilty eyes, pupils slid hard toward the viewer-left
    for dx in (-72, 72):
        ellipse(hx + S(dx), hy - S(12), S(52), S(62), WHITE)
        ellipse(hx + S(dx), hy - S(12), S(52), S(62), INK, 0.0)
        circle(hx + S(dx - 26), hy + S(2), S(27), INK)
        circle(hx + S(dx - 36), hy - S(12), S(10), WHITE)
        # heavy guilty eyelids, half-mast
        arc(hx + S(dx), hy - S(20), S(54), S(58), math.pi * 1.08,
            math.pi * 1.92, S(13), CAT_DARK)
    # worried brows angled up in the middle
    thick_line(hx - S(118), hy - S(92), hx - S(38), hy - S(112),
               S(13), CAT_DARK)
    thick_line(hx + S(118), hy - S(92), hx + S(38), hy - S(112),
               S(13), CAT_DARK)
    # nose and a small, tight, lying mouth
    polygon([(hx - S(22), hy + S(48)), (hx + S(22), hy + S(48)),
             (hx, hy + S(72))], PINK)
    arc(hx - S(26), hy + S(74), S(27), S(20), 0.15, math.pi - 0.4,
        S(8), INK)
    arc(hx + S(26), hy + S(74), S(27), S(20), 0.4, math.pi - 0.15,
        S(8), INK)
    # whiskers drooping
    for side in (-1, 1):
        for i, dy in enumerate((-6, 16, 38)):
            thick_line(hx + side * S(95), hy + S(52 + dy),
                       hx + side * S(215), hy + S(66 + dy + i * 14),
                       S(6), (255, 248, 235))
    # coffee splatter on the chest: the smoking gun
    for x, y, r in [(352, 640, 12), (388, 678, 8), (330, 700, 7),
                    (415, 625, 6)]:
        circle(S(x), S(y), S(r), COFFEE)

    # speech bubble: the alibi
    bx0, by0, bx1, by1 = S(468), S(52), S(985), S(196)
    rounded_rect(bx0 - S(6), by0 - S(6), bx1 + S(6), by1 + S(6), S(42), INK)
    rounded_rect(bx0, by0, bx1, by1, S(38), BUBBLE)
    polygon([(S(560), by1 - S(4)), (S(640), by1 - S(4)),
             (S(505), S(300))], INK)
    polygon([(S(572), by1 - S(10)), (S(628), by1 - S(10)),
             (S(518), S(288))], BUBBLE)
    draw_text("I WAS JUST INSPECTING", S(726), S(102), 7, INK)
    draw_text("THE GRAVITY.", S(726), S(158), 7, INK)


def downscale():
    out = bytearray(W * H * 3)
    n = SS * SS
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                row = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = row + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            o = (y * W + x) * 3
            out[o], out[o + 1], out[o + 2] = r // n, g // n, b // n
    return out


def write_png(path, pixels):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    paint()
    pixels = downscale()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        size = write_png(os.path.join(out_dir, "entry.png"), pixels)
        print(f"wrote entry.png ({W}x{H}, {size} bytes)")
    except OSError as exc:
        print(f"could not write entry.png: {exc}")


if __name__ == "__main__":
    main()
