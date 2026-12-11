#!/usr/bin/env python3
"""The TK2000 hi-res screen for the tools: a Page (8K, as in memory) and a Grid (a picture in pair
colors, encoded with one palette per byte: the majority). From Quatro em Linha (tools/mkgfx.py).

The screen: 280 x 192 pixels, 7 per byte (bit 0 leftmost), bit 7 the byte's palette. Colors come
from pixel pairs at even x: left pixel only = green (palette 0) or cyan (1), right only = blue (0)
or red (1), both = white, none = black. Pictures are drawn in pairs ("pair x" 0-139).
"""
from PIL import Image

K, W, G, B, C, R = 'K', 'W', 'G', 'B', 'C', 'R'
GROUP = {G: 0, B: 0, C: 1, R: 1, W: None, K: None}
RGB = {K: (0, 0, 0), W: (255, 255, 255), G: (32, 192, 0), B: (0, 128, 255), C: (32, 176, 176),
       R: (250, 16, 0)}

def row_addr(y):
    return (y & 7) << 10 | (y >> 3 & 7) << 7 | (y >> 6) * 40


class Page:
    def __init__(self):
        self.b = bytearray(0x2000)

    def pix(self, x, y, on):
        a = row_addr(y) + x // 7
        if on:
            self.b[a] |= 1 << (x % 7)
        else:
            self.b[a] &= ~(1 << (x % 7)) & 0xFF

    def pal(self, x, y, g):
        a = row_addr(y) + x // 7
        if g:
            self.b[a] |= 0x80
        else:
            self.b[a] &= 0x7F

    def rect_bytes(self, col, y, w, h):
        return [self.b[row_addr(yy) + col + k] for yy in range(y, y + h) for k in range(w)]

    def render(self, scale=3):
        img = Image.new('RGB', (280, 192))
        px = img.load()
        for y in range(192):
            row = self.b[row_addr(y):row_addr(y) + 40]
            for x in range(0, 280, 2):
                left = row[x // 7] >> (x % 7) & 1
                right = row[(x + 1) // 7] >> ((x + 1) % 7) & 1
                hb = row[x // 7] >> 7
                c = [[K, R if hb else B], [C if hb else G, W]][left][right]
                px[x, y] = px[x + 1, y] = RGB[c]
        return img.resize((280 * scale, 192 * scale), Image.NEAREST)


BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


class Grid:
    """A picture in pair colors, encoded at the end with one palette per byte (the majority)."""
    def __init__(self):
        self.c = [[K] * 140 for _ in range(192)]

    def set(self, xp, y, col):
        if 0 <= xp < 140 and 0 <= y < 192:
            self.c[y][xp] = col

    def get(self, xp, y):
        return self.c[y][xp]

    def mix(self, xp, y, a, b, t):
        self.set(xp, y, a if BAYER[y % 4][xp % 4] < t * 16 else b)

    def rect(self, x, y, w, h, col):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, col)

    def blit(self, xp, y, art):
        for r, row in enumerate(art):
            for k, c in enumerate(row):
                if c is not None:
                    self.set(xp + k, y + r, c)

    def page(self):
        p = Page()
        for y in range(192):
            for col in range(40):
                g = [0, 0]
                for xp in range(140):
                    if (2 * xp) // 7 == col and GROUP[self.c[y][xp]] is not None:
                        g[GROUP[self.c[y][xp]]] += 1
                p.pal(col * 7, y, 1 if g[1] > g[0] else 0)
            for xp in range(140):
                c = self.c[y][xp]
                x = 2 * xp
                p.pix(x, y, c in (W, G, C))
                p.pix(x + 1, y, c in (W, B, R))
        return p


