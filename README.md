# A Fazenda do Saci

An original point-and-click adventure for the Microdigital TK2000 II Color (64K, with the disk
interface), in the style of the late-80s verb-and-cursor adventures. The story, characters, art,
puzzles, texts, font and music are this project's own; the creatures are from Brazilian folklore.
The screens are in Portuguese. Disk only.

> Status: **complete and playable** from start to end (the walkthrough is played by a bot in the
> emulator, `tools/play.py`); waiting for the owner's play-test. How to play: `INSTRUCTIONS.txt`.

## The story

1984, in the hills of Minas Gerais. Your grandfather has left you the old **Fazenda Boa Vista**;
the lawyer's condition: you must spend **one night** there. You arrive at dusk with your cousin
**Lúcia** and find the farm upside down: the clock in the living room runs backwards, the cows
were milked backwards, the dog barks at nothing. The farm's **Saci**, who has lived in its
bamboo for a hundred years, has been caught in a bottle, and without him the old legends run
loose: a **Mula-sem-cabeça** gallops in the pasture breathing fire, the **Curupira** has closed
the forest. Behind it all is **Dr. Grileiro**, a land speculator who wants the heirs scared away
by sunrise, so that he can buy the farm for nothing.

People: **Dona Zefa**, the old cook, who knows every legend and talks in riddles over her pão de
queijo; **Seu Tião**, the grumpy caretaker (suspicious, but innocent); **the Saci**, mocking
from inside his bottle; **the Curupira**, feet turned backwards, guardian of the forest; **the
Mula-sem-cabeça**, under a curse; **Dr. Grileiro** and his dog.

## Playing

- Two heroes, **VOCÊ** (a striped shirt) and **LÚCIA** (a green dress). **TROCAR** switches
  between them; each one keeps a place and an inventory (its name heads the inventory). The other
  hero follows through the exits, unless holding something. Some puzzles need both: one holds,
  the other acts.
- The cursor moves with the arrows (or a joystick); the button (SPACE) clicks. Click a verb, then
  something in the room or in the inventory (and, for USAR ... COM ... and DAR ... PARA ...,
  a second thing). Clicking in the room with no verb walks there.
- Verbs: **OLHAR, PEGAR, USAR, ABRIR, FALAR, DAR, IR, TROCAR**.
- No dead ends and no deaths: like the best games of the genre, every puzzle can always be solved.

## The farm (20 places)

| # | Place | What is there |
|---|---|---|
| 1 | PORTEIRA | the gate, the road, the sign; the ending happens here |
| 2 | TERREIRO | the yard, the well (water), the path to everything |
| 3 | VARANDA | the porch, the hammock, the front door |
| 4 | SALA | the clock running backwards, grandpa's portrait (a small key behind it) |
| 5 | COZINHA | Dona Zefa, the wood stove, pão de queijo, matches |
| 6 | ESCRITÓRIO | grandpa's desk and his map of the farm (the forest's secret) |
| 7 | CORREDOR | the attic hatch in the ceiling (the ladder must be held) |
| 8 | SÓTÃO | dark; grandpa's chest: his diary |
| 9 | QUINTAL | the clothesline, the bucket, the rosebush (thorns) |
| 10 | CURRAL | the backwards-milked cows, Seu Tião's jacket (the Saci's pipe) |
| 11 | PAIOL | the barn: the ladder, the lantern, Seu Tião asleep |
| 12 | PASTO | the Mula-sem-cabeça gallops |
| 13 | ESTRADA DO MORRO | the hill road to the chapel |
| 14 | CAPELA | locked; candles, the bell |
| 15 | BEIRA DO RIO | the river, the path to the mill |
| 16 | MOINHO | the old mill: Dr. Grileiro's jeep and his dog |
| 17 | ORLA DA MATA | the forest's edge: the backwards footprints |
| 18 | TRILHA | a forest path (walk against the footprints) |
| 19 | GROTA | a deeper path (again) |
| 20 | MATA FUNDA | the Curupira's clearing |

## The puzzles (the solution, in order of dependence)

1. COZINHA: talk to Dona Zefa (the legends, then a hint for the next step each time); take a
   **pão de queijo** and the **fósforos**.
