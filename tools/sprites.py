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
    # the head (rows 1-11), the face looking right
    for y, (a, b) in enumerate([(4, 6), (3, 7), (3, 7), (3, 7), (3, 8), (3, 8), (3, 8), (3, 7),
                                (3, 7), (4, 7), (4, 6)]):
        rect(a, y + 1, b, y + 1, W)
    if kind == 'voce':
        rect(3, 0, 7, 2, K)                 # short black hair, a fringe
        rect(2, 1, 3, 7, K)
        rect(6, 3, 7, 3, K)
        put(4, 3, K)
    else:
        rect(3, 0, 7, 2, K)                 # long black hair, a white ribbon
        rect(2, 1, 3, 16, K)
        rect(1, 5, 1, 17, K)
        put(5, 3, K)
        rect(3, 0, 4, 0, W)
        put(2, 0, W)
    put(7, 6, K)                            # the eye
    put(8, 9, K) if kind == 'voce' else put(7, 9, K)
    rect(4, 12, 5, 12, W)                   # the neck
    swing = [0, 1, -1][step]
    if kind == 'voce':                      # a striped shirt, blue jeans, white sneakers
        for y in range(13, 27):
            rect(2, y, 7, y, B if y % 3 == 1 else W)
        rect(3, 13, 6, 13, B)
        rect(2, 27, 7, 27, K)               # the belt
        put(5, 27, W)
        legc, top, shoe = B, 28, W
        arm = W
    else:                                   # a green dress with a white collar, white legs
        rect(3, 13, 6, 22, G)
        rect(3, 13, 6, 13, W)
        rect(2, 23, 7, 27, G)
        rect(1, 28, 8, 31, G)
        put(4, 17, W)
        put(4, 20, W)
        legc, top, shoe = W, 32, B
        arm = W
    # the arms swing with the step (the far one behind, the near one in front)
    rect(1, 14 + max(0, swing), 1, 22 + max(0, swing), arm)
    rect(8, 14 - min(0, swing), 8, 22 - min(0, swing), arm)
    if kind == 'voce':
        rect(1, 14, 1, 15, B)
        rect(8, 14, 8, 15, B)
    # the legs: together, or a stride
    if step == 0:
        rect(3, top, 4, 40, legc)
        rect(5, top, 6, 40, legc)
        rect(2, 41, 4, 42, shoe)
        rect(5, 41, 7, 42, shoe)
        rect(2, 43, 4, 43, K)
        rect(5, 43, 7, 43, K)
    else:
        a, b = (1, 7) if step == 1 else (2, 6)
        for y in range(top, 41):
            t = (y - top) / (40 - top)
            put(round(3.5 - (3.5 - a) * t), y, legc)
            put(round(4.5 - (3.5 - a) * t), y, legc)
            put(round(4.5 + (b - 4.5) * t), y, legc)
            put(round(5.5 + (b - 4.5) * t), y, legc)
        rect(a - 1, 41, a + 1, 42, shoe)
        rect(b - 1, 41, b + 1, 42, shoe)
        rect(a - 1, 43, a + 1, 43, K)
        rect(b - 1, 43, b + 1, 43, K)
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
    for y in range(192):
        for x in range(140):
            g.mix(x, y, B, K, 0.5)
    for k, kind in enumerate(('voce', 'lucia')):
        for i, (facing, step) in enumerate([(f, s) for f in ('left', 'right') for s in range(3)]):
            fig = figure(kind, step)
            if facing == 'left':
                fig = mirror(fig)
            for y, row in enumerate(fig):
                for x, c in enumerate(row):
                    if c != '.':
                        g.set(4 + 14 * i + x, 10 + 60 * k + y, {'K': K, 'W': W, 'G': G, 'B': B}[c])
    g.page().render().save(path)


if __name__ == '__main__':
    data, addrs = build(0xC200)
    print(len(data), 'bytes,', len(addrs), 'frames')
    preview(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'build', 'heroes.png'))
