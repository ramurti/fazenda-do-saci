#!/usr/bin/env python3
"""The heroes (this project's own pixel art): VOCÊ (white shirt, blue jeans) and LÚCIA (green
dress, a white ribbon), 10 pairs x 44 rows, palette 0, facing right; the left frames are mirrored.
Frames: standing, two steps of the walk. Each frame twice: for an even byte column (the art from
the column's first pixel) and an odd one (the art one pixel later: the column's first pixel is the
second half of a pair). 3 bytes x 44 rows of data, then 3 x 44 of mask (1 = the picture shows).

build(base) -> (bytes, the frames' addresses in the order hero * 12 + face * 6 + anim * 2 +
parity) for src/main.s DrawHero.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gfx import Grid, Page, K, W, G, B  # noqa: E402

W_P, H = 10, 44
COLS, ROWS = 3, 44


def figure(kind, step):
    """A list of 44 strings of 10 chars ('.' nothing, K W G B), facing right."""
    g = [['.'] * W_P for _ in range(H)]

    def put(x, y, c):
        if 0 <= x < W_P and 0 <= y < H:
            g[y][x] = c

    def rect(x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                put(x, y, c)
    # the head: rows 0-10, pairs 3-7 (an oval), the eye at the right
    for y in range(0, 11):
        half = [1, 2, 2, 3, 3, 3, 3, 3, 2, 2, 1][y]
        rect(5 - half + 1, y, 4 + half, y, W)
    if kind == 'voce':
        rect(3, 0, 7, 2, K)                 # short hair
        rect(2, 1, 3, 5, K)
        put(7, 3, K)
    else:
        rect(3, 0, 7, 2, K)                 # long hair, a white ribbon
        rect(2, 1, 3, 14, K)
        rect(1, 6, 2, 16, K)
        put(4, 0, W)
        put(5, 0, W)
    put(7, 5, K)                            # the eye
    put(7, 8, K)                            # the mouth
    rect(4, 11, 5, 12, W)                   # the neck
    if kind == 'voce':
        rect(2, 13, 7, 25, W)               # the shirt
        rect(3, 26, 6, 27, K)               # the belt
        rect(3, 28, 6, 30, B)               # the jeans' top
    else:
        rect(3, 13, 6, 22, G)               # the dress
        rect(2, 23, 7, 27, G)
        rect(1, 28, 8, 31, G)
        put(4, 15, W)                       # a button
        put(4, 18, W)
    # the arms swing with the step
    swing = [0, 1, -1][step]
    arm = W if kind == 'voce' else G
    rect(2 - (swing > 0), 14, 2, 21, arm)
    rect(7, 14, 7 + (swing < 0), 21, arm)
    put(2 - (swing > 0) + (1 if swing < 0 else 0), 22, W)    # hands
    put(7 + (swing < 0), 22, W)
    # the legs: standing together, or a stride
    leg = B if kind == 'voce' else W
    top = 31 if kind == 'voce' else 32
    if step == 0:
        rect(3, top, 4, 40, leg)
        rect(5, top, 6, 40, leg)
        rect(2, 41, 4, 43, K)
        rect(5, 41, 7, 43, K)
    else:
        a, b = (1, 7) if step == 1 else (2, 6)
        for y in range(top, 41):
            t = (y - top) / (40 - top)
            put(round(3.5 - (3.5 - a) * t), y, leg)
            put(round(4.5 - (3.5 - a) * t), y, leg)
            put(round(4.5 + (b - 4.5) * t), y, leg)
            put(round(5.5 + (b - 4.5) * t), y, leg)
        rect(a - 1, 41, a + 1, 43, K)
        rect(b - 1, 41, b + 1, 43, K)
    return [''.join(r) for r in g]


def mirror(fig):
    return [r[::-1] for r in fig]


def frame_bytes(fig, parity):
    """3 x 44 bytes of data, then 3 x 44 of mask, for an even (0) or odd (1) column."""
    col = 2 + parity                        # columns 2 / 3 of a scratch page
    first_pair = (7 * col + 1) // 2         # the first whole pair in that column
    gd = Grid()
    shape = Grid()
    for y, row in enumerate(fig):
        for x, c in enumerate(row):
            if c != '.':
                gd.set(first_pair + x, y, {'K': K, 'W': W, 'G': G, 'B': B}[c])
                shape.set(first_pair + x, y, W)
    pd = gd.page()
    ps = shape.page()
    data = pd.rect_bytes(col, 0, COLS, ROWS)
    cover = ps.rect_bytes(col, 0, COLS, ROWS)
    mask = []
    for d, s in zip(data, cover):
        bits = s & 0x7F
        m = (~bits) & 0x7F
        if bits == 0:
            m |= 0x80                       # no sprite pixel: the background's palette stays
        mask.append(m)
    data = [d & 0xFF if s & 0x7F else 0 for d, s in zip(data, cover)]
    data = [d & 0x7F for d in data]         # (palette 0)
    return bytes(data) + bytes(mask)


def build(base):
    out = bytearray()
    addrs = []
    for kind in ('voce', 'lucia'):
        for facing in ('left', 'right'):
            for step in range(3):
                fig = figure(kind, step)
                if facing == 'left':
                    fig = mirror(fig)
                for parity in (0, 1):
                    addrs.append(base + len(out))
                    out += frame_bytes(fig, parity)
    return bytes(out), addrs


def preview(path):
    from gfx import Grid as Gr
    g = Gr()
    for k, kind in enumerate(('voce', 'lucia')):
        for i, (facing, step) in enumerate([(f, s) for f in ('left', 'right') for s in range(3)]):
            fig = figure(kind, step)
            if facing == 'left':
                fig = mirror(fig)
            for y, row in enumerate(fig):
                for x, c in enumerate(row):
                    if c != '.':
                        g.set(4 + 14 * i + x, 10 + 60 * k + y, {'K': K, 'W': W, 'G': G, 'B': B}[c])
    for y in range(192):
        for x in range(140):
            if g.get(x, y) == K and False:
                pass
    # a grey background so black shows
    bg = Gr()
    for y in range(192):
        for x in range(140):
            bg.set(x, y, B if (x + y) % 2 else K)
    for y in range(192):
        for x in range(140):
            pass
    g.page().render().save(path)


if __name__ == '__main__':
    data, addrs = build(0xC200)
    print(len(data), 'bytes,', len(addrs), 'frames')
    preview(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'heroes.png'))