2. PAIOL: take the **lampião** and the **escada**; light the lantern with the matches.
3. SALA: look at / open the portrait: a **chave pequena**.
4. CORREDOR: one hero uses the ladder (holds it), switch, the other climbs to the SÓTÃO.
5. SÓTÃO: dark unless the one who climbs carries the lit lantern (DAR it first); open the chest with the small key: grandpa's **diário**
   (how to free the Mula, what the Saci needs, the forest's rule).
6. ESCRITÓRIO: the **mapa**: "na mata, ande sempre CONTRA as pegadas".
7. QUINTAL: the **balde**; TERREIRO: fill it at the well; PAIOL: pour it on Seu Tião. Awake, he
   tells what he saw (Grileiro went into the forest with a bottle, the Curupira took it from him)
   and gives his **fumo de rolo** ("o Curupira gosta").
8. CURRAL: Seu Tião's jacket: the Saci's **cachimbo** (he found it in the pasture).
9. ORLA DA MATA, TRILHA, GROTA: go the opposite way to the footprints (the wrong way leads back to
   the edge). MATA FUNDA: give the tobacco to the Curupira: the **garrafa** with the Saci.
10. QUINTAL: a thorn from the rosebush (**espinho**).
11. PASTO: one hero uses the lit lantern: the Mula stops, dazzled; switch, the other uses the
    thorn on her: one drop of blood breaks the curse. She is **Dona Rosa**, the chapel's old
    keeper; she gives the **chave da capela**.
12. ESTRADA DO MORRO, CAPELA: open with the key; take a **vela**; light it with the matches.
13. MOINHO: give the pão de queijo to Grileiro's dog (it eats and sleeps); open the jeep: the
    Saci's red **gorro**.
14. The bottle: its cork is sealed with wax; use the lit candle on it: the Saci is out, but
    weak. Give him the cap and the pipe: the Saci is himself again. The clock runs forwards.
15. Dawn: Dr. Grileiro arrives at the PORTEIRA with his papers. Go there: the Saci, the Curupira
   and Dona Rosa give him the scare of his life. The farm is yours. FIM.

## How it works (the engine)

- Memory: the engine and the resident data at `$0800-$1FFF` and `$4000-$9FFF`; hi-res page 1
  (`$2000`) is shown; page 2 (`$A000`) keeps the room's picture clean (what is behind the heroes,
  the cursor and the texts); the room being played is loaded from the disk into the RAM under the
  ROM (`$C200-$FFFF`). The disk reader of the boot loader stays at `$0400-$07FF`, callable.
- Screen: rows 0-127 the room (280 x 128); rows 129-139 the sentence ("usar escada com ...");
  rows 142-189 the verbs (left) and, at the right, the active hero's name and three of its things
  (scrolled by the arrows). The texts: 28 columns of 10 pixels, every dot a whole pixel pair (no
  color fringes).
- The cursor is drawn in XOR; the speeches in a black box over the top of the room (the room
  comes back from page 2). A room's tick script runs every ~25 frames (the Mula's gallop, the
  Saci's whistle); a tune stops at the button without losing the click.
- The heroes: masked sprites (3 bytes x 44 rows, palette 0) that walk along the room's floor a
  byte at a time, with walking frames.
- The game's content is written in `tools/game.py` (rooms, objects, hotspots, texts and the
  scripts as Python calls, `tools/script.py`) and compiled by `tools/compile.py`: the resident
  data at `$0900` (the font, the names, the global handlers), one pack per room (header, objects,
  handlers, scripts, texts, picture patches, the LZ picture) built for `$E000`, and the equates
  for the engine. The 6502 runs the scripts' bytecode (`RunScript` in `src/main.s`).
- The art is drawn in code (`tools/art.py`: the places, the patches as changed versions of a
  picture, the title and the ending; `tools/sprites.py`: the heroes, an even- and an odd-column
  version of each frame; `tools/font.py`: the font).
- `tools/play.py` plays the walkthrough in the headless emulator (`build/run -C`, the zero page
  and the game's variables to the bot every step; the bot places the cursor with the engine's
  warp hook and presses the button): it must reach THE END (about 245 s emulated). With
  `-- -s TIME:FILE.ppm` it takes screenshots of the same run.

## Building

```sh
python3 -m venv .venv && .venv/bin/pip install pillow py65
make            # build/saci.dsk (boots with CALL 49408)
make dist       # dist/: the disk and INSTRUCTIONS.txt
make run        # build/run, the headless emulator (from ../emulador-tk2000/src) used by the tests
.venv/bin/python3 tools/play.py     # the walkthrough, played in the emulator
tools/longplay.sh                   # build/lp/fazenda-do-saci-longplay.mp4: the whole game in one take (~11 min, needs ffmpeg)
.venv/bin/python3 tools/art.py      # build/rooms.png, build/screens.png: all the pictures
```

Needs `ca65`/`ld65` (cc65) and, for `make run`, SDL2.

## The plan

- [x] 1. Disk: the boot loader with a resident, callable page reader; a room loaded at run time
- [x] 2. Screen: the font (upper and lower case, accents), the verbs, the inventory, the
      sentence line, the cursor
- [x] 3. Rooms: the picture from the disk, the heroes walking, the exits
- [x] 4. Scripts: the compiler, the 6502 interpreter, the walkthrough test
- [x] 5. The content: the 20 places, the objects, the puzzles, the texts
- [x] 6. Title, music, sounds, the ending
- [x] 7. Tests: the walkthrough played in the emulator (tools/play.py); the cursor's arrows
      and the button checked by hand in the emulator
- [x] 8. dist/, INSTRUCTIONS.txt, the public repo
- [ ] 9. The owner's play-test and the changes it brings
