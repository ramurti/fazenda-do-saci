# A Fazenda do Saci for the TK2000 (an original adventure; disk only)
#   make        build/saci.dsk: boots with CALL 49408
#   make dist   dist/: the disk and INSTRUCTIONS.txt (kept in git)
#   make run    build/run: the headless emulator used by the tests

PYTHON ?= .venv/bin/python3
EMU ?= ../emulador-tk2000/src
SDL_CFLAGS = $(shell sdl2-config --cflags)
SDL_LIBS = $(shell sdl2-config --libs)
TOOLS = tools/compile.py tools/game.py tools/art.py tools/sprites.py tools/script.py tools/font.py tools/gfx.py tools/lz.py

all: build/saci.dsk

build/snd.inc: tools/mksnd.py
	mkdir -p build
	$(PYTHON) tools/mksnd.py $@

build/gen.inc build/tables.inc build/resident.bin build/sprites.bin: $(TOOLS)
	mkdir -p build
	rm -f build/room_*.bin
	$(PYTHON) tools/compile.py

build/saci.bin: src/main.s src/sound.s src/title.s build/gen.inc build/tables.inc build/snd.inc cfg/game.cfg
	ca65 -g -I src -I build -o build/main.o -l build/main.lst src/main.s
	ld65 -C cfg/game.cfg -m build/saci.map -Ln build/saci.lbl -o $@ build/main.o

build/saci.dsk: build/saci.bin build/resident.bin build/sprites.bin src/boot.s tools/mkdisk.py
	$(PYTHON) tools/mkdisk.py $@

dist: build/saci.dsk INSTRUCTIONS.txt
	mkdir -p dist
	cp build/saci.dsk INSTRUCTIONS.txt dist/

run: build/run

build/run: tools/harness/run.cpp
	c++ -std=c++17 -O2 -w -I$(EMU) $(SDL_CFLAGS) -include $(EMU)/pch.h tools/harness/run.cpp \
	    $(EMU)/Bus.cpp $(EMU)/Cpu6502.cpp $(EMU)/Rom.cpp $(EMU)/Ram.cpp $(EMU)/Video.cpp \
	    $(EMU)/Audio.cpp $(EMU)/Keyboard.cpp $(EMU)/Tape.cpp $(EMU)/Disk.cpp $(SDL_LIBS) -o $@

.PHONY: all dist run
