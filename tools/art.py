#!/usr/bin/env python3
"""A Fazenda do Saci: the pictures (this project's own, drawn in code).

draw(room) -> (Grid, {patch name: Grid}): the room (rows 0-127) and its changed versions (the
compiler stores the difference as a patch). screens() -> (title, ending).
L[room][object] = (x0, x1, y0, y1): where each thing is (pairs, rows), shared with tools/game.py.

Colors (tools/gfx.py): K black, W white, G green, B blue (palette 0); C cyan, R red (palette 1).
The night is blue and black; the houses are white with blue doors and windows (as in old Minas
Gerais); fire and the Saci's cap are red, kept apart from blue and green (a byte has one palette).
A pair is about 1.8 rows wide on the screen: circles are drawn as ellipses rx = ry / 1.8.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx import Grid, K, W, G, B, C, R, BAYER as BAYER_M  # noqa: E402
import font  # noqa: E402

ASPECT = 1.8
FLOOR = {}          # room -> the heroes' feet row (tools/game.py)
L = {}              # room -> {object: (x0, x1, y0, y1)}


# --- drawing tools -------------------------------------------------------------------------------
def BAYER(x, y):
    return BAYER_M[y % 4][x % 4]


def copy(g):
    v = Grid()
    v.c = [row[:] for row in g.c]
    return v


def dith(g, x0, y0, x1, y1, a, b, t):
    """Rectangle (inclusive) dithered: t of a, 1 - t of b."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g.mix(x, y, a, b, t)


def vgrad(g, x0, y0, x1, y1, a, b, t0, t1):
    for y in range(y0, y1 + 1):
        t = t0 + (t1 - t0) * (y - y0) / max(1, y1 - y0)
        for x in range(x0, x1 + 1):
            g.mix(x, y, a, b, t)


def poly(g, pts, col):
    """A filled polygon (points in pairs, rows); col a color or a function (x, y) -> color."""
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(191, int(max(ys))) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
            if (ya <= y + 0.5 < yb) or (yb <= y + 0.5 < ya):
                xs.append(xa + (y + 0.5 - ya) * (xb - xa) / (yb - ya))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            for x in range(int(math.ceil(xs[i] - 0.5)), int(math.floor(xs[i + 1] - 0.5)) + 1):
                g.set(x, y, col(x, y) if callable(col) else col)


def ellipse(g, cx, cy, rx, ry, col):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        for x in range(int(cx - rx), int(cx + rx) + 1):
            if ((x - cx) / max(rx, 0.5)) ** 2 + ((y - cy) / max(ry, 0.5)) ** 2 <= 1:
                g.set(x, y, col(x, y) if callable(col) else col)


def line(g, x0, y0, x1, y1, col, w=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for i in range(n + 1):
        t = i / max(1, n)
        x, y = round(x0 + (x1 - x0) * t), round(y0 + (y1 - y0) * t)
        for k in range(w):
            g.set(x + k, y, col)


def frame(g, x0, y0, x1, y1, col, w=1):
    g.rect(x0, y0, x1 - x0 + 1, w, col)
    g.rect(x0, y1 - w + 1, x1 - x0 + 1, w, col)
    g.rect(x0, y0, w, y1 - y0 + 1, col)
    g.rect(x1 - w + 1, y0, w, y1 - y0 + 1, col)


def stars(g, x0, y0, x1, y1, n, seed):
    rng = random.Random(seed)
    for _ in range(n):
        x, y = rng.randint(x0, x1), rng.randint(y0, y1)
        if g.get(x, y) in (K, B):
            g.set(x, y, W)


def night_sky(g, y1, seed=1, glow=0.45):
    """Black above, a blue glow at the horizon, stars."""
    vgrad(g, 0, 0, 139, y1, B, K, 0.0, glow)
    stars(g, 0, 0, 139, int(y1 * 0.8), 40, seed)


def moon(g, cx, cy, r):
    ellipse(g, cx, cy, r / ASPECT + 0.3, r, W)
    ellipse(g, cx + r / ASPECT * 0.35, cy - r * 0.2, r / ASPECT * 0.25, r * 0.25,
            lambda x, y: B if (x + y) % 2 else W)


def hills(g, y_base, amp, seed, col, x0=0, x1=139):
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(3)]
    for x in range(x0, x1 + 1):
        h = amp * (0.5 + 0.3 * math.sin(x / 17 + ph[0]) + 0.15 * math.sin(x / 7 + ph[1]) +
                   0.05 * math.sin(x / 3 + ph[2]))
        for y in range(int(y_base - h), y_base + 1):
            g.set(x, y, col(x, y) if callable(col) else col)


