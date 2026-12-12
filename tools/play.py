#!/usr/bin/env python3
"""A Fazenda do Saci played by a bot in the headless emulator (build/run -C): boots the disk,
passes the title, then clicks its way through a list of actions (the walkthrough by default),
the way a player would (the cursor is placed with the engine's warp hook, then the button).
Checks that the game reaches its end (the flag 'fim'), logs each action and what the game did.

Actions: "VERB thing [thing]" (a room object, an item in the active hero's inventory, or the
other hero: voce / lucia), "TROCAR".

Usage: .venv/bin/python3 tools/play.py [--video] [-- emulator options]
--video: paced for watching (tools/longplay.sh): the speeches stay up long enough to be read, the
cursor glides to each target and rests there a moment, the title and the ending play out.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE)
import game as GM  # noqa: E402

Z = dict(curX=0x05, curY=0x06, hero=0x09, verb=0x0A, obj1=0x0B, needTwo=0x0D, hover=0x0E,
         loaded=0x12, lines=0x1A, idle=0x66, talking=0x67, warpX=0x68, warpY=0x69, clickN=0x6A)
V = dict(gflags=0x00, heroRoom=0x20, heroX=0x22, heroHold=0x26, invN=0x28, invTop=0x2A,
         inv=0x30)
FIRE = 16
UI_ROW, INV_COL = 142, 14
VERBS = ['', 'OLHAR', 'PEGAR', 'USAR', 'ABRIR', 'FALAR', 'DAR', 'IR', 'TROCAR']

WALKTHROUGH = """
ABRIR porteira
IR terreiro
IR casa
IR porta
IR cozinha
FALAR zefa
PEGAR pao
PEGAR fosforos
IR quintal
PEGAR balde
PEGAR roseira
IR cozinha
IR sala
PEGAR retrato
IR varanda
IR terreiro
USAR balde poco
IR curral
PEGAR jaqueta
IR paiol
PEGAR lampiao
PEGAR escada
USAR fosforos lampiao
USAR balde_agua tiao
IR curral
IR terreiro
IR casa
IR porta
IR corredor
DAR lampiao_aceso lucia
DAR chave lucia
USAR escada alcapao
TROCAR
IR alcapao
ABRIR bau
OLHAR diario
IR alcapao
TROCAR
IR escritorio
PEGAR mapa
IR corredor
IR sala
IR cozinha
IR quintal
IR mata
IR trilha_dir
IR trilha_esq
IR trilha_dir
FALAR curupira
DAR fumo curupira
IR orla
IR quintal
IR cozinha
IR sala
IR varanda
IR terreiro
IR curral
IR pasto
TROCAR
USAR lampiao_aceso mula
TROCAR
USAR espinho mula
IR morro
ABRIR porta_capela
IR porta_capela
PEGAR velas
USAR fosforos vela
IR estrada
IR pasto
IR curral
IR terreiro
IR casa
IR porta
IR cozinha
IR quintal
IR rio
IR moinho
DAR pao cachorro
ABRIR jipe
USAR vela_acesa garrafa
IR rio
IR quintal
IR cozinha
IR sala
IR varanda
IR terreiro
IR porteira
"""


class Bot:
    def __init__(self, game, actions):
        self.g = game
        self.actions = actions
        self.ai = 0
        self.clicks = []            # the clicks of the current action: (x, y)
        self.stage = 'boot'
        self.n = 0
        self.wait = 0
        self.last_click = None
        self.stable = 0
        self.log = []
        self.done = False
        self.video = False
        self.talk_n = None
        self.glide = []

    def room(self, zp):
        return self.g.rooms[zp[Z['loaded']]] if zp[Z['loaded']] < len(self.g.rooms) else None

    def target(self, key, zp, vs):
        """(x, y) to click for a thing."""
        hero = zp[Z['hero']]
        room = self.room(zp)
        other = 1 - hero
        orect = None
        if vs[V['heroRoom'] + other] == vs[V['heroRoom'] + hero]:
            ox = vs[V['heroX'] + other] * 7 // 2
            orect = (ox, ox + 11, room.floor - 44, room.floor)
        if key in ('voce', 'lucia'):
            h = 0 if key == 'voce' else 1
            assert h == other and orect, 'the other hero is not here'
            return (orect[0] + 5, orect[2] + 20)
        def visible(ob):
            if ob.flag is None:
                return True
            f, pol = ob.flag
            return flag_set(vs, self.g, f) != bool(pol)
        if room is not None and key in room.obj_index and visible(room.objs[room.obj_index[key]]):
            ob = room.objs[room.obj_index[key]]
            x0, x1, y0, y1 = ob.box
            mine = vs[V['heroX'] + hero] * 7 // 2
            best = None
            for yy in range(y0, y1 + 1, 2):
                for xx in range(x0, x1 + 1, 2):
                    if orect and orect[0] - 1 <= xx <= orect[1] + 1 and orect[2] <= yy <= orect[3]:
                        continue
                    # (no other room object listed later covering it)
                    cover = False
                    for later in room.objs[room.obj_index[key] + 1:]:
                        if not visible(later):
                            continue
                        a0, a1, b0, b1 = later.box
                        if a0 <= xx <= a1 and b0 <= yy <= b1:
                            cover = True
                    if cover:
                        continue
                    d = abs(xx - (x0 + x1) / 2) + abs(yy - (y0 + y1) / 2) / 2
                    if best is None or d < best[0]:
                        best = (d, xx, yy)
            assert best, 'no place to click on %s' % key
            return (best[1], best[2])
        item = self.g.item_num[key]
        n = vs[V['invN'] + hero]
        inv = [vs[V['inv'] + 16 * hero + i] for i in range(n)]
        assert item in inv, '%s is not with the active hero (%s)' % (key, inv)
        i = inv.index(item)
        top = vs[V['invTop'] + hero]
        if i < top:
            return ('scroll', 136, UI_ROW + 12 + 4)
        if i >= top + 3:
            return ('scroll', 136, UI_ROW + 36 + 4)
        return (INV_COL * 5 + 8, UI_ROW + 12 * (i - top + 1) + 5)

    def plan(self, action, zp, vs):
        words = action.split()
        verb = words[0]
        v = VERBS.index(verb)
        col = 0 if v <= 4 else 7
        line = (v - 1) % 4
        clicks = [(col * 5 + 10, UI_ROW + 12 * line + 5)]
        return clicks, words[1:]

    def step(self, zp, vs):
        """-> (keys, poke)"""
        self.n += 1
        if self.stage == 'boot':                    # the title: hold the button now and then
            if zp[Z['loaded']] in (0, 0xFF) and not zp[Z['talking']] \
                    and self.n >= (330 if self.video else 150) and self.n % 60 < 15 and not zp[Z['idle']]:
                return FIRE, None
            if self.n > 200 and zp[Z['idle']] and zp[Z['loaded']] != 0xFF:
                self.stage = 'ready'
            if zp[Z['talking']]:
                return self.talk(zp), None
            self.talk_n = None
            return 0, None
        if zp[Z['talking']]:
            return self.talk(zp), None
        self.talk_n = None
        if self.wait:
            self.wait -= 1
            return 0, None
        if self.stage == 'ready':
            if not (zp[Z['idle']] and zp[Z['clickN']] == self.last_click):
                if self.last_click is None:
                    pass
                else:
                    self.stable = 0
                    return 0, None
            self.stable += 1
            if self.stable < (14 if self.video else 4):
                return 0, None
            if self.clicks:
                return self.do_click(zp, vs)
            if self.pending:
                key = self.pending.pop(0)
                t = self.target(key, zp, vs)
                if t[0] == 'scroll':
                    self.pending.insert(0, key)
                    self.clicks = [t[1:]]
                else:
                    self.clicks = [t]
                return self.do_click(zp, vs)
            if self.ai >= len(self.actions):
                self.done = True
                return 0, None
            action = self.actions[self.ai]
            self.ai += 1
            room = self.room(zp)
            self.log.append('%3d %-30s (%s, %s)' % (self.ai, action, room.key if room else '?',
                                                   'VOCÊ' if zp[Z['hero']] == 0 else 'LÚCIA'))
            self.times.append(self.n * 0.032)
            self.clicks, self.pending = self.plan(action, zp, vs)
            return self.do_click(zp, vs)
        return 0, None

    pending = []
    times = []
    retries = 0
    before = None

    def talk(self, zp):
        """The button for a speech: at once, or (video) after time to read it."""
        if not self.video:
            return FIRE if self.n % 4 == 0 else 0
        if self.talk_n is None:
            self.talk_n = self.n
        need = int((1.0 + 0.75 * zp[Z['lines']]) / 0.032)
        e = self.n - self.talk_n - need
        return FIRE if e >= 0 and e % 6 < 2 else 0

    def do_click(self, zp, vs):
        x, y = self.clicks[0]
        if self.stage == 'ready':
            if self.video:
                x0, y0 = zp[Z['curX']], zp[Z['curY']]
                d = max(abs(x - x0), abs(y - y0))
                n = max(3, min(14, d // 8))
                self.glide = []
                for i in range(1, n):
                    t = i / n
                    t = t * t * (3 - 2 * t)
                    self.glide.append((round(x0 + (x - x0) * t), round(y0 + (y - y0) * t)))
                self.stage = 'glide'
                return 0, None
            self.stage = 'warpy'
            return 0, (Z['warpY'], y)
        return 0, None

    def advance(self, zp, vs):
        """The click's later steps: warpX, then the button, then release."""
        x, y = self.clicks[0]
        if self.stage == 'glide':
            if not self.glide:
                self.stage = 'warpy'
                return 0, (Z['warpY'], y)
            gx, gy = self.glide[0]
            self.gphase = not getattr(self, 'gphase', False)
            if self.gphase:
                return 0, (Z['warpY'], gy)
            self.glide.pop(0)
            return 0, (Z['warpX'], gx + 1)
        if self.stage == 'warpy':
            self.stage = 'warpx'
            return 0, (Z['warpX'], x + 1)
        if self.stage == 'warpx':
            self.stage = 'fire'
            self.wait = 9 if self.video else 2      # (video: a rest on the target, the sentence shows)
            return 0, None
        if self.stage == 'fire':
            self.stage = 'release'
            self.before = zp[Z['clickN']]
            if self.log:
                self.log[-1] += ' [%d,%d hover %02X]' % (x, y, zp[Z['hover']])
            return FIRE, None
        if self.stage == 'release':
            if zp[Z['clickN']] == self.before:      # not taken (the game was busy): again
                self.rwait = getattr(self, 'rwait', 0) + 1
                if self.rwait < 30:                 # (it may yet be taken: a tune ending first)
                    return 0, None
                self.rwait = 0
                self.retries += 1
                assert self.retries < 50, 'the click is never taken'
                self.stage = 'fire'
                self.wait = 8
                return 0, None
            self.retries = 0
            self.rwait = 0
            self.clicks.pop(0)
            self.stage = 'ready'
            self.last_click = (zp[Z['clickN']]) & 0xFF
            self.stable = 0
            self.wait = 3
            return 0, None
        return 0, None


