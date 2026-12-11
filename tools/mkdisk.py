#!/usr/bin/env python3
"""A Fazenda do Saci's disk (140K, DOS 3.3 sector order like an Apple .dsk; after the Kung Fu
Master port's mkdsk.py). Track 0, physical sectors 0-3: src/boot.s (the boot loader and the disk
reader the game keeps); from track 1 on, one page a sector (page index = (track - 1) * 16 +
physical sector): the resident data, the engine, the sprites, then the rooms (tools/compile.py
DISK_* gives the indexes). Boot with CALL 49408.

    mkdisk.py OUT.dsk
"""
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
B = os.path.join(ROOT, 'build')
sys.path.insert(0, HERE)
import compile as C  # noqa: E402

P2D = [0, 7, 14, 6, 13, 5, 12, 4, 11, 3, 10, 2, 9, 1, 8, 15]     # physical sector -> in the file


def pages(data):
    data += bytes(-len(data) % 256)
    return [data[i:i + 256] for i in range(0, len(data), 256)]


def main():
    out = sys.argv[1]
    parts = [  # (file, page index, max pages, load page)
        ('resident.bin', C.DISK_RESIDENT, C.DISK_ENGINE - C.DISK_RESIDENT, C.RESIDENT >> 8),
        ('saci.bin', C.DISK_ENGINE, C.DISK_SPRITES - C.DISK_ENGINE, 0x40),
        ('sprites.bin', C.DISK_SPRITES, C.DISK_ROOMS - C.DISK_SPRITES, C.SPRITES >> 8),
    ]
    disk = {}
    inc = []
    for name, first, maxp, load in parts:
        ps = pages(open(os.path.join(B, name), 'rb').read())
        assert len(ps) <= maxp, '%s: %d pages (at most %d)' % (name, len(ps), maxp)
        for k, p in enumerate(ps):
            disk[first + k] = p
        inc.append('        .byte   $%02X, $%02X, %d, $%02X' % (first & 0xFF, first >> 8, len(ps), load))
    inc.append('        .byte   0, 0, 0, 0')
    open(os.path.join(B, 'bootparts.inc'), 'w').write('\n'.join(inc) + '\n')
    first = C.DISK_ROOMS
    for f in sorted(glob.glob(os.path.join(B, 'room_*.bin'))):
        for p in pages(open(f, 'rb').read()):
            disk[first] = p
            first += 1
    subprocess.run(['ca65', '-I', B, '-D', 'START=$4000', '-o', os.path.join(B, 'boot.o'),
                    '-l', os.path.join(B, 'boot.lst'), os.path.join(ROOT, 'src', 'boot.s')], check=True)
    subprocess.run(['ld65', '-C', os.path.join(ROOT, 'cfg', 'raw.cfg'), '-o', os.path.join(B, 'boot.bin'),
                    os.path.join(B, 'boot.o')], check=True)
    boot = open(os.path.join(B, 'boot.bin'), 'rb').read()
    assert len(boot) <= 4 * 256, len(boot)
    dsk = bytearray(35 * 16 * 256)

    def put(track, phys, page):
        off = (track * 16 + P2D[phys]) * 256
        dsk[off:off + len(page)] = page
    for p, page in enumerate(pages(bytes(boot))):
        put(0, p, page)
    for idx, page in disk.items():
        assert idx < 34 * 16
        put(1 + idx // 16, idx % 16, page)
    open(out, 'wb').write(dsk)
    print('%s: boot loader %d bytes, %d pages used (of %d)' % (out, len(boot), max(disk) + 1, 34 * 16))


if __name__ == '__main__':
    main()
