#!/usr/bin/env python3
"""The game's content model and script helpers (used by tools/game.py, compiled by
tools/compile.py, run in Python by tools/sim.py).

A script is a list of ops (tuples); a condition is a tuple too:
  say(text)                       the active hero says it
  sayc(who, text)                 someone says it (who: a speaker of game.speakers)
  set_(flag), clr(flag)           flags (by name; numbered by the compiler)
  hold(flag)                      set it, and clear it when this hero leaves the room
  give(item), take(item)          the active hero's inventory
  xfer()                          the first object goes to the other hero
  goto(room, column)              the active hero goes there (ends the script)
  moveother(room, column)         the other hero goes there
  patch(name), patch2(name)       a change of the room's picture (art.py variants): on the
                                  screen, or only in the clean copy (in an enter script)
  walk(column), face('left'|'right'), wait(n x 50 ms), sound(name), tune(name), redraw()
  if_(cond, then, else_=())       conditions: flag(f), has(i), hero('voce'|'lucia'),
                                  other_here(), holds_other(f), rnd(mask), not_(c), and_(..),
                                  or_(..)
  endgame()                       the ending
  stop()                          the end of the script
"""

ANY = '*'
ANYITEM = '*item'


def say(text):
    return ('say', text)


def sayc(who, text):
    return ('sayc', who, text)


def set_(f):
    return ('set', f)


def clr(f):
    return ('clr', f)


def hold(f):
    return ('hold', f)


def give(i):
    return ('give', i)


def take(i):
    return ('take', i)


def xfer():
    return ('xfer',)


def goto(room, col):
    return ('goto', room, col)


def moveother(room, col):
    return ('moveother', room, col)


def patch(name):
    return ('patch', name)


def patch2(name):
    return ('patch2', name)


def walk(col):
    return ('walk', col)


def face(d):
    return ('face', d)


def wait(n):
    return ('wait', n)


def sound(name):
    return ('sound', name)


def tune(name):
    return ('tune', name)


def redraw():
    return ('redraw',)


def endgame():
    return ('endgame',)


def stop():
    return ('stop',)


def if_(cond, then, else_=()):
    return ('if', cond, list(then), list(else_))


def flag(f):
    return ('flag', f)


def has(i):
    return ('has', i)


def hero(h):
    return ('hero', h)


def other_here():
    return ('other_here',)


def holds_other(f):
    return ('holds_other', f)


def rnd(mask):
    return ('rnd', mask)


def not_(c):
    return ('not', c)


def and_(*cs):
    return ('and',) + cs


def or_(*cs):
    return ('or',) + cs


class Obj:
    def __init__(self, key, name, box, walk=None, face='auto', flag=None):
        self.key, self.name, self.box, self.walk, self.face, self.flag = \
            key, name, box, walk, face, flag


class Room:
    def __init__(self, key, name, floor, minx, maxx):
        self.key, self.name, self.floor, self.minx, self.maxx = key, name, floor, minx, maxx
        self.objs = []
        self.obj_index = {}
        self.handlers = []
        self.enter_ops = []
        self.tick_ops = []

    def obj(self, key, name, box, walk=None, face='auto', when=None, unless=None):
        """when=flag: there while the flag is set; unless=flag: there while it is clear."""
        fl = (when, 0) if when else (unless, 1) if unless else None
        self.obj_index[key] = len(self.objs)
        self.objs.append(Obj(key, name, box, walk, face, fl))
        return key

    def on(self, verb, a, *rest):
        """on(verb, obj, [ops]) or on(verb, obj, obj2, [ops])."""
        if len(rest) == 1:
            b, ops = None, rest[0]
        else:
            b, ops = rest
        self.handlers.append((verb, a, b, list(ops)))

    def enter(self, ops):
        self.enter_ops = list(ops)

    def tick(self, ops):
        self.tick_ops = list(ops)


class Game:
    def __init__(self):
        self.rooms = []
        self.room_num = {}
        self.items = []
        self.item_num = {}
        self.flags = {}
        self.global_handlers = []
        self.speakers = []
        self.who_num = {}
        self.start_ops = []
        self.start_room = None
        self.start_x = [0, 0]
        self.hero_colors = ['W', 'G']

    def room(self, key, name, floor=120, minx=0, maxx=37):
        r = Room(key, name, floor, minx, maxx)
        self.room_num[key] = len(self.rooms)
        self.rooms.append(r)
        return r

    def item(self, key, name):
        assert len(name) <= 13, name
        self.item_num[key] = len(self.items) + 1
        self.items.append((key, name))
        return key

    def speaker(self, key, color):
        self.who_num[key] = len(self.speakers)
        self.speakers.append((key, color))

    def flag_num(self, name):
        if name not in self.flags:
            self.flags[name] = len(self.flags) + 1      # (0: none)
            assert self.flags[name] < 256
        return self.flags[name]

    def on(self, verb, a, *rest):
        if len(rest) == 1:
            b, ops = None, rest[0]
        else:
            b, ops = rest
        self.global_handlers.append((verb, a, b, list(ops)))