def grass(g, y0, y1, x0=0, x1=139, t0=0.25, t1=0.6, seed=3):
    """Night grass: green on black, denser near; blades."""
    vgrad(g, x0, y0, x1, y1, G, K, t0, t1)
    rng = random.Random(seed)
    for _ in range((x1 - x0) * (y1 - y0) // 30):
        x, y = rng.randint(x0, x1), rng.randint(y0, y1)
        g.set(x, y, G)
        if y - 1 >= y0:
            g.set(x, y - 1, G)


def dirt(g, pts, t=0.3):
    poly(g, pts, lambda x, y: (W if (x * 3 + y * 5) % 23 == 0 else
                               (B if BAYER(x, y) < t * 16 else K)))


def planks_h(g, x0, y0, x1, y1, col=B, t=0.5, gap=6):
    """Floor boards (lines across)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (y - y0) % gap == gap - 1:
                g.set(x, y, K)
            else:
                g.mix(x, y, col, K, t + 0.15 * ((x // 23 + y // gap) % 2) - 0.1)


def planks_v(g, x0, y0, x1, y1, col=W, t=0.55, w=5):
    """Wooden boards (lines down)."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if (x - x0) % w == w - 1:
                g.set(x, y, K)
            else:
                g.mix(x, y, col, K, t)


def wall(g, x0, y0, x1, y1, t=0.72):
    """A white-washed wall in the lamp light."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            g.mix(x, y, W, K, t)


def text(g, x, y, s, col):
    """The game's font at pair x (each dot a pair)."""
    for i, ch in enumerate(s):
        for r, row in enumerate(font.glyph(ch)):
            for k, c in enumerate(row):
                if c == '#':
                    g.set(x + 5 * i + k, y + r, col)


def bigtext(g, x, y, s, col, sx=2, sy=3, shadow=None):
    for i, ch in enumerate(s):
        for r, row in enumerate(font.glyph(ch)):
            for k, c in enumerate(row):
                if c == '#':
                    for dy in range(sy):
                        for dx in range(sx):
                            if shadow:
                                g.set(x + (5 * i + k) * sx + dx + 1, y + r * sy + dy + 1, shadow)
                    for dy in range(sy):
                        for dx in range(sx):
                            g.set(x + (5 * i + k) * sx + dx, y + r * sy + dy, col)


def window(g, x0, y0, w, h, inside=None, frame_col=B, shutters=True):
    """A colonial window: blue frame, open blue shutters, the night (or a light) inside."""
    if inside is None:
        vgrad(g, x0 + 1, y0 + 1, x0 + w - 2, y0 + h - 2, B, K, 0.15, 0.35)
    else:
        dith(g, x0 + 1, y0 + 1, x0 + w - 2, y0 + h - 2, inside, K, 0.6)
    frame(g, x0, y0, x0 + w - 1, y0 + h - 1, frame_col)
    g.rect(x0 + w // 2, y0, 1, h, frame_col)
    g.rect(x0, y0 + h // 2, w, 1, frame_col)
    if shutters:
        sw = max(2, w // 2 - 1)
        for xs in (x0 - sw, x0 + w):
            for y in range(y0, y0 + h):
                for x in range(xs, xs + sw):
                    g.set(x, y, B if (y - y0) % 3 else K)


def door(g, x0, y0, w, h, col=B, open_=False):
    if open_:
        g.rect(x0, y0, w, h, K)
        dith(g, x0 + 1, y0 + 2, x0 + w - 2, y0 + h - 1, B, K, 0.15)
    else:
        for y in range(y0, y0 + h):
            for x in range(x0, x0 + w):
                g.set(x, y, col if (x - x0) % 4 else K)
        g.set(x0 + w - 3, y0 + h // 2, W)
    frame(g, x0 - 1, y0 - 1, x0 + w, y0 + h - 1, W)


def tree(g, x, y_base, h, seed, col=G, dark=0.35):
    """A night tree: a black trunk, a dark green crown."""
    rng = random.Random(seed)
    g.rect(x - 1, y_base - h // 2, 3, h // 2, K)
    for _ in range(9):
        cx = x + rng.uniform(-h / 5, h / 5)
        cy = y_base - h * rng.uniform(0.55, 0.95)
        r = h * rng.uniform(0.18, 0.3)
        ellipse(g, cx, cy, r / ASPECT * 1.4, r, lambda xx, yy: col if BAYER(xx, yy) < dark * 16 else K)


def footprint(g, x, y, left):
    """A footprint pointing left or right (the toes ahead)."""
    if left:
        g.rect(x + 1, y, 3, 2, W)
        g.set(x, y - 1, W)
        g.set(x, y + 2, W)
    else:
        g.rect(x, y, 3, 2, W)
        g.set(x + 3, y - 1, W)
        g.set(x + 3, y + 2, W)


def arrow_exit(g, x, y, left):
    """A small exit mark at the edge of the floor."""
    for i in range(4):
        if left:
            g.rect(x + i, y - i, 1, 2 * i + 1, W)
        else:
            g.rect(x + 3 - i, y - i, 1, 2 * i + 1, W)


def person(g, x, y_base, h, dress, scarf=None, skin=W, hair=K, apron=None, face=1):
    """A simple standing person (the people of the farm): x the left pair, 8 pairs wide."""
    hd = h // 5
    ellipse(g, x + 4, y_base - h + hd // 2 + 1, 2.2, hd / 2 + 1, skin)
    if scarf:
        g.rect(x + 2, y_base - h, 5, hd // 2, scarf)
    else:
        g.rect(x + 2, y_base - h, 5, 2, hair)
    g.set(x + 4 + face, y_base - h + hd // 2, K)
    poly(g, [(x + 2, y_base - h + hd + 1), (x + 6, y_base - h + hd + 1), (x + 8, y_base - 4),
             (x, y_base - 4)], dress)
    if apron:
        poly(g, [(x + 3, y_base - h + hd + 8), (x + 5, y_base - h + hd + 8), (x + 6, y_base - 6),
                 (x + 2, y_base - 6)], apron)
    g.rect(x + 2, y_base - 4, 1, 4, skin)
    g.rect(x + 5, y_base - 4, 1, 4, skin)


def fire(g, x0, y0, w, h, seed):
    rng = random.Random(seed)
    for x in range(x0, x0 + w):
        top = y0 + rng.randint(0, h // 2)
        for y in range(top, y0 + h):
            g.set(x, y, R if (y - top) < (y0 + h - top) * 0.6 or (x + y) % 2 else W)


def jeep(g, x, y):
    """Dr. Grileiro's jeep: green, a white windscreen frame, black wheels."""
    g.rect(x, y, 30, 12, G)
    g.rect(x + 18, y - 9, 2, 9, W)
    g.rect(x + 2, y - 2, 14, 2, G)
    ellipse(g, x + 6, y + 13, 3, 5, K)
    ellipse(g, x + 24, y + 13, 3, 5, K)
    ellipse(g, x + 6, y + 13, 1, 2, W)
    ellipse(g, x + 24, y + 13, 1, 2, W)
    g.rect(x + 29, y + 2, 2, 3, W)


def house_front(g, x0, x1, y_top, y_base):
    """The farmhouse seen from outside: white walls, a red tile roof, blue windows."""
    poly(g, [(x0 - 4, y_top + 12), (x0 + 6, y_top), (x1 - 6, y_top), (x1 + 4, y_top + 12)],
         lambda x, y: R if (y - y_top) % 3 else K)
    for y in range(y_top + 12, y_base + 1):
        for x in range(x0, x1 + 1):
            g.mix(x, y, W, K, 0.8)
    for wx in range(x0 + 6, x1 - 8, 18):
        window(g, wx, y_top + 20, 8, 16)


def interior(g, floor_y=106, t=0.78):
    """Plaster above, the blue painted lower wall (the "barrado" of old Minas houses) below."""
    wall(g, 0, 0, 139, floor_y - 1, t * 0.62)
    for y in range(62, floor_y - 2):
        for x in range(140):
            g.mix(x, y, B, K, 0.55)
    g.rect(0, 61, 140, 1, W)
    g.rect(0, 0, 140, 4, K)
    for x in range(0, 140):                 # the skirting board
        g.set(x, floor_y - 2, B)
        g.set(x, floor_y - 1, K)
    planks_h(g, 0, floor_y, 139, 127, B, 0.42, 6)


# --- the places ----------------------------------------------------------------------------------
def porteira(v):
    g = Grid()
    FLOOR['porteira'] = 122
    night_sky(g, 70, seed=11)
    moon(g, 112, 18, 9)
    hills(g, 74, 22, 5, K)
    hills(g, 80, 12, 9, lambda x, y: G if BAYER(x, y) < 3 else K)
    grass(g, 78, 127, t0=0.15, t1=0.5)
    dirt(g, [(0, 92), (30, 86), (70, 84), (139, 96), (139, 127), (0, 127)], 0.35)
    for x in range(2, 40, 9):               # the fence
        g.rect(x, 78, 2, 30, W)
        dith(g, x + 1, 80, x + 1, 107, K, W, 0.4)
    for y in (84, 96):
        g.rect(2, y, 38, 2, W)
    gx0, gx1 = 44, 98                       # the arch and its sign
    g.rect(gx0 - 4, 50, 4, 60, W)
    g.rect(gx1, 50, 4, 60, W)
    dith(g, gx0 - 2, 52, gx0 - 1, 108, K, W, 0.3)
    dith(g, gx1 + 2, 52, gx1 + 3, 108, K, W, 0.3)
    g.rect(gx0 - 6, 46, gx1 - gx0 + 16, 4, W)
    g.rect(gx0 + 2, 30, gx1 - gx0 - 4, 15, B)
    frame(g, gx0 + 2, 30, gx1 - 3, 44, W)
    text(g, gx0 + 6, 32, 'BOA VISTA', W)
    if v != 'open':
        for y in range(62, 108, 9):         # the gate's planks
            g.rect(gx0, y, gx1 - gx0, 4, W)
            dith(g, gx0, y + 3, gx1 - 1, y + 3, K, W, 0.5)
        line(g, gx0, 106, gx1 - 1, 62, W, 2)
    for x in range(104, 138, 9):
        g.rect(x, 78, 2, 30, W)
    for y in (84, 96):
        g.rect(104, y, 34, 2, W)
    arrow_exit(g, 134, 114, left=False)
    if v == 'end':                          # the doctor's jeep, the doctor (a white suit, a hat)
        jeep(g, 4, 94)
        person(g, 34, 120, 42, W, face=1)
        g.rect(35, 76, 7, 2, K)
        g.rect(36, 73, 5, 3, K)
    L['porteira'] = {
        'placa': (gx0 + 2, gx1 - 3, 30, 44),
        'porteira': (gx0, gx1 - 1, 60, 110),
        'estrada': (0, 30, 86, 127),
        'terreiro': (128, 139, 100, 127),
        'cerca': (2, 39, 78, 108),
    }
    return g


def terreiro(v):
    g = Grid()
    FLOOR['terreiro'] = 124
    night_sky(g, 60, seed=21)
    moon(g, 20, 14, 7)
    hills(g, 60, 14, 2, K)
    house_front(g, 70, 136, 24, 86)
    g.rect(96, 66, 12, 20, K)               # the porch's opening
    dith(g, 97, 67, 106, 85, B, K, 0.2)
    for i in range(3):                      # the steps
        g.rect(92 - 2 * i, 86 + 3 * i, 20 + 4 * i, 3, W if i % 2 == 0 else B)
    grass(g, 62, 127, t0=0.2, t1=0.55, seed=4)
    dirt(g, [(0, 104), (60, 98), (90, 95), (112, 96), (139, 104), (139, 127), (0, 127)], 0.3)
    wx = 24                                 # the well
    ellipse(g, wx + 9, 98, 10, 4, K)
    for y in range(86, 100):
        for x in range(wx, wx + 19):
            g.set(x, y, W if (x // 3 + y // 3) % 2 == 0 and (y % 3) else K)
    ellipse(g, wx + 9, 86, 9, 3, K)
    g.rect(wx + 1, 60, 2, 26, W)
    g.rect(wx + 16, 60, 2, 26, W)
    poly(g, [(wx - 3, 62), (wx + 9, 52), (wx + 21, 62)], lambda x, y: R if (y % 3) else K)
    g.rect(wx + 2, 66, 15, 2, W)
    g.rect(wx + 9, 68, 1, 12, W)            # the rope
    arrow_exit(g, 1, 116, left=True)
    arrow_exit(g, 134, 116, left=False)
    L['terreiro'] = {
        'poco': (wx - 2, wx + 20, 54, 102),
        'casa': (90, 112, 60, 96),
        'porteira': (0, 10, 100, 127),
        'curral': (128, 139, 100, 127),
        'casa_parede': (70, 136, 24, 86),
    }
    return g


def varanda(v):
    g = Grid()
    FLOOR['varanda'] = 120
    wall(g, 0, 0, 139, 104, 0.5)
    for y in range(66, 104):
        for x in range(140):
            g.mix(x, y, B, K, 0.55)
    g.rect(0, 65, 140, 1, W)
    g.rect(0, 0, 140, 8, K)
    for x in range(0, 140, 4):              # the roof tiles' edge
        ellipse(g, x + 2, 7, 2, 3, R)
    planks_h(g, 0, 105, 139, 127, B, 0.45, 5)
    for x in (4, 132):                      # the columns
        g.rect(x, 10, 5, 95, W)
        dith(g, x + 4, 10, x + 4, 104, K, W, 0.5)
    door(g, 58, 40, 24, 65, open_=(v == 'open'))
    g.rect(69, 40, 1, 65, K)
    window(g, 20, 36, 16, 26)
    window(g, 104, 36, 16, 26)
    for x in range(12, 50):                 # the hammock: green and white stripes
        sag = 26 * math.sin(math.pi * (x - 12) / 38)
        y = int(54 + sag * 0.6)
        for k in range(5):
            g.set(x, y + k, G if (x // 2) % 2 else W)
    line(g, 9, 50, 12, 55, W)
    line(g, 50, 55, 54, 48, W)
    g.rect(96, 96, 28, 3, W)                # a bench and a plant pot
    g.rect(98, 99, 2, 8, W)
    g.rect(120, 99, 2, 8, W)
    ellipse(g, 30, 98, 4, 7, G)
    g.rect(27, 100, 7, 6, R)
    arrow_exit(g, 1, 114, left=True)
    L['varanda'] = {
        'porta': (58, 81, 40, 104),
        'rede': (12, 50, 48, 72),
        'janela': (20, 35, 36, 61),
        'banco': (96, 123, 94, 106),
        'terreiro': (0, 10, 106, 127),
    }
    return g


def sala(v):
    g = Grid()
    FLOOR['sala'] = 122
    interior(g)
    door(g, 6, 44, 18, 62)                  # to the porch
    door(g, 116, 44, 18, 62)                # to the kitchen
    door(g, 62, 44, 16, 62, col=B)          # to the hallway
    cx = 36                                 # the grandfather clock
    g.rect(cx, 26, 14, 80, K)
    dith(g, cx + 1, 27, cx + 12, 104, B, K, 0.55)
    ellipse(g, cx + 7, 38, 5, 8, W)
    if v == 'fixed':
        line(g, cx + 7, 38, cx + 10, 34, K)
        line(g, cx + 7, 38, cx + 7, 32, K)
    else:
        line(g, cx + 7, 38, cx + 4, 34, K)
        line(g, cx + 7, 38, cx + 7, 44, K)
    g.rect(cx + 6, 52, 2, 26, W)            # the pendulum
    ellipse(g, cx + 7, 80, 2, 4, W)
    px0 = 88                                # grandpa's portrait
    g.rect(px0, 24, 20, 32, W)
    g.rect(px0 + 2, 26, 16, 28, K)
    if v != 'moved':
        dith(g, px0 + 3, 27, px0 + 16, 52, B, K, 0.3)
        ellipse(g, px0 + 10, 36, 4, 7, W)   # grandpa: a white beard, a hat
        g.rect(px0 + 5, 28, 10, 2, K)
        g.rect(px0 + 7, 26, 6, 3, K)
        poly(g, [(px0 + 7, 40), (px0 + 13, 40), (px0 + 11, 48), (px0 + 9, 48)], W)
        g.set(px0 + 8, 35, K)
        g.set(px0 + 12, 35, K)
        poly(g, [(px0 + 4, 46), (px0 + 16, 46), (px0 + 16, 53), (px0 + 4, 53)], B)
    else:
        dith(g, px0 + 2, 26, px0 + 17, 53, W, K, 0.4)
    g.rect(86, 86, 26, 18, G)               # a sofa
    dith(g, 86, 84, 111, 88, G, K, 0.6)
    g.rect(84, 82, 3, 22, G)
    g.rect(111, 82, 3, 22, G)
    L['sala'] = {
        'relogio': (cx, cx + 13, 26, 105),
        'retrato': (px0, px0 + 19, 24, 55),
        'varanda': (6, 23, 44, 105),
        'cozinha': (116, 133, 44, 105),
        'corredor': (62, 77, 44, 105),
        'sofa': (84, 113, 82, 104),
    }
    return g


def cozinha(v):
    g = Grid()
    FLOOR['cozinha'] = 122
    interior(g, t=0.7)
    door(g, 4, 44, 18, 62)                  # to the living room
    door(g, 120, 44, 16, 62, col=G)         # the back door, to the yard
    sx = 70                                 # the wood stove
    dith(g, sx, 74, sx + 39, 105, W, K, 0.75)
    g.rect(sx, 72, 40, 3, K)
    g.rect(sx + 4, 84, 14, 14, K)
    fire(g, sx + 5, 88, 12, 10, 3)
    g.rect(sx + 26, 30, 6, 42, W)           # the chimney
    dith(g, sx + 27, 30, sx + 31, 71, K, W, 0.3)
    ellipse(g, sx + 10, 68, 5, 4, K)        # a pot
    ellipse(g, sx + 18, 69, 3, 3, B)
    g.rect(26, 88, 34, 3, W)                # the table, the basket of pão de queijo
    g.rect(28, 91, 2, 15, W)
    g.rect(56, 91, 2, 15, W)
    ellipse(g, 38, 85, 6, 4, B)
    if v != 'nopao':
        for (dx, dy) in ((-3, -1), (0, -2), (3, -1), (-1, 1), (2, 1)):
            ellipse(g, 38 + dx, 84 + dy, 1.2, 1.5, W)
    g.rect(24, 52, 30, 2, W)                # the shelf, the matches
    for i, x in enumerate(range(26, 44, 6)):
        ellipse(g, x + 2, 48, 2, 4, B if i % 2 else W)
    if v != 'nofosf':
        g.rect(46, 48, 5, 4, G)
        g.rect(47, 49, 3, 1, W)
    person(g, 110, 106, 40, B, scarf=W, apron=W, face=-1)     # Dona Zefa
    L['cozinha'] = {
        'zefa': (109, 119, 64, 106),
        'fogao': (sx, sx + 39, 72, 105),
        'pao': (31, 45, 80, 88),
        'fosforos': (45, 51, 46, 53),
        'sala': (4, 21, 44, 105),
        'quintal': (120, 135, 44, 105),
    }
    return g


def escritorio(v):
    g = Grid()
    FLOOR['escritorio'] = 122
    interior(g, t=0.62)
    door(g, 8, 44, 18, 62)
    window(g, 100, 26, 20, 30)
    moon(g, 112, 34, 4)
    g.rect(36, 16, 30, 90, K)               # the bookshelf
    for y in range(20, 100, 14):
        g.rect(36, y + 12, 30, 2, W)
        x = 38
        rng = random.Random(y)
        while x < 63:
            w = rng.randint(1, 3)
            g.rect(x, y + rng.randint(1, 4), w, 12 - rng.randint(1, 4), [B, G, W][rng.randint(0, 2)])
            x += w + (rng.random() < 0.2)
    g.rect(78, 82, 50, 3, W)                # the desk, the map
    g.rect(80, 85, 3, 21, W)
    g.rect(122, 85, 3, 21, W)
    g.rect(84, 86, 20, 18, B)
    if v != 'nomapa':
        g.rect(90, 78, 14, 4, W)
        dith(g, 91, 79, 102, 80, G, W, 0.5)
    g.rect(110, 74, 3, 8, B)                # an inkpot and a quill
    line(g, 111, 74, 114, 66, W)
    L['escritorio'] = {
        'mapa': (88, 105, 74, 83),
        'estante': (36, 65, 16, 105),
        'mesa': (78, 127, 82, 105),
        'janela': (100, 119, 26, 55),
        'corredor': (8, 25, 44, 105),
    }
    return g


def corredor(v):
    g = Grid()
    FLOOR['corredor'] = 122
    interior(g, t=0.74)
    g.rect(0, 0, 140, 14, K)                # the ceiling, the hatch
    dith(g, 0, 10, 139, 14, W, K, 0.3)
    hx = 76
    g.rect(hx, 8, 26, 6, B)
    frame(g, hx, 8, hx + 25, 13, W)
    line(g, hx + 13, 14, hx + 13, 24, W)    # the cord, braided
    for y in range(15, 24, 2):
        g.set(hx + 12, y, W)
    door(g, 30, 44, 18, 62)                 # the study
    door(g, 116, 44, 18, 62, col=G)         # a bedroom (locked)
    g.rect(58, 40, 12, 16, W)               # a picture of saints, a small table, a vase
    dith(g, 59, 41, 68, 54, B, W, 0.4)
    g.rect(60, 86, 14, 2, W)
    g.rect(61, 88, 2, 18, W)
    g.rect(71, 88, 2, 18, W)
    ellipse(g, 67, 81, 3, 5, G)
    if v == 'ladder':
        for y in range(14, 106):
            x = hx + 4 + (y - 14) * 10 // 92
            g.set(x, y, W)
            g.set(x + 9, y, W)
            if y % 8 == 0:
                g.rect(x, y, 10, 1, W)
    arrow_exit(g, 1, 114, left=True)
    L['corredor'] = {
        'alcapao': (hx, hx + 25, 8, 24),
        'escritorio': (30, 47, 44, 105),
        'quarto': (116, 133, 44, 105),
        'santos': (58, 69, 40, 55),
        'sala': (0, 10, 106, 127),
        'escada_posta': (hx + 2, hx + 22, 26, 105),
    }
    return g


def sotao(v):
    g = Grid()
    FLOOR['sotao'] = 122
    for y in range(0, 128):                 # the roof's beams, the dust, a round window
        for x in range(140):
            g.mix(x, y, B, K, 0.22 if y < 100 else 0.35)
    for i in range(0, 141, 20):
        line(g, i, 0, 70 + (i - 70) // 3, 40, W)
    g.rect(0, 40, 140, 3, W)
    planks_h(g, 0, 104, 139, 127, B, 0.35, 6)
    ellipse(g, 70, 20, 7, 12, K)
    ellipse(g, 70, 20, 6, 11, B)
    g.rect(64, 20, 13, 1, W)
    g.rect(70, 9, 1, 23, W)
    g.rect(14, 108, 24, 6, K)               # the hatch (down)
    frame(g, 14, 108, 37, 113, W)
    bx = 92                                 # the chest
    dith(g, bx, 80, bx + 29, 103, B, K, 0.7)
    g.rect(bx, 78, 30, 3, W)
    g.rect(bx, 90, 30, 2, W)
    g.rect(bx + 13, 86, 4, 6, W)
    if v == 'open':
        g.rect(bx, 66, 30, 12, B)
        dith(g, bx + 1, 69, bx + 28, 77, K, B, 0.7)
        g.rect(bx + 8, 79, 12, 3, W)         # (the diary was here)
    g.rect(46, 70, 16, 34, W)               # an old mirror
    g.rect(48, 72, 12, 30, K)
    dith(g, 49, 73, 58, 100, B, K, 0.3)
    for x, y in ((2, 46), (126, 46)):       # cobwebs
        for k in range(8):
            line(g, x + 6, y, x + k * 2 - 2, y + 10 - k, W)
    if v == 'dark':
        for y in range(128):
            for x in range(140):
                g.set(x, y, K)
        frame(g, 14, 108, 37, 113, B)
    L['sotao'] = {
        'bau': (bx, bx + 29, 66, 103),
        'espelho': (46, 61, 70, 103),
        'janela': (63, 77, 8, 32),
        'alcapao': (14, 37, 106, 116),
    }
    return g


def roses(g, x0, y0, w, h, seed):
    rng = random.Random(seed)
    ellipse(g, x0 + w / 2, y0 + h / 2, w / 2, h / 2, lambda x, y: G if BAYER(x, y) < 7 else K)
    for _ in range(6):
        x, y = rng.randint(x0 + 3, x0 + w - 4), rng.randint(y0 + 3, y0 + h - 5)
        ellipse(g, x, y, 1, 2, R)


def quintal(v):
    g = Grid()
    FLOOR['quintal'] = 124
    night_sky(g, 50, seed=31)
    moon(g, 120, 12, 6)
    for y in range(10, 100):                # the back of the house, its door
        for x in range(0, 34):
            g.mix(x, y, W, K, 0.76)
    poly(g, [(0, 4), (38, 12), (38, 16), (0, 10)], lambda x, y: R if y % 3 else K)
    door(g, 10, 50, 16, 50, col=G)
    hills(g, 56, 10, 7, K, x0=34)
    grass(g, 54, 127, x0=34, t0=0.25, t1=0.55, seed=8)
    grass(g, 100, 127, x0=0, x1=33, t0=0.4, t1=0.55, seed=18)
    line(g, 40, 30, 136, 34, W)             # the clothesline, white sheets
    g.rect(40, 30, 2, 70, W)
    g.rect(134, 32, 2, 68, W)
    for (x, w, h) in ((48, 16, 26), (70, 12, 20), (90, 18, 28)):
        for yy in range(31, 31 + h):
            for xx in range(x, x + w):
                g.mix(xx, yy, W, K, 0.85 - 0.25 * ((xx - x) % 6 == 0))
    roses(g, 110, 68, 24, 22, 5)            # the rosebush (red: palette 1, black around)
    if v != 'nobalde':                      # the bucket by the wall
        poly(g, [(36, 100), (44, 100), (43, 108), (37, 108)], W)
        g.rect(36, 100, 9, 1, K)
        line(g, 36, 100, 40, 96, W)
        line(g, 40, 96, 44, 100, W)
    g.rect(80, 84, 20, 18, K)               # the chicken coop
    planks_v(g, 80, 84, 99, 101, W, 0.5, 4)
    poly(g, [(78, 84), (90, 76), (102, 84)], lambda x, y: R if y % 3 else K)
    g.rect(87, 92, 6, 10, K)
    arrow_exit(g, 1, 116, left=True)
    arrow_exit(g, 134, 116, left=False)
    L['quintal'] = {
        'cozinha': (10, 25, 50, 99),
        'balde': (35, 45, 95, 109),
        'roseira': (110, 133, 66, 90),
        'varal': (44, 109, 30, 60),
        'galinheiro': (78, 101, 76, 102),
        'rio': (0, 8, 104, 127),
        'mata': (130, 139, 104, 127),
    }
    return g


def cow(g, x, y, seed):
    rng = random.Random(seed)
    g.rect(x, y, 22, 14, W)                 # the body
    for _ in range(4):
        ellipse(g, x + rng.randint(3, 18), y + rng.randint(2, 11), 2.5, 3, K)
    for lx in (x + 2, x + 6, x + 15, x + 19):
        g.rect(lx, y + 14, 2, 10, W)
    g.rect(x + 22, y - 4, 7, 9, W)          # the head
    g.set(x + 26, y - 2, K)
    g.rect(x + 22, y - 6, 1, 2, W)
    g.rect(x + 28, y - 6, 1, 2, W)
    line(g, x, y + 2, x - 3, y + 10, W)     # the tail


def curral(v):
    g = Grid()
    FLOOR['curral'] = 124
    night_sky(g, 54, seed=41)
    hills(g, 58, 12, 3, K)
    grass(g, 56, 127, t0=0.2, t1=0.5, seed=9)
    dirt(g, [(0, 100), (139, 98), (139, 127), (0, 127)], 0.25)
    poly(g, [(84, 26), (112, 12), (139, 26)], lambda x, y: R if y % 3 else K)   # the barn
    planks_v(g, 86, 26, 139, 98, W, 0.35, 5)
    g.rect(98, 50, 28, 48, K)
    dith(g, 99, 51, 124, 97, B, K, 0.15)
    frame(g, 97, 49, 126, 98, W)
    line(g, 98, 50, 125, 97, W)
    line(g, 125, 50, 98, 97, W)
    for x in range(2, 82, 10):              # the fence, the cows
        g.rect(x, 66, 2, 34, W)
    for y in (72, 86):
        g.rect(2, y, 80, 2, W)
    cow(g, 12, 76, 1)
    cow(g, 46, 80, 2)
    poly(g, [(36, 96), (42, 96), (41, 101), (37, 101)], B)      # a bucket, upside down
    g.rect(35, 101, 8, 1, W)
    if v != 'nojaqueta':                    # Tião's jacket on a post
        poly(g, [(70, 64), (78, 64), (80, 82), (68, 82)], B)
        g.rect(70, 64, 8, 2, W)
        g.set(74, 70, W)
        g.set(74, 75, W)
    arrow_exit(g, 1, 116, left=True)
    arrow_exit(g, 134, 116, left=False)
    L['curral'] = {
        'vacas': (12, 66, 70, 100),
        'jaqueta': (67, 81, 62, 83),
        'paiol': (97, 126, 49, 98),
        'terreiro': (0, 8, 104, 127),
        'pasto': (130, 139, 104, 127),
        'balde_curral': (34, 43, 95, 102),
    }
    return g


def paiol(v):
    g = Grid()
    FLOOR['paiol'] = 122
    planks_v(g, 0, 0, 139, 105, W, 0.32, 6)
    g.rect(0, 0, 140, 6, K)
    for x in range(0, 140, 30):
        g.rect(x, 0, 3, 106, K)
    for y in range(106, 128):
        for x in range(140):
            g.mix(x, y, G, K, 0.3 + 0.2 * ((x * 7 + y * 13) % 11 == 0))
    door(g, 4, 46, 20, 60, col=K, open_=True)
    ellipse(g, 92, 104, 36, 18, lambda x, y: (W if (x * 5 + y * 3) % 7 == 0 else
                                              G if BAYER(x, y) < 9 else K))
    if v != 'awake':                        # Seu Tião asleep on the hay
        g.rect(78, 92, 24, 7, B)
        ellipse(g, 104, 92, 3, 4, W)
        g.rect(104, 86, 7, 3, W)
        g.rect(106, 84, 3, 3, W)
        text(g, 108, 70, 'z', W)
        text(g, 113, 62, 'Z', W)
    else:                                   # awake, standing, the hay wet
        dith(g, 76, 86, 104, 99, B, K, 0.6)
        person(g, 112, 106, 40, B, face=-1)
        g.rect(111, 64, 11, 3, W)
    if v != 'noescada':                     # the ladder on the wall
        for y in range(30, 104):
            g.set(40, y, W)
            g.set(49, y, W)
            if y % 8 == 0:
                g.rect(40, y, 10, 1, W)
    g.rect(62, 30, 6, 2, W)                 # the hook, the lantern
    if v != 'nolamp':
        g.rect(63, 32, 4, 2, W)
        poly(g, [(61, 34), (69, 34), (68, 46), (62, 46)], W)
        dith(g, 62, 36, 67, 44, B, W, 0.6)
        g.rect(61, 46, 8, 2, K)
    L['paiol'] = {
        'tiao': (76, 112, 80, 100),
        'tiao_acordado': (110, 122, 62, 106),
        'escada': (39, 50, 30, 104),
        'lampiao': (60, 70, 30, 48),
        'feno': (56, 128, 86, 122),
        'curral': (4, 23, 46, 105),
    }
    return g


def mula(g, x, y, frame_n):
    """The headless mule: a white body, the legs galloping, fire where the head should be."""
    poly(g, [(x, y), (x + 24, y - 2), (x + 26, y + 10), (x + 2, y + 12)], W)
    lg = [(0, 3), (3, -2)][frame_n % 2]
    for i, lx in enumerate((x + 3, x + 7, x + 18, x + 22)):
        d = lg[i % 2]
        line(g, lx, y + 11, lx + d, y + 24, W, 2)
    line(g, x, y + 2, x - 6, y + 8 + 3 * frame_n, W)
    g.rect(x + 24, y - 4, 3, 8, W)          # the neck
    fire(g, x + 23, y - 16, 8, 12, 7 + frame_n)
    g.rect(x + 2, y, 22, 1, K)


def pasto(v):
    g = Grid()
    FLOOR['pasto'] = 124
    night_sky(g, 66, seed=51, glow=0.5)
    moon(g, 30, 16, 8)
    hills(g, 70, 26, 13, K)
    grass(g, 66, 127, t0=0.25, t1=0.6, seed=12)
    for x in range(0, 140, 12):             # the fence far away
        g.rect(x, 74, 1, 8, W)
    g.rect(0, 76, 140, 1, W)
    if v in (None, 'm1'):
        mula(g, 56 + (6 if v == 'm1' else 0), 84, 0 if v is None else 1)
    elif v == 'parada':
        mula(g, 62, 86, 0)
        for k in range(10):                 # dazzled: little stars around the fire
            a = k * 0.63
            g.set(int(89 + 9 * math.cos(a)), int(76 + 14 * math.sin(a)), W)
    elif v == 'rosa':
        person(g, 66, 112, 42, W, scarf=B, face=-1)
    dirt(g, [(110, 127), (139, 90), (139, 127)], 0.35)      # the road up the hill
    arrow_exit(g, 1, 116, left=True)
    arrow_exit(g, 134, 116, left=False)
    L['pasto'] = {
        'mula': (52, 94, 66, 110),
        'rosa': (64, 76, 68, 112),
        'curral': (0, 8, 104, 127),
        'morro': (124, 139, 96, 127),
    }
    return g


def chapel_front(g, x0, y_base, w, h):
    for y in range(y_base - h, y_base):
        for x in range(x0, x0 + w):
            g.mix(x, y, W, K, 0.85)
    poly(g, [(x0 - 2, y_base - h), (x0 + w // 2, y_base - h - 14), (x0 + w + 2, y_base - h)], W)
    g.rect(x0 + w // 2 - 4, y_base - h - 30, 8, 18, W)      # the bell tower
    g.rect(x0 + w // 2 - 2, y_base - h - 26, 4, 8, K)
    g.rect(x0 + w // 2 - 1, y_base - h - 40, 1, 10, W)      # the cross
    g.rect(x0 + w // 2 - 3, y_base - h - 37, 7, 1, W)


def estrada(v):
    g = Grid()
    FLOOR['estrada'] = 124
    night_sky(g, 70, seed=61)
    moon(g, 24, 20, 6)
    hills(g, 80, 30, 21, K)
    poly(g, [(0, 127), (0, 96), (60, 84), (110, 60), (139, 56), (139, 127)],
         lambda x, y: G if BAYER(x, y) < 4 + (y - 56) // 12 else K)
    dirt(g, [(0, 104), (50, 100), (96, 78), (118, 62), (126, 62), (110, 84), (64, 112),
             (64, 127), (0, 127)], 0.35)
    chapel_front(g, 100, 62, 30, 26)
    door(g, 111, 46, 8, 16, col=B, open_=(v == 'open'))
    for x in (8, 40, 80):
        tree(g, x, 86 if x < 60 else 70, 30, x)
    arrow_exit(g, 1, 116, left=True)
    L['estrada'] = {
        'capela': (100, 129, 22, 61),
        'porta_capela': (110, 119, 44, 62),
        'pasto': (0, 8, 104, 127),
    }
    return g


def capela(v):
    g = Grid()
    FLOOR['capela'] = 122
    interior(g, t=0.6)
    g.rect(48, 70, 44, 36, W)               # the altar, the cross
    dith(g, 48, 70, 91, 105, W, B, 0.8)
    g.rect(46, 66, 48, 4, W)
    g.rect(68, 22, 4, 30, W)
    g.rect(62, 30, 16, 4, W)
    for x in (54, 84):                      # the candlesticks, the candles
        g.rect(x, 54, 2, 12, W)
        g.rect(x - 1, 64, 4, 2, W)
        if v != 'novelas':
            g.rect(x, 46, 2, 8, W)
            ellipse(g, x + 0.5, 43, 1, 2, W)
    ellipse(g, 112, 36, 8, 18, K)           # a round window, cyan and red glass
    for y in range(20, 54):
        for x in range(104, 121):
            if ((x - 112) / 7.5) ** 2 + ((y - 36) / 16.5) ** 2 <= 1:
                g.set(x, y, C if (x // 3 + y // 5) % 2 else R)
    g.rect(24, 0, 1, 90, W)                 # the bell's rope
    ellipse(g, 24, 92, 2, 4, W)
    for x in (2, 96):                       # the benches
        g.rect(x, 96, 40, 3, B)
        g.rect(x + 2, 99, 2, 7, B)
        g.rect(x + 36, 99, 2, 7, B)
    g.rect(4, 44, 14, 62, K)                # the open door
    dith(g, 5, 46, 16, 105, B, K, 0.25)
    frame(g, 3, 43, 18, 105, W)
    L['capela'] = {
        'velas': (50, 90, 40, 66),
        'altar': (46, 93, 67, 105),
        'sino': (21, 27, 0, 96),
        'vitral': (104, 120, 20, 53),
        'estrada': (3, 18, 43, 105),
    }
    return g


def rio(v):
    g = Grid()
    FLOOR['rio'] = 124
    night_sky(g, 50, seed=71)
    moon(g, 70, 14, 7)
    hills(g, 54, 12, 17, K)
    for x in (10, 30, 118):
        tree(g, x, 66, 34, x + 3)
    for y in range(66, 96):                 # the river, the moon's light on it
        for x in range(140):
            r = (x * 13 + y * 7) % 17
            near = abs(x - 70) < 6 + (y - 66) // 4
            g.set(x, y, W if near and (x + y) % 3 == 0 else (B if r < 7 else K))
    grass(g, 96, 127, t0=0.3, t1=0.55, seed=14)
    for (x, y) in ((96, 92), (104, 98)):    # stones
        ellipse(g, x, y, 3, 3, W)
    arrow_exit(g, 1, 116, left=True)
    arrow_exit(g, 134, 116, left=False)
    L['rio'] = {
        'rio': (0, 139, 66, 95),
        'moinho': (0, 8, 104, 127),
        'quintal': (130, 139, 104, 127),
    }
    return g


def dog(g, x, y, asleep):
    if asleep:
        ellipse(g, x + 7, y + 6, 7, 4, W)
        ellipse(g, x + 13, y + 4, 3, 3, W)
        g.set(x + 14, y + 4, K)
        text(g, x + 14, y - 10, 'z', W)
    else:
        g.rect(x, y, 12, 6, W)
        for lx in (x, x + 3, x + 9, x + 11):
            g.rect(lx, y + 6, 1, 6, W)
        g.rect(x + 11, y - 5, 5, 6, W)
        g.set(x + 14, y - 3, K)
        g.rect(x + 16, y - 2, 1, 2, W)
        line(g, x, y, x - 3, y - 4, W)


def moinho(v):
    g = Grid()
    FLOOR['moinho'] = 124
    night_sky(g, 50, seed=81)
    hills(g, 56, 10, 23, K)
    grass(g, 54, 127, t0=0.25, t1=0.5, seed=15)
    for y in range(20, 100):                # the mill: stone walls, a lit window
        for x in range(10, 56):
            g.set(x, y, W if (x // 4 + y // 4) % 2 == 0 and y % 4 and x % 4 else K)
    poly(g, [(6, 22), (33, 6), (60, 22)], lambda x, y: R if y % 3 else K)
    g.rect(26, 40, 10, 12, W)
    g.rect(28, 42, 6, 8, K)
    dith(g, 28, 42, 33, 49, W, K, 0.3)
    g.rect(16, 66, 12, 34, B)
    ellipse(g, 64, 64, 12, 22, K)           # the wheel
    for a in range(8):
        ang = a * math.pi / 4
        line(g, 64, 64, 64 + 11 * math.cos(ang), 64 + 20 * math.sin(ang), W)
    for y in range(86, 98):                 # the stream
        for x in range(56, 80):
            g.set(x, y, B if (x + 2 * y) % 5 else K)
    jeep(g, 90, 92)                         # the jeep and the dog
    dog(g, 84, 108, asleep=(v in ('dorme', 'aberto')))
    if v == 'aberto':
        g.rect(108, 86, 8, 6, K)
    arrow_exit(g, 134, 116, left=False)
    L['moinho'] = {
        'moinho': (10, 56, 6, 99),
        'janela_moinho': (26, 35, 40, 51),
        'roda': (52, 76, 42, 86),
        'jipe': (90, 121, 82, 106),
        'cachorro': (82, 100, 98, 120),
        'rio': (130, 139, 104, 127),
    }
    return g


def forest(g, seed, clearing=False):
    for y in range(128):
        for x in range(140):
            g.mix(x, y, B, K, 0.08)
    rng = random.Random(seed)
    for i in range(14):
        tree(g, rng.randint(0, 139), rng.randint(70, 100), rng.randint(50, 90), seed * 10 + i,
             dark=0.28)
    for y in range(100, 128):
        for x in range(140):
            g.mix(x, y, G, K, 0.25)
    if clearing:
        ellipse(g, 70, 112, 50, 12, lambda x, y: G if BAYER(x, y) < 6 else K)


def trail_marks(g, left):
    for i, x in enumerate(range(30, 110, 16)):
        footprint(g, x, 112 + (i % 2) * 4, left)


def orla(v):
    g = Grid()
    FLOOR['orla'] = 124
    forest(g, 3)
    for y in range(0, 30):
        for x in range(140):
            if g.get(x, y) == K:
                g.mix(x, y, B, K, 0.15)
    trail_marks(g, left=True)
    arrow_exit(g, 1, 108, left=True)
    arrow_exit(g, 134, 108, left=False)
    g.rect(62, 96, 16, 3, W)                # the way back home: a gap in the trees
    L['orla'] = {
        'pegadas': (26, 112, 108, 120),
        'trilha_esq': (0, 8, 98, 127),
        'trilha_dir': (130, 139, 98, 127),
        'quintal': (58, 82, 86, 100),
    }
    return g


def trilha(v):
    g = Grid()
    FLOOR['trilha'] = 124
    forest(g, 5)
    trail_marks(g, left=False)
    arrow_exit(g, 1, 108, left=True)
    arrow_exit(g, 134, 108, left=False)
    L['trilha'] = {
        'pegadas': (26, 112, 108, 120),
        'trilha_esq': (0, 8, 98, 127),
        'trilha_dir': (130, 139, 98, 127),
    }
    return g


def grota(v):
    g = Grid()
    FLOOR['grota'] = 124
    forest(g, 7)
    for y in range(84, 100):                # a stream across
        for x in range(140):
            if (x * 5 + y * 11) % 9 < 4:
                g.set(x, y, B)
    trail_marks(g, left=True)
    arrow_exit(g, 1, 108, left=True)
    arrow_exit(g, 134, 108, left=False)
    L['grota'] = {
        'pegadas': (26, 112, 108, 120),
        'riacho': (10, 129, 84, 99),
        'trilha_esq': (0, 8, 98, 127),
        'trilha_dir': (130, 139, 98, 127),
    }
    return g


def curupira(g, x, y_base):
    """The Curupira: a small boy of the forest, green skin, red hair like flames, feet backwards."""
    h = 36
    ellipse(g, x + 4, y_base - h + 6, 3, 5, G)
    for i in range(7):                      # the red hair
        line(g, x + 1 + i, y_base - h + 3, x + i - 1, y_base - h - 6 + (i % 3) * 2, R)
    g.set(x + 5, y_base - h + 5, W)
    poly(g, [(x + 2, y_base - h + 12), (x + 6, y_base - h + 12), (x + 7, y_base - 12),
             (x + 1, y_base - 12)], G)
    g.rect(x + 2, y_base - 12, 1, 10, G)
    g.rect(x + 5, y_base - 12, 1, 10, G)
    g.rect(x - 1, y_base - 2, 4, 2, G)      # the feet, turned backwards (the heels ahead)
    g.rect(x + 2, y_base - 2, 4, 2, G)


def mata(v):
    g = Grid()
    FLOOR['mata'] = 124
    forest(g, 9, clearing=True)
    g.rect(84, 10, 20, 96, K)               # the great fig tree, its roots
    dith(g, 84, 10, 103, 105, W, K, 0.25)
    for k in range(6):
        line(g, 94, 96, 70 + k * 10, 110, W)
    ellipse(g, 94, 8, 40, 16, lambda x, y: G if BAYER(x, y) < 6 else K)
    if v != 'nogarrafa':                    # the bottle among the roots, the Saci inside
        poly(g, [(108, 98), (113, 98), (113, 108), (108, 108)], C)
        g.rect(109, 94, 3, 4, C)
        g.rect(109, 92, 3, 2, W)
        g.set(110, 102, R)
    curupira(g, 50, 112)
    L['mata'] = {
        'curupira': (46, 60, 66, 112),
        'garrafa': (106, 115, 90, 110),
        'figueira': (80, 105, 6, 104),
        'orla': (130, 139, 98, 127),
    }
    return g


PLACES = {
    'porteira': (porteira, ['open', 'end']),
    'terreiro': (terreiro, []),
    'varanda': (varanda, ['open']),
    'sala': (sala, ['moved', 'fixed']),
    'cozinha': (cozinha, ['nopao', 'nofosf']),
    'escritorio': (escritorio, ['nomapa']),
    'corredor': (corredor, ['ladder']),
    'sotao': (sotao, ['open', 'dark']),
    'quintal': (quintal, ['nobalde']),
    'curral': (curral, ['nojaqueta']),
    'paiol': (paiol, ['noescada', 'nolamp', 'awake']),
    'pasto': (pasto, ['m1', 'parada', 'rosa']),
    'estrada': (estrada, ['open']),
    'capela': (capela, ['novelas']),
    'rio': (rio, []),
    'moinho': (moinho, ['dorme', 'aberto']),
    'orla': (orla, []),
    'trilha': (trilha, []),
    'grota': (grota, []),
    'mata': (mata, ['nogarrafa']),
}


def draw(key):
    fn, variants = PLACES[key]
    out = {v: fn(v) for v in variants}
    base = fn(None)                         # (and L for the base version)
    return base, out


def layout():
    for key in PLACES:
        PLACES[key][0](None)
    return L


def saci(g, x, y, scale=1.0, col=K):
    """The Saci in silhouette (one leg), the red cap, the pipe and its smoke: x, y the cap's tip."""
    def P(dx, dy):
        return (x + dx * scale, y + dy * scale)
    poly(g, [P(-2, 0), P(2, 14), P(-6, 15)], R)                     # the cap, bent back
    ellipse(g, x - 1 * scale, y + 20 * scale, 3.4 * scale, 6 * scale, col)          # the head
    poly(g, [P(-4, 26), P(3, 26), P(4, 46), P(-5, 46)], col)        # the body
    poly(g, [P(-4, 28), P(-10, 40), P(-8, 41), P(-3, 32)], col)     # the arms, hands on the hip
    poly(g, [P(3, 28), P(8, 38), P(6, 40), P(2, 32)], col)
    poly(g, [P(-2, 46), P(1, 46), P(1, 66), P(-2, 66)], col)        # the one leg
    poly(g, [P(-3, 65), P(4, 65), P(4, 68), P(-3, 68)], col)
    line(g, x + 2 * scale, y + 22 * scale, x + 7 * scale, y + 23 * scale, col)      # the pipe
    g.rect(int(x + 7 * scale), int(y + 20 * scale), 2, 3, col)
    for k in range(6):                                              # the smoke
        g.set(int(x + 9 * scale + k * 1.2), int(y + 17 * scale - 3 * k), W)
    g.set(int(x + 0.5 * scale), int(y + 19 * scale), W)              # the eye


def screens():
    """The title and the ending (whole screens, 192 rows)."""
    t = Grid()
    night_sky(t, 140, seed=101, glow=0.35)
    ellipse(t, 106, 92, 24, 42, lambda x, y: W if BAYER(x, y) < 15 else B)   # a big moon
    hills(t, 146, 30, 33, K)
    house_front(t, 12, 56, 106, 146)
    t.rect(32, 128, 8, 18, B)
    for x in range(64, 139, 10):                                    # the fence
        t.rect(x, 128, 2, 22, W)
    t.rect(64, 132, 76, 2, W)
    t.rect(64, 142, 76, 2, W)
    t.rect(103, 116, 5, 34, W)                                      # the post the Saci stands on
    saci(t, 106, 42, 1.1)
    for y in range(146, 172):
        for x in range(140):
            t.mix(x, y, G, K, 0.25 * (172 - y) / 26)
    t.rect(0, 172, 140, 20, K)
    bigtext(t, 4, 4, 'A Fazenda', W, 2, 3, shadow=B)
    bigtext(t, 4, 40, 'do Saci', W, 2, 3, shadow=B)
    text(t, 20, 177, 'por Claude & Ramurti', G)
    e = Grid()
    vgrad(e, 0, 0, 139, 118, C, K, 0.85, 0.15)
    ellipse(e, 108, 112, 16, 28, lambda x, y: R if (x + y) % 2 else W)       # the sunrise
    hills(e, 124, 24, 41, K)
    house_front(e, 20, 70, 80, 124)
    for y in range(125, 172):
        for x in range(140):
            e.mix(x, y, G, K, 0.45)
    saci(e, 84, 70, 0.75)
    e.rect(0, 172, 140, 20, K)
    bigtext(e, 34, 128, 'F I M', W, 2, 3, shadow=K)
    text(e, 6, 177, 'A fazenda é sua. Obrigado!', W)
    return t, e


if __name__ == '__main__':
    from PIL import Image
    keys = list(PLACES)
    cols = 4
    sheet = Image.new('RGB', (280 * cols, 128 * ((len(keys) + cols - 1) // cols)))
    for i, k in enumerate(keys):
        g, _ = draw(k)
        im = g.page().render(1).crop((0, 0, 280, 128))
        sheet.paste(im, ((i % cols) * 280, (i // cols) * 128))
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build')
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(os.path.join(out, 'rooms.png'))
    t, e = screens()
    both = Image.new('RGB', (560, 192))
    both.paste(t.page().render(1), (0, 0))
    both.paste(e.page().render(1), (280, 0))
    both.resize((1120, 384), Image.NEAREST).save(os.path.join(out, 'screens.png'))
    print('rooms.png, screens.png')