def flag_set(vs, game, name):
    n = game.flags[name]
    return bool(vs[V['gflags'] + n // 8] >> (n % 8) & 1)


def main():
    args = sys.argv[1:]
    emu_opts = []
    if '--' in args:
        k = args.index('--')
        emu_opts = args[k + 1:]
        args = args[:k]
    game = GM.build()
    import compile as C
    for r in game.rooms:            # (the flags get their numbers as the compiler sees them)
        pass
    C_game = game
    # number the flags exactly as tools/compile.py does: compile it (in memory)
    C.build_resident(C_game)
    import art
    for r in C_game.rooms:
        C.build_room(C_game, r, art)
    actions = [a.strip() for a in WALKTHROUGH.strip().splitlines() if a.strip()]
    bot = Bot(C_game, actions)
    bot.video = '--video' in args
    out = os.path.join(ROOT, 'build', 'play')
    os.makedirs(out, exist_ok=True)
    fo, fi = os.path.join(out, 'to-bot'), os.path.join(out, 'from-bot')
    for f in (fo, fi):
        if os.path.exists(f):
            os.remove(f)
        os.mkfifo(f)
    log = open(os.path.join(out, 'emu.txt'), 'w')
    emu = subprocess.Popen([os.path.join(ROOT, 'build', 'run'), os.path.join(ROOT, 'build', 'saci.dsk'),
                            '-t', '3000', '-C', fo + ':' + fi] + emu_opts, stdout=log)
    rd = open(fo, 'rb')
    wr = open(fi, 'wb')
    steps = 0
    end_steps = None
    result = 'the emulator stopped'
    while True:
        buf = rd.read(513)
        if len(buf) < 513:
            break
        zp, vs = buf[:256], buf[256:512]
        steps += 1
        if bot.video and bot.wait and bot.stage == 'fire':
            bot.wait -= 1
            keys, poke = 0, None
        elif bot.stage in ('glide', 'warpy', 'warpx', 'fire', 'release'):
            keys, poke = bot.advance(zp, vs)
        else:
            try:
                keys, poke = bot.step(zp, vs)
            except (AssertionError, KeyError) as e:
                result = 'STOPPED at action %d (%s): %s' % (bot.ai, bot.actions[bot.ai - 1], e)
                break
        if 'fim' in C_game.flags and flag_set(vs, C_game, 'fim') and end_steps is None:
            end_steps = steps
        if end_steps and steps > end_steps + (2000 if bot.video else 400):
            result = 'THE END reached (%.0f s emulated)' % (steps * 0.032)
            break
        if bot.done and end_steps is None and bot.stable > 400:
            result = 'the actions ended, but not the game'
            break
        if bot.done:
            bot.stable += 1
        p = poke or (0, 0)
        wr.write(bytes([keys, p[0], p[1]]))
        wr.flush()
    try:
        wr.close()
        rd.close()
    except BrokenPipeError:
        pass
    try:
        emu.wait(timeout=60)            # (it writes the sound file as it ends)
    except subprocess.TimeoutExpired:
        emu.kill()
    for line in bot.log:
        print(line)
    open(os.path.join(out, 'times.txt'), 'w').write('\n'.join('%.3f' % t for t in bot.times))
    print(result)
    held = {k: flag_set(vs, C_game, k) for k in C_game.flags}
    print('flags set:', ' '.join(k for k, v in held.items() if v))


if __name__ == '__main__':
    main()
