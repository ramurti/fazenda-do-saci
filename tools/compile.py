#!/usr/bin/env python3
"""A Fazenda do Saci: compiles the game (tools/game.py: the rooms, objects, scripts and texts;
tools/art.py: the pictures; tools/sprites.py: the heroes) to what the 6502 engine (src/main.s)
reads:

  build/resident.bin  at $0900: the global handlers and scripts, the names, the verbs, the font,
                      the rooms' directory
  build/sprites.bin   at $C200: the heroes' frames
  build/room_NN.bin   at $E000: each room's pack (header, objects, handlers, scripts, texts,
                      picture patches, the picture)
  build/gen.inc       the equates for the engine (addresses in the resident data, constants)
  build/tables.inc    the engine's tables (screen rows, text columns, the title and the ending)

The scripts are lists of ops (the helpers in tools/script.py), compiled to the bytecode run by
RunScript in src/main.s (the op numbers there).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
B = os.path.join(ROOT, 'build')
sys.path.insert(0, HERE)
import font  # noqa: E402
import lz  # noqa: E402
from gfx import row_addr  # noqa: E402
import script as S  # noqa: E402

RESIDENT = 0x0900
RESIDENT_END = 0x2000
ROOM_BASE = 0xE000
ROOM_MAX = 0x2000
SPRITES = 0xC200
SPRITES_END = 0xE000
# the disk: page indexes (tools/mkdisk.py)
DISK_RESIDENT, DISK_ENGINE, DISK_SPRITES, DISK_ROOMS = 0, 24, 120, 160
LINE_W = 28
MAX_LINES = 6

OPS = {name: i for i, name in enumerate(
    ['END', 'SAY', 'SAYC', 'JMP', 'JS', 'JNS', 'SET', 'CLR', 'JHAS', 'JNHAS', 'GIVE', 'TAKE',
     'GOTO', 'PATCH', 'JHERO', 'JOTHER', 'SOUND', 'WALK', 'FACE', 'HOLD', 'XFER', 'WAIT',
     'MOVEOTHER', 'ENDGAME', 'CALL', 'REDRAW', 'JRND', 'PATCH2', 'JHOLDO', 'TUNE'])}
VERBS = ['', 'OLHAR', 'PEGAR', 'USAR', 'ABRIR', 'FALAR', 'DAR', 'IR', 'TROCAR']
VERB = {v: i for i, v in enumerate(VERBS) if v}
SOUNDS = {'blip': 0, 'step': 1, 'door': 2, 'pick': 3, 'splash': 4, 'fire': 5, 'bell': 6,
          'neigh': 7}
TUNES = {'whistle': 1, 'solved': 2}
# colors: (dot mask, palette bit)
COLORS = {'W': (0xFF, 0), 'G': (0x55, 0), 'B': (0xAA, 0), 'C': (0x55, 0x80), 'R': (0xAA, 0x80)}


def wrap(text):
    """Word wrap to LINE_W columns; returns a list of lines."""
    out = []
    for para in text.split('\n'):
        line = ''
        for word in para.split(' '):
            if not line:
                line = word
            elif len(line) + 1 + len(word) <= LINE_W:
                line += ' ' + word
            else:
                out.append(line)
                line = word
        out.append(line)
    for ln in out:
        assert len(ln) <= LINE_W, ln
    return out


def encode_text(text):
    """A speech: its lines joined by code 1, ended by 0 (at most MAX_LINES lines)."""
    lines = wrap(text)
    assert len(lines) <= MAX_LINES, 'too long: %r' % text
    return b'\x01'.join(font.encode(ln) for ln in lines) + b'\x00'


def encode_name(text):
    return font.encode(text) + b'\x00'


class Blob:
    """Bytes at a base address with labels and fixups (2-byte addresses)."""
    def __init__(self, base):
        self.base = base
        self.b = bytearray()
        self.labels = {}
        self.fix = []           # (offset, label)
        self.n = 0

    def here(self):
        return self.base + len(self.b)

    def label(self, name=None):
        if name is None:
            self.n += 1
            name = '_L%d' % self.n
        return name

    def put_label(self, name):
        assert name not in self.labels, name
        self.labels[name] = self.here()

    def byte(self, *vs):
        for v in vs:
            assert 0 <= v < 256, v
            self.b.append(v)

    def word_label(self, name):
        self.fix.append((len(self.b), name))
        self.b += b'\0\0'

    def word(self, v):
        self.b += bytes([v & 0xFF, v >> 8])

    def resolve(self):
        for off, name in self.fix:
            a = self.labels[name]
            self.b[off] = a & 0xFF
            self.b[off + 1] = a >> 8
        return bytes(self.b)


class Compiler:
    def __init__(self, game, blob, ctx):
        self.g = game
        self.o = blob
        self.ctx = ctx              # obj(key) -> code, flag(name) -> number, ...
        self.texts = []             # (label, bytes)
        self.text_cache = {}
        self.patch_refs = set()

    def text(self, s, name=False):
        key = (s, name)
        if key not in self.text_cache:
            lab = self.o.label()
            self.text_cache[key] = lab
            self.texts.append((lab, encode_name(s) if name else encode_text(s)))
        return self.text_cache[key]

    def emit_texts(self):
        for lab, data in self.texts:
            self.o.put_label(lab)
            self.o.b += data

    def script(self, ops):
        lab = self.o.label()
        self.o.put_label(lab)
        self.block(ops)
        self.o.byte(OPS['END'])
        return lab

    def block(self, ops):
        for op in ops:
            self.op(op)

    def says(self, who, text):
        """Long texts become several speeches."""
        lines = wrap(text)
        chunks = [' '.join(lines[i:i + MAX_LINES]) for i in range(0, len(lines), MAX_LINES)]
        for ch in chunks:
            if who is None:
                self.o.byte(OPS['SAY'])
            else:
                self.o.byte(OPS['SAYC'], self.ctx.who(who))
            self.o.word_label(self.text(ch))

    def op(self, op):
        k = op[0]
        o = self.o
        c = self.ctx
        if k == 'say':
            self.says(None, op[1])
        elif k == 'sayc':
            self.says(op[1], op[2])
        elif k in ('set', 'clr'):
            o.byte(OPS[k.upper()], c.flag(op[1]))
        elif k == 'hold':
            o.byte(OPS['HOLD'], c.flag(op[1]))
        elif k in ('give', 'take'):
            o.byte(OPS[k.upper()], c.item(op[1]))
        elif k == 'goto':
            o.byte(OPS['GOTO'], c.room(op[1]), op[2])
        elif k == 'moveother':
            o.byte(OPS['MOVEOTHER'], c.room(op[1]), op[2])
        elif k in ('patch', 'patch2'):
            o.byte(OPS[k.upper()])
            o.word_label(c.patch(op[1]))
        elif k == 'walk':
            o.byte(OPS['WALK'], op[1])
        elif k == 'face':
            o.byte(OPS['FACE'], {'left': 0, 'right': 1}[op[1]])
        elif k == 'xfer':
            o.byte(OPS['XFER'])
        elif k == 'wait':
            o.byte(OPS['WAIT'], op[1])
        elif k == 'endgame':
            o.byte(OPS['ENDGAME'])
        elif k == 'redraw':
            o.byte(OPS['REDRAW'])
        elif k == 'sound':
            o.byte(OPS['SOUND'], SOUNDS[op[1]])
        elif k == 'tune':
            o.byte(OPS['TUNE'], TUNES[op[1]])
        elif k == 'stop':
            o.byte(OPS['END'])
        elif k == 'if':
            _, cond, then, els = op
            l_else, l_end = o.label(), o.label()
            self.jump_false(cond, l_else)
            self.block(then)
            if els:
                o.byte(OPS['JMP'])
                o.word_label(l_end)
            o.put_label(l_else)
            if els:
                self.block(els)
                o.put_label(l_end)
        else:
            raise ValueError(op)

    def jump_false(self, cond, lab):
        o = self.o
        c = self.ctx
        k = cond[0]
        if k == 'flag':
            o.byte(OPS['JNS'], c.flag(cond[1]))
            o.word_label(lab)
        elif k == 'has':
            o.byte(OPS['JNHAS'], c.item(cond[1]))
            o.word_label(lab)
        elif k == 'hero':
            o.byte(OPS['JHERO'], 1 - c.hero(cond[1]))
            o.word_label(lab)
        elif k == 'and':
            for sub in cond[1:]:
                self.jump_false(sub, lab)
        elif k == 'not':
            self.jump_true(cond[1], lab)
        else:
            l_ok = o.label()
            self.jump_true(cond, l_ok)
            o.byte(OPS['JMP'])
            o.word_label(lab)
            o.put_label(l_ok)

    def jump_true(self, cond, lab):
        o = self.o
        c = self.ctx
        k = cond[0]
        if k == 'flag':
            o.byte(OPS['JS'], c.flag(cond[1]))
            o.word_label(lab)
        elif k == 'has':
            o.byte(OPS['JHAS'], c.item(cond[1]))
            o.word_label(lab)
        elif k == 'hero':
            o.byte(OPS['JHERO'], c.hero(cond[1]))
            o.word_label(lab)
        elif k == 'other_here':
            o.byte(OPS['JOTHER'])
            o.word_label(lab)
        elif k == 'holds_other':
            o.byte(OPS['JHOLDO'], c.flag(cond[1]))
            o.word_label(lab)
        elif k == 'rnd':
            o.byte(OPS['JRND'], cond[1])
            o.word_label(lab)
        elif k == 'not':
            self.jump_false(cond[1], lab)
        elif k == 'or':
            for sub in cond[1:]:
                self.jump_true(sub, lab)
        else:
            l_no = o.label()
            self.jump_false(cond, l_no)
            o.byte(OPS['JMP'])
            o.word_label(lab)
            o.put_label(l_no)


class Ctx:
    """Names to numbers: objects (items, heroes, the room's objects), flags, rooms, speakers."""
    def __init__(self, game, room=None, patches=None):
        self.g = game
        self.r = room
        self.patches = patches if patches is not None else {}
        self.used = set()

    def flag(self, name):
        return self.g.flag_num(name)

    def item(self, key):
        return self.g.item_num[key]

    def hero(self, key):
        return {'voce': 0, 'lucia': 1}[key]

    def room(self, key):
        return self.g.room_num[key]

    def who(self, key):
        return self.g.who_num[key]

    def patch(self, name):
        self.used.add(name)
        return 'patch_' + name

    def obj(self, key):
        if key == S.ANY:
            return 0xFF
        if key == S.ANYITEM:
            return 0xFE
        if key in ('voce', 'lucia'):
            return 0x40 + self.hero(key)
        if self.r is not None and key in self.r.obj_index:     # (the room's own first)
            return 0x80 + self.r.obj_index[key]
        if key in self.g.item_num:
            return self.g.item_num[key]
        raise KeyError('object %r (room %s)' % (key, self.r and self.r.key))


def patch_bytes(base_page, variant_page, rows=128):
    """The rectangle of bytes where variant differs from base: (col, row, w, h, bytes)."""
    cols, ys = [], []
    for y in range(rows):
        a = row_addr(y)
        for c in range(40):
            if base_page.b[a + c] != variant_page.b[a + c]:
                cols.append(c)
                ys.append(y)
    assert cols, 'a patch with no change'
    c0, c1, y0, y1 = min(cols), max(cols), min(ys), max(ys)
    data = bytearray()
    for y in range(y0, y1 + 1):
        a = row_addr(y)
        data += variant_page.b[a + c0:a + c1 + 1]
    return c0, y0, c1 - c0 + 1, y1 - y0 + 1, bytes(data)


def build_room(game, room, art_module):
    base_grid, variants = art_module.draw(room.key)
    base = base_grid.page()
    o = Blob(ROOM_BASE)
    patches = {}
    ctx = Ctx(game, room, patches)
    comp = Compiler(game, o, ctx)
    # header
    o.word_label('pic')
    o.word_label('enter') if room.enter_ops else o.word(0)
    o.byte(len(room.objs))
    o.word_label('objs')
    o.word_label('hand')
    o.byte(room.floor, room.minx, room.maxx)
    o.word_label('tick') if room.tick_ops else o.word(0)
    # objects
    o.put_label('objs')
    for ob in room.objs:
        x0, x1, y0, y1 = ob.box
        assert 0 <= x0 <= x1 < 140 and 0 <= y0 <= y1 < 128, (room.key, ob.key, ob.box)
        o.byte(x0, x1, y0, y1, 0xFF if ob.walk is None else ob.walk)
        o.word_label(comp.text(ob.name, name=True))
        if ob.flag is None:
            o.byte(0, 0)
        else:
            f, pol = ob.flag
            o.byte(game.flag_num(f), pol)
        o.byte({'left': 0, 'right': 1, 'auto': 0xFF}[ob.face])
    # handlers
    o.put_label('hand')
    scripts = []
    for (verb, a, b, ops) in room.handlers:
        o.byte(VERB[verb], ctx.obj(a), ctx.obj(b) if b is not None else 0)
        lab = o.label()
        o.word_label(lab)
        scripts.append((lab, ops))
    o.byte(0xFF)
    for lab, ops in scripts:
        o.put_label(lab)
        comp.block(ops)
        o.byte(OPS['END'])
    if room.enter_ops:
        o.put_label('enter')
        comp.block(room.enter_ops)
        o.byte(OPS['END'])
    if room.tick_ops:
        o.put_label('tick')
        comp.block(room.tick_ops)
        o.byte(OPS['END'])
    comp.emit_texts()
    for name in sorted(ctx.used):
        o.put_label('patch_' + name)
        if name.startswith('un_'):      # the base picture over a variant's place
            c, y, w, h, _ = patch_bytes(base, variants[name[3:]].page())
            data = bytearray()
            for yy in range(y, y + h):
                a = row_addr(yy)
                data += base.b[a + c:a + c + w]
        else:
            c, y, w, h, data = patch_bytes(base, variants[name].page())
        o.byte(c, y, w, h)
        o.b += data
    o.put_label('pic')
    o.b += lz.compress(bytes(base.b))
    data = o.resolve()
    assert len(data) <= ROOM_MAX, '%s: %d bytes' % (room.key, len(data))
    return data


def build_resident(game):
    o = Blob(RESIDENT)
    ctx = Ctx(game)
    comp = Compiler(game, o, ctx)
    eq = {}

    def mark(name):
        eq[name] = o.here()
    # the font: glyphs for codes 32..32+N-1
    chars = {c: ch for ch, c in font.CODES.items()}
    ncodes = max(chars) - 31
    mark('Glyphs')
    for code in range(32, 32 + ncodes):
        rows = font.glyph_rows(chars[code]) if code in chars else [0] * font.GLYPH_H
        o.byte(*rows)
    glyphs = eq['Glyphs']
    mark('GlyLo')
    o.byte(*[(glyphs + 11 * i) & 0xFF for i in range(ncodes)])
    mark('GlyHi')
    o.byte(*[(glyphs + 11 * i) >> 8 for i in range(ncodes)])
    # names
    mark('ItemLo')
    item_labels = ['_none'] + [comp.text(name, name=True) for key, name in game.items]
    item_labels += ['_none'] * (64 - len(item_labels))
    lo_off = len(o.b)
    for lab in item_labels:
        o.byte(0)
    mark('ItemHi')
    hi_off = len(o.b)
    for lab in item_labels:
        o.byte(0)
    mark('VerbLo')
    verb_labels = ['_none'] + [comp.text(v, name=True) for v in VERBS[1:]]
    vlo = len(o.b)
    o.b += bytes(len(verb_labels))
    mark('VerbHi')
    vhi = len(o.b)
    o.b += bytes(len(verb_labels))
    mark('HeroNameLo')
    hn = [comp.text(n, name=True) for n in ('VOCÊ', 'LÚCIA')]
    hlo = len(o.b)
    o.b += bytes(2)
    mark('HeroNameHi')
    hhi = len(o.b)
    o.b += bytes(2)
    mark('HeroColor')
    o.byte(*[COLORS[c][0] for c in game.hero_colors])
    mark('WhoColor')
    o.byte(*[COLORS[col][0] for key, col in game.speakers])
    mark('WhoPal')
    o.byte(*[COLORS[col][1] for key, col in game.speakers])
    mark('StartX')
    o.byte(*game.start_x)
    # the rooms' directory (filled in by the caller)
    mark('RoomFirstLo')
    dir_off = len(o.b)
    o.b += bytes(3 * len(game.rooms))
    eq['RoomFirstHi'] = eq['RoomFirstLo'] + len(game.rooms)
    eq['RoomPages'] = eq['RoomFirstLo'] + 2 * len(game.rooms)
    # the global handlers and the opening script
    mark('GlobalHandlers')
    scripts = []
    for (verb, a, b, ops) in game.global_handlers:
        o.byte(VERB[verb], ctx.obj(a), ctx.obj(b) if b is not None else 0)
        lab = o.label()
        o.word_label(lab)
        scripts.append((lab, ops))
    o.byte(0xFF)
    for lab, ops in scripts:
        o.put_label(lab)
        comp.block(ops)
        o.byte(OPS['END'])
    start = comp.script(game.start_ops)
    comp.emit_texts()
    o.put_label('_none')
    o.byte(0)
    data = bytearray(o.resolve())

    def addr(lab):
        return o.labels[lab]
    for i, lab in enumerate(item_labels):
        data[lo_off + i] = addr(lab) & 0xFF
        data[hi_off + i] = addr(lab) >> 8
    for i, lab in enumerate(verb_labels):
        data[vlo + i] = addr(lab) & 0xFF
        data[vhi + i] = addr(lab) >> 8
    for i, lab in enumerate(hn):
        data[hlo + i] = addr(lab) & 0xFF
        data[hhi + i] = addr(lab) >> 8
    eq['START_SCRIPT'] = addr(start)
    assert RESIDENT + len(data) <= RESIDENT_END, 'resident: %d bytes' % len(data)
    return data, eq, dir_off


def main():
    import game as G
    import art
    import sprites
    os.makedirs(B, exist_ok=True)
    game = G.build()
    res, eq, dir_off = build_resident(game)
    # the rooms
    first = DISK_ROOMS
    sizes = []
    for i, room in enumerate(game.rooms):
        data = build_room(game, room, art)
        open(os.path.join(B, 'room_%02d.bin' % i), 'wb').write(data)
        pages = (len(data) + 255) // 256
        res[dir_off + i] = first & 0xFF
        res[dir_off + len(game.rooms) + i] = first >> 8
        res[dir_off + 2 * len(game.rooms) + i] = pages
        sizes.append((room.key, len(data), first, pages))
        first += pages
    assert first <= 34 * 16, 'the disk is full: %d pages' % first
    open(os.path.join(B, 'resident.bin'), 'wb').write(res)
    spr, spr_addrs = sprites.build(SPRITES)
    assert SPRITES + len(spr) <= SPRITES_END, len(spr)
    open(os.path.join(B, 'sprites.bin'), 'wb').write(spr)
    # the equates
    L = ['; generated by tools/compile.py']
    for k, v in eq.items():
        if k == 'START_SCRIPT':
            L.append('START_SCRIPT_LO = $%02X' % (v & 0xFF))
            L.append('START_SCRIPT_HI = $%02X' % (v >> 8))
        else:
            L.append('%s = $%04X' % (k, v))
    L.append('START_ROOM = %d' % game.room_num[game.start_room])
    for v, i in VERB.items():
        L.append('V_%s = %d' % (v, i))
    open(os.path.join(B, 'gen.inc'), 'w').write('\n'.join(L) + '\n')
    # the engine's tables
    T = ['; generated by tools/compile.py', '        .include "gen.inc"']

    def table(name, vals):
        T.append('%s:' % name)
        for i in range(0, len(vals), 16):
            T.append('        .byte   ' + ', '.join('$%02X' % (v & 0xFF) for v in vals[i:i + 16]))
    table('LineLo', [(0x2000 + row_addr(y)) & 0xFF for y in range(192)])
    table('LineHi', [(0x2000 + row_addr(y)) >> 8 for y in range(192)])
    table('PairByte', [(2 * p) // 7 for p in range(140)])
    table('PairShift', [(2 * p) % 7 for p in range(140)])
    table('ColByte', [(10 * c) // 7 for c in range(LINE_W)])
    table('ColShift', [(10 * c) % 7 for c in range(LINE_W)])
    table('SprLo', [a & 0xFF for a in spr_addrs])
    table('SprHi', [a >> 8 for a in spr_addrs])
    title, ending = art.screens()
    open(os.path.join(B, 'title.lz'), 'wb').write(lz.compress(bytes(title.page().b)))
    open(os.path.join(B, 'end.lz'), 'wb').write(lz.compress(bytes(ending.page().b)))
    T.append('TitleLz:    .incbin "title.lz"')
    T.append('EndLz:      .incbin "end.lz"')
    open(os.path.join(B, 'tables.inc'), 'w').write('\n'.join(T) + '\n')
    print('resident %d bytes ($%04X-$%04X), sprites %d bytes' % (len(res), RESIDENT,
          RESIDENT + len(res) - 1, len(spr)))
    for key, n, first, pages in sizes:
        print('  room %-12s %5d bytes, pages %d-%d' % (key, n, first, first + pages - 1))
    print('disk: %d of %d pages' % (first + pages, 34 * 16))


if __name__ == '__main__':
    main()
