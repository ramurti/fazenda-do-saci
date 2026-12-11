; A FAZENDA DO SACI for the TK2000 (an original point-and-click adventure).
;
; Memory: $0000 zero page ($EE-$FE: the disk reader's); $0200-$07FF the disk reader (src/boot.s:
; LoadPages at $0430); $0800-$08FF the game's variables; $0900-$1FFF resident data
; (build/gen/resident.inc: the font, the texts, the global scripts); $2000 hi-res page 1 (shown);
; $4000-$9FFF this program; $A000 hi-res page 2 (the room's clean picture); $C200-$DFFF the
; heroes' sprites; $E000-$FFFF the room being played (a room pack from the disk, tools/compile.py).
; The RAM under the ROM stays selected: the game never calls the ROM.
;
; Screen: rows 0-127 the room; 129-139 the sentence line; 142-189 the verbs (left, 2 columns of
; 4) and the active hero's inventory (right, 4 lines, scrolled by the arrows at the right).
; Text: 28 columns of 10 pixels (tools/font.py).

        .setcpu "6502"

KBOUT       = $C000
KBIN        = $C010
SPK         = $C030
VCOLOR      = $C050
PAGE1       = $C054
CTRL_OFF    = $C05E
RAMSEL      = $C05B
LoadPages   = $0430
lpFirst     = $F9
lpCount     = $FB
lpDest      = $FC

KEY_UP      = $01
KEY_DOWN    = $02
KEY_LEFT    = $04
KEY_RIGHT   = $08
KEY_FIRE    = $10
KEY_RET     = $20
KEY_ARROWS  = $0F

ROOM        = $E000         ; the room pack
ROOM_PIC    = ROOM + 0      ; .word the picture (lz), packed page
ROOM_ENTER  = ROOM + 2      ; .word the enter script (0: none)
ROOM_NOBJ   = ROOM + 4
ROOM_OBJS   = ROOM + 5      ; .word the objects (OBJ_SIZE bytes each)
ROOM_HAND   = ROOM + 7      ; .word the handlers (verb, o1, o2, script), $FF ends
ROOM_FLOOR  = ROOM + 9      ; the heroes' feet row
ROOM_MINX   = ROOM + 10     ; the heroes' leftmost and rightmost byte column
ROOM_MAXX   = ROOM + 11
ROOM_TICK   = ROOM + 12     ; .word a script run every TICK_N frames (0: none)

OBJ_SIZE    = 10            ; x0, x1 (pairs), y0, y1 (rows), walk column ($FF: none), name
                            ; (.word), flag (0: always there), polarity (1: there while the flag
                            ; is clear), facing (0 left, 1 right)
HERO_W      = 3
HERO_H      = 44
INV_MAX     = 16
INV_SHOWN   = 3             ; items shown (lines 1-3; line 0: the active hero's name)
TEXT_ROW    = 129           ; the sentence line
UI_ROW      = 142           ; the verbs' and the inventory's first line (12 rows apart)
INV_COL     = 14
ARROW_COL   = 27
TICK_N      = 25

; objects: 1-63 items; $40 + h a hero; $80 + n the room's object n
OBJ_HERO    = $40
ANY         = $FF           ; in handlers: any object
ANYITEM     = $FE           ; any item

; --- zero page -----------------------------------------------------------------------------------
keys        = $00
oldKeys     = $01
newKeys     = $02
rnd         = $03           ; 2 bytes
curX        = $05           ; the cursor: pair (0-135), row (0-184)
curY        = $06
curOn       = $07
spd         = $08           ; the cursor's speed (accelerates while held)
hero        = $09           ; the active hero (0 VOCÊ, 1 LÚCIA)
verb        = $0A           ; 0: none (walk)
obj1        = $0B
obj2        = $0C
needTwo     = $0D           ; 1: obj1 chosen, the second is wanted
hover       = $0E           ; the thing under the cursor (0: nothing)
shownHover  = $0F
shownVerb   = $10
shownObj1   = $11
loaded      = $12           ; the room in memory ($FF: none)
tickCnt     = $13
sentDirty   = $14
pendRoom    = $15           ; a room to enter after the script ($FF: none)
color       = $16           ; text: the dots' mask ($FF white, $55 green/cyan, $AA blue/red)
palBit      = $17           ; text: $80 for cyan/red
tcol        = $18           ; text: the column, the row
trow        = $19
lines       = $1A
waitT       = $1B           ; 2 bytes
stopScr     = $1D
anim        = $1E
other       = $1F
; pointers and scratch
ptr         = $40           ; 2 bytes
ptr2        = $42           ; 2 bytes
sptr        = $44           ; 2 bytes: text
sp          = $46           ; 2 bytes: the script's pc
gp          = $48           ; 2 bytes: a glyph
spr         = $4A           ; 2 bytes: a sprite
msk         = $4C           ; 2 bytes: its mask
t0          = $50
t1          = $51
t2          = $52
t3          = $53
t4          = $54
t5          = $55
t6          = $56
t7          = $57
bcol        = $58
brow        = $59
bw          = $5A
bh          = $5B
hx          = $5C
hy          = $5D
nlen        = $5E
bper        = $5F
nmask       = $60
tptr        = $61           ; 2 bytes: a tune
tidx        = $63
ntog        = $64
tobj        = $65           ; Execute: the room object walked to
; for the tests (tools/play.py): the bot reads these and writes warpX/Y
idle        = $66           ; 1: in the main loop, waiting
clickN      = $6A           ; clicks so far (mod 256)
talking     = $67           ; 1: a speech waits for the button
warpX       = $68           ; (non-zero: the cursor goes to warpX - 1, warpY)
warpY       = $69
pcol        = $6B           ; OpPatch: the patch's place
pcol2       = $6C
prow        = $6D
prow2       = $6E
; Unpack
src         = $70           ; 2 bytes
dst         = $72           ; 2 bytes
mptr        = $74           ; 2 bytes
flags       = $76
count       = $77

; --- the game's variables ($0800, cleared at a new game) -------------------------------------------
VARS        = $0800
gflags      = $0800         ; 32 bytes: 256 flags
heroRoom    = $0820         ; 2
heroX       = $0822         ; 2: the left byte column
heroFace    = $0824         ; 2: 0 left, 1 right
heroHold    = $0826         ; 2: the flag this hero holds (0: none)
invN        = $0828         ; 2
invTop      = $082A         ; 2
inv         = $0830         ; 2 x INV_MAX
heroAnim    = $0850         ; 2
VARS_END    = $0860

        .segment "CODE"

Start:
        sei
        cld
        ldx     #$FF
        txs
        sta     RAMSEL
        sta     CTRL_OFF
        sta     VCOLOR
        sta     PAGE1
        lda     #0                  ; the game's zero page ($00-$7F) cleared
        ldx     #$7F
:       sta     $00,x
        dex
        bpl     :-
        lda     #$FF
        sta     pendRoom
        lda     #$5A
        sta     rnd
        lda     #$C3
        sta     rnd+1
        jsr     Title
NewGame:
        ldx     #VARS_END - VARS - 1
        lda     #0
:       sta     VARS,x
        dex
        bpl     :-
        ldx     #1
@h:     lda     #START_ROOM
        sta     heroRoom,x
        lda     StartX,x
        sta     heroX,x
        lda     #1
        sta     heroFace,x
        dex
        bpl     @h
        lda     #0
        sta     hero
        sta     verb
        sta     obj1
        sta     obj2
        sta     needTwo
        sta     curOn
        lda     #$FF
        sta     loaded
        lda     #70
        sta     curX
        lda     #100
        sta     curY
        jsr     ClearScreen
        jsr     DrawVerbs
        lda     #START_SCRIPT_LO    ; the opening
        sta     sp
        lda     #START_SCRIPT_HI
        sta     sp+1
        lda     heroRoom
        jsr     EnterRoom
        jsr     RunScript
        jsr     AfterScript

; --- the main loop -------------------------------------------------------------------------------
Main:
        lda     warpX               ; (the tests move the cursor directly)
        beq     :+
        jsr     CursorOff
        ldx     warpX
        dex
        stx     curX
        lda     warpY
        sta     curY
        lda     #0
        sta     warpX
:       jsr     CursorOn
        lda     #1
        sta     idle
        jsr     ReadKeys
        jsr     MoveCursor
        jsr     FindHover
        jsr     ShowSentence
        lda     newKeys
        and     #KEY_FIRE | KEY_RET
        beq     @tick
        jsr     Click
@tick:  inc     tickCnt
        lda     tickCnt
        cmp     #TICK_N
        bcc     @wait
        lda     #0
        sta     tickCnt
        lda     ROOM_TICK+1         ; the room's own tick (an animation...)
        beq     @wait
        sta     sp+1
        lda     ROOM_TICK
        sta     sp
        jsr     RunScript
        jsr     AfterScript
@wait:  lda     #10
        jsr     Wait
        jmp     Main

; after a script: a room to enter, the sentence again
AfterScript:
        lda     pendRoom
        cmp     #$FF
        beq     @s
        lda     #$FF
        sta     pendRoom
        ldx     hero
        lda     heroRoom,x
        jsr     EnterRoom
@s:     lda     #$FF
        sta     shownHover
        rts

; --- the cursor ----------------------------------------------------------------------------------
MoveCursor:
        lda     keys
        and     #KEY_ARROWS
        bne     :+
        lda     #1
        sta     spd
        rts
:       lda     spd                 ; faster while held
        cmp     #6
        bcs     :+
        inc     spd
:       jsr     CursorOff
        lda     spd
        lsr
        clc
        adc     #1
        sta     t0                  ; pairs a frame: 1-4
        asl
        sta     t1                  ; rows a frame: 2-8
        lda     keys
        and     #KEY_LEFT
        beq     @r
        lda     curX
        sec
        sbc     t0
        bcs     :+
        lda     #0
:       sta     curX
@r:     lda     keys
        and     #KEY_RIGHT
        beq     @u
        lda     curX
        clc
        adc     t0
        cmp     #136
        bcc     :+
        lda     #135
:       sta     curX
@u:     lda     keys
        and     #KEY_UP
        beq     @d
        lda     curY
        sec
        sbc     t1
        bcs     :+
        lda     #0
:       sta     curY
@d:     lda     keys
        and     #KEY_DOWN
        beq     @x
        lda     curY
        clc
        adc     t1
        cmp     #185
        bcc     :+
        lda     #184
:       sta     curY
@x:     rts

CursorOn:
        lda     curOn
        bne     :+
        jsr     XorCursor
        lda     #1
        sta     curOn
:       rts

CursorOff:
        lda     curOn
        beq     :+
        jsr     XorCursor
        lda     #0
        sta     curOn
:       rts

; the arrow, XOR at pair curX, row curY (8 pixels x 8 rows)
XorCursor:
        ldx     curX                ; x = 2 curX: the byte, the shift
        lda     PairByte,x
        sta     t2
        lda     PairShift,x
        sta     t3
        ldy     #0
@row:   sty     t4
        tya
        clc
        adc     curY
        tax
        lda     LineLo,x
        clc
        adc     t2
        sta     ptr
        lda     LineHi,x
        sta     ptr+1
        ldy     t4
        lda     CursorShape,y
        jsr     Spread              ; t5 = the first byte's bits, t6 the next's
        ldy     #0
        lda     (ptr),y
        eor     t5
        sta     (ptr),y
        lda     t6
        beq     :+
        iny
        lda     (ptr),y
        eor     t6
        sta     (ptr),y
:       ldy     t4
        iny
        cpy     #8
        bcc     @row
        rts

; A (8 pixel bits) shifted left by t3: t5 = bits 0-6, t6 = bits 7-13
Spread: sta     t5
        lda     #0
        sta     t6
        ldx     t3
        beq     @s
@l:     asl     t5
        rol     t6
        dex
        bne     @l
@s:     lda     t5                  ; bit 7 of the low part goes to the next byte
        asl
        rol     t6
        lda     t5
        and     #$7F
        sta     t5
        rts

CursorShape:
        .byte   %00000011, %00001111, %00111111, %11111111, %00111111, %00110011, %11000000
        .byte   %00000000

; --- what is under the cursor --------------------------------------------------------------------
FindHover:
        lda     #0
        sta     hover
        lda     curY
        cmp     #128
        bcs     @ui
        ; the room's objects (the last one found wins: the ones listed later are in front)
        lda     ROOM_OBJS
        sta     ptr2
        lda     ROOM_OBJS+1
        sta     ptr2+1
        ldx     #0
@o:     cpx     ROOM_NOBJ
        bcs     @heroes
        stx     t7
        jsr     ObjThere
        beq     @next
        ldy     #0
        lda     curX
        cmp     (ptr2),y            ; x0 <= curX <= x1
        bcc     @next
        iny
        lda     (ptr2),y
        cmp     curX
        bcc     @next
        iny
        lda     curY
        cmp     (ptr2),y
        bcc     @next
        iny
        lda     (ptr2),y
        cmp     curY
        bcc     @next
        lda     t7
        ora     #$80
        sta     hover
@next:  lda     ptr2
        clc
        adc     #OBJ_SIZE
        sta     ptr2
        bcc     :+
        inc     ptr2+1
:       ldx     t7
        inx
        bne     @o
@heroes:                            ; the other hero, if here
        jsr     OtherHere
        beq     @done
        ldx     other
        lda     heroX,x             ; pairs: 7 col / 2 .. + 10
        jsr     ColToPair
        cmp     curX
        beq     :+
        bcs     @done
:       clc
        adc     #10
        cmp     curX
        bcc     @done
        lda     ROOM_FLOOR
        sec
        sbc     #HERO_H
        cmp     curY
        beq     :+
        bcs     @done
:       lda     ROOM_FLOOR
        cmp     curY
        bcc     @done
        lda     other
        ora     #OBJ_HERO
        sta     hover
@done:  rts
@ui:    cmp     #UI_ROW
        bcc     @done
        jsr     UiCell              ; t0 = line (0-3), t1 = column
        lda     t1
        cmp     #INV_COL
        bcc     @done
        cmp     #ARROW_COL
        bcs     @done
        lda     t0                  ; an item: inv[top + line - 1] (line 0: the hero's name)
        beq     @done
        sec
        sbc     #1
        ldx     hero
        clc
        adc     invTop,x
        cmp     invN,x
        bcs     @done
        jsr     InvIndex
        lda     inv,x
        sta     hover
        rts

; A = a byte column: its first pair (7 A / 2, rounded up)
ColToPair:
        sta     t6
        asl
        asl
        asl
        sec
        sbc     t6                  ; 7 A (< 256: columns < 37)
        clc
        adc     #1
        lsr
        rts

; t0 = the UI line under the cursor (0-3), t1 = the text column (0-27)
UiCell: lda     curY
        sec
        sbc     #UI_ROW
        ldx     #0
:       cmp     #12
        bcc     :+
        sbc     #12
        inx
        bne     :-
:       stx     t0
        lda     curX                ; columns of 5 pairs
        ldx     #0
:       cmp     #5
        bcc     :+
        sbc     #5
        inx
        bne     :-
:       stx     t1
        rts

; X = A + hero * INV_MAX (the index into inv)
InvIndex:
        ldx     hero
        beq     :+
        clc
        adc     #INV_MAX
:       tax
        rts

; Z clear if the room object at ptr2 is there (its flag)
ObjThere:
        ldy     #7
        lda     (ptr2),y
        beq     @yes
        jsr     FlagTest            ; A = 0 or 1
        iny
        eor     (ptr2),y            ; the polarity
        rts
@yes:   lda     #1
        rts

; other = the other hero; Z clear if in this room
OtherHere:
        lda     hero
        eor     #1
        sta     other
        tax
        lda     heroRoom,x
        ldx     hero
        cmp     heroRoom,x
        beq     :+
        lda     #0
        rts
:       lda     #1
        rts

; --- the clicks ----------------------------------------------------------------------------------
Click:
        lda     #0
        sta     idle
        inc     clickN
        lda     curY
        cmp     #128
        bcc     @room
        cmp     #UI_ROW
        bcs     :+
        rts
:       jsr     UiCell
        lda     t1
        cmp     #INV_COL
        bcs     @inv
        cmp     #6                  ; the verbs: columns 0-5 and 7-12
        bcc     @v0
        cmp     #7
        bcc     @none
        cmp     #13
        bcs     @none
        lda     t0
        clc
        adc     #5
        bne     @verb
@v0:    lda     t0
        clc
        adc     #1
@verb:  jmp     ChooseVerb
@none:  rts
@inv:   cmp     #ARROW_COL
        bcc     @item
        lda     t0                  ; the arrows: up (line 1), down (line 3)
        cmp     #1
        beq     @up
        cmp     #3
        bne     @none
        ldx     hero
        lda     invTop,x
        clc
        adc     #INV_SHOWN
        cmp     invN,x
        bcs     @none
        inc     invTop,x
        jmp     DrawInventory
@up:    ldx     hero
        lda     invTop,x
        beq     @none
        dec     invTop,x
        jmp     DrawInventory
@item:  lda     hover
        beq     @none
        jmp     ClickObject
@room:  lda     hover
        beq     @walk
        jmp     ClickObject
@walk:  lda     verb                ; nowhere: walk there (only without a verb)
        beq     :+
        cmp     #V_IR
        bne     @none
:       ldx     curX                ; to byte column 2 curX / 7 - 1 (the hero's middle)
        lda     PairByte,x
        sec
        sbc     #1
        bcs     :+
        lda     #0
:       jsr     WalkTo
        jmp     ResetSentence

ChooseVerb:
        sta     verb
        lda     #0
        sta     obj1
        sta     obj2
        sta     needTwo
        lda     verb
        cmp     #V_TROCAR
        bne     :+
        jsr     SwitchHero
        jmp     ResetSentence
:       lda     #$FF
        sta     shownHover
        rts

ResetSentence:
        lda     #0
        sta     verb
        sta     obj1
        sta     obj2
        sta     needTwo
        lda     #$FF
        sta     shownHover
        rts

ClickObject:
        ldx     verb
        bne     :+
        ldx     #V_IR
        stx     verb
:       ldx     needTwo
        bne     @second
        sta     obj1
        ; USAR an item, DAR anything: a second thing is wanted
        ldx     verb
        cpx     #V_DAR
        beq     @two
        cpx     #V_USAR
        bne     @go
        cmp     #OBJ_HERO
        bcs     @go
@two:   lda     #1
        sta     needTwo
        lda     #$FF
        sta     shownHover
        rts
@second:
        cmp     obj1
        beq     @no                 ; the same thing twice: nothing
        sta     obj2
@go:    jsr     Execute
        jmp     ResetSentence
@no:    rts

; --- doing it: walk to the thing, then its script ------------------------------------------------
Execute:
        lda     #$FF
        sta     shownHover
        jsr     ShowSentence
        ; walk to the room object (the second one, else the first) or the other hero
        lda     obj2
        bne     :+
        lda     obj1
:       cmp     #$80
        bcc     @hero
        and     #$7F
        sta     tobj
        jsr     ObjPtr
        ldy     #4
        lda     (ptr2),y            ; the walk column
        cmp     #$FF
        beq     @face
        jsr     WalkTo
        lda     tobj
        jsr     ObjPtr
@face:  ldy     #9
        lda     (ptr2),y
        cmp     #$FF                ; auto: towards the thing's middle
        bne     @fset
        ldy     #0
        lda     (ptr2),y
        iny
        clc
        adc     (ptr2),y
        ror                         ; (x0 + x1) / 2
        sta     t6
        ldx     hero
        lda     heroX,x
        jsr     ColToPair
        clc
        adc     #5                  ; the hero's middle pair
        cmp     t6
        lda     #0
        bcs     @fset               ; the thing is left of the middle (or at it)
        lda     #1
@fset:  ldx     hero
        cmp     heroFace,x
        beq     @find
        sta     heroFace,x
        jsr     RedrawHeroes
        jmp     @find
@hero:  cmp     #OBJ_HERO
        bcc     @find
        and     #1                  ; next to the other hero
        tax
        lda     heroX,x
        ldx     hero
        cmp     heroX,x
        bcc     :+
        sbc     #HERO_W             ; (to the left of them)
        jmp     @w
:       adc     #HERO_W
@w:     jsr     WalkTo
@find:  lda     ROOM_HAND           ; the room's handlers, then the global ones
        sta     ptr2
        lda     ROOM_HAND+1
        sta     ptr2+1
        jsr     FindHandler
        bcc     @run
        lda     #<GlobalHandlers
        sta     ptr2
        lda     #>GlobalHandlers
        sta     ptr2+1
        jsr     FindHandler
        bcc     @run
        rts
@run:   jsr     RunScript
        jmp     AfterScript

; ptr2 = the handler table: C = 0 and sp = the script of the first one that fits
FindHandler:
        ldy     #0
@h:     lda     (ptr2),y
        cmp     #$FF
        beq     @none
        cmp     verb
        bne     @next
        iny
        lda     (ptr2),y
        jsr     Fits1
        bne     @n1
        iny
        lda     (ptr2),y
        jsr     Fits2
        bne     @n2
        iny
        lda     (ptr2),y
        sta     sp
        iny
        lda     (ptr2),y
        sta     sp+1
        clc
        rts
@n2:    dey
@n1:    dey
@next:  lda     ptr2
        clc
        adc     #5
        sta     ptr2
        bcc     @h
        inc     ptr2+1
        bne     @h
@none:  sec
        rts

; Z set if the handler's A fits obj1 (Fits1) or obj2 (Fits2)
Fits1:  ldx     obj1
        jmp     Fits
Fits2:  ldx     obj2
Fits:   cmp     #ANY
        beq     @yes
        stx     t6
        cmp     #ANYITEM
        bne     @eq
        lda     t6                  ; an item: 1-63
        beq     @no
        cmp     #OBJ_HERO
        bcs     @no
@yes:   lda     #0
        rts
@eq:    cmp     t6
        rts
@no:    lda     #1
        rts

; A = a room object's number: ptr2 = its entry
ObjPtr: sta     t6
        lda     ROOM_OBJS
        sta     ptr2
        lda     ROOM_OBJS+1
        sta     ptr2+1
        ldx     t6
        beq     @d
@l:     lda     ptr2
        clc
        adc     #OBJ_SIZE
        sta     ptr2
        bcc     :+
        inc     ptr2+1
:       dex
        bne     @l
@d:     rts

; --- the heroes ----------------------------------------------------------------------------------
SwitchHero:
        jsr     CursorOff
        lda     hero
        eor     #1
        sta     hero
        jsr     Blip
        ldx     hero
        lda     heroRoom,x
        cmp     loaded
        beq     :+
        jmp     EnterRoom
:       jsr     RedrawHeroes
        jmp     DrawInventory

; A = the column to walk the active hero to
WalkTo: cmp     ROOM_MINX
        bcs     :+
        lda     ROOM_MINX
:       cmp     ROOM_MAXX
        bcc     :+
        lda     ROOM_MAXX
:       sta     t7
@step:  ldx     hero
        lda     heroX,x
        cmp     t7
        beq     @end
        jsr     CursorOff
        ldx     hero
        jsr     EraseHero
        ldx     hero
        lda     heroX,x
        cmp     t7
        bcc     @right
        dec     heroX,x
        lda     #0
        beq     @f
@right: inc     heroX,x
        lda     #1
@f:     sta     heroFace,x
        lda     heroAnim,x          ; the walk: frames 1, 2, 1, 2...
        cmp     #1
        beq     :+
        lda     #1
        bne     @a
:       lda     #2
@a:     sta     heroAnim,x
        jsr     RedrawHeroes
        jsr     Step
        jsr     CursorOn
        lda     #30
        jsr     Wait
        jmp     @step
@end:   ldx     hero
        lda     #0
        sta     heroAnim,x
        jsr     CursorOff
        jsr     RedrawHeroes
        jmp     CursorOn

; the heroes in this room: the other first, the active one in front
RedrawHeroes:
        jsr     CursorOff
        jsr     OtherHere
        beq     :+
        ldx     other
        jsr     EraseHero
        ldx     other
        jsr     DrawHero
:       ldx     hero
        jsr     EraseHero
        ldx     hero
        jmp     DrawHero

; X = a hero: its rectangle from page 2
EraseHero:
        lda     heroX,x
        sta     bcol
        lda     ROOM_FLOOR
        sec
        sbc     #HERO_H - 1
        sta     brow
        lda     #HERO_W
        sta     bw
        lda     #HERO_H
        sta     bh
        jmp     Restore

; X = a hero: drawn masked over page 2's picture
DrawHero:
        stx     t6
        txa                         ; the frame: hero * 12 + face * 6 + anim * 2 + parity
        asl
        asl
        sta     t7
        asl
        clc
        adc     t7                  ; hero * 12
        sta     t7
        lda     heroFace,x
        beq     :+
        lda     #6
:       clc
        adc     t7
        sta     t7
        lda     heroAnim,x
        asl
        clc
        adc     t7
        sta     t7
        lda     heroX,x
        sta     hx
        and     #1
        clc
        adc     t7
        tax
        lda     SprLo,x
        sta     spr
        lda     SprHi,x
        sta     spr+1
        lda     spr                 ; the mask follows the data
        clc
        adc     #<(HERO_W * HERO_H)
        sta     msk
        lda     spr+1
        adc     #>(HERO_W * HERO_H)
        sta     msk+1
        lda     ROOM_FLOOR
        sec
        sbc     #HERO_H - 1
        sta     hy
        lda     #0
        sta     t5                  ; the sprite's byte index
        lda     #HERO_H
        sta     t4
@row:   ldx     hy
        lda     LineLo,x
        clc
        adc     hx
        sta     ptr
        sta     ptr2
        lda     LineHi,x
        sta     ptr+1
        ora     #$80                ; page 2
        sta     ptr2+1
        ldx     #0
@b:     stx     t3
        txa
        clc
        adc     t5
        tay
        lda     (msk),y
        sta     t2
        lda     (spr),y
        sta     t1
        ldy     t3
        lda     (ptr2),y
        and     t2
        ora     t1
        sta     (ptr),y
        ldx     t3
        inx
        cpx     #HERO_W
        bcc     @b
        lda     t5                  ; (3 x 44 = 132 bytes: the index stays below 256)
        clc
        adc     #HERO_W
        sta     t5
        inc     hy
        dec     t4
        bne     @row
        rts

; --- rooms ---------------------------------------------------------------------------------------
; A = the room: loaded (if not in memory), its picture to page 2, its enter script, shown
EnterRoom:
        pha
        jsr     CursorOff
        pla
        cmp     loaded
        beq     @pic
        sta     loaded
        tax                         ; the room pack from the disk
        lda     RoomFirstLo,x
        sta     lpFirst
        lda     RoomFirstHi,x
        sta     lpFirst+1
        lda     RoomPages,x
        sta     lpCount
        lda     #>ROOM
        sta     lpDest
        jsr     BlackRoom
        jsr     LoadPages
@pic:   lda     ROOM_PIC
        sta     src
        lda     ROOM_PIC+1
        sta     src+1
        ldy     #$A0
        jsr     UnpackSrc
        lda     ROOM_ENTER+1        ; the enter script draws the room's changes into page 2
        beq     @show
        lda     sp                  ; (a script may be running: keep its place)
        pha
        lda     sp+1
        pha
        lda     ROOM_ENTER
        sta     sp
        lda     ROOM_ENTER+1
        sta     sp+1
        jsr     RunScript
        pla
        sta     sp+1
        pla
        sta     sp
@show:  jsr     ShowRoom
        jsr     RedrawHeroes
        jsr     DrawInventory
        lda     #0
        sta     tickCnt
        lda     #$FF
        sta     shownHover
        rts

; rows 0-127: page 2 to page 1
ShowRoom:
        lda     #0
        sta     bcol
        sta     brow
        lda     #40
        sta     bw
        lda     #128
        sta     bh
        jmp     Restore

BlackRoom:
        lda     #0
        sta     bcol
        sta     brow
        lda     #40
        sta     bw
        lda     #128
        sta     bh
        jmp     ClearBlock

; bw x bh bytes at bcol, brow: page 2 to page 1
Restore:
@row:   ldx     brow
        lda     LineLo,x
        clc
        adc     bcol
        sta     ptr
        sta     ptr2
        lda     LineHi,x
        sta     ptr+1
        ora     #$80
        sta     ptr2+1
        ldy     bw
        dey
:       lda     (ptr2),y
        sta     (ptr),y
        dey
        bpl     :-
        inc     brow
        dec     bh
        bne     @row
        rts

; bw x bh bytes of black at bcol, brow (page 1)
ClearBlock:
@row:   ldx     brow
        lda     LineLo,x
        clc
        adc     bcol
        sta     ptr
        lda     LineHi,x
        sta     ptr+1
        ldy     bw
        dey
        lda     #0
:       sta     (ptr),y
        dey
        bpl     :-
        inc     brow
        dec     bh
        bne     @row
        rts

ClearScreen:
        lda     #$20
        sta     ptr+1
        ldy     #0
        sty     ptr
        ldx     #32
        tya
:       sta     (ptr),y
        iny
        bne     :-
        inc     ptr+1
        dex
        bne     :-
        rts

; --- the user interface --------------------------------------------------------------------------
DrawVerbs:
        ldx     #1
@v:     stx     t7
        jsr     VerbPos             ; tcol, trow
        ldx     t7
        lda     VerbLo,x
        sta     sptr
        lda     VerbHi,x
        sta     sptr+1
        lda     #$FF
        sta     color
        lda     #0
        sta     palBit
        jsr     Print
        ldx     t7
        inx
        cpx     #9
        bcc     @v
        rts

; X = a verb (1-8): tcol, trow
VerbPos:
        lda     #0
        cpx     #5
        bcc     :+
        lda     #7
:       sta     tcol
        txa
        sec
        sbc     #1
        and     #3
        tax
        lda     UiRows,x
        sta     trow
        rts

UiRows: .byte   UI_ROW, UI_ROW + 12, UI_ROW + 24, UI_ROW + 36

DrawInventory:
        jsr     CursorOff
        lda     #INV_COL * 10 / 7   ; clear the inventory's area
        sta     bcol
        lda     #UI_ROW
        sta     brow
        lda     #40 - INV_COL * 10 / 7
        sta     bw
        lda     #48
        sta     bh
        jsr     ClearBlock
        lda     #INV_COL            ; the active hero's name
        sta     tcol
        lda     #UI_ROW
        sta     trow
        ldx     hero
        lda     HeroColor,x
        sta     color
        lda     #0
        sta     palBit
        lda     HeroNameLo,x
        sta     sptr
        lda     HeroNameHi,x
        sta     sptr+1
        jsr     Print
        lda     #':'
        jsr     PrintChar
        lda     #0
        sta     t7
@l:     ldx     t7
        lda     UiRows+1,x
        sta     trow
        lda     #INV_COL
        sta     tcol
        txa
        ldx     hero
        clc
        adc     invTop,x
        cmp     invN,x
        bcs     @n
        jsr     InvIndex
        lda     inv,x
        jsr     NamePtr
        ldx     hero
        lda     HeroColor,x
        sta     color
        lda     #0
        sta     palBit
        jsr     Print
@n:     inc     t7
        lda     t7
        cmp     #INV_SHOWN
        bcc     @l
        ; the arrows, when there is more
        lda     #$FF
        sta     color
        ldx     hero
        lda     invTop,x
        beq     :+
        lda     #ARROW_COL
        sta     tcol
        lda     #UI_ROW + 12
        sta     trow
        lda     #'^'
        jsr     PrintChar
:       ldx     hero
        lda     invTop,x
        clc
        adc     #INV_SHOWN
        cmp     invN,x
        bcs     :+
        lda     #ARROW_COL
        sta     tcol
        lda     #UI_ROW + 36
        sta     trow
        lda     #'_'
        jsr     PrintChar
:       lda     #$FF
        sta     shownHover
        rts

; A = an object: sptr = its name
NamePtr:
        cmp     #OBJ_HERO
        bcs     @hr
        tax                         ; an item
        lda     ItemLo,x
        sta     sptr
        lda     ItemHi,x
        sta     sptr+1
        rts
@hr:    cmp     #$80
        bcs     @room
        and     #1
        tax
        lda     HeroNameLo,x
        sta     sptr
        lda     HeroNameHi,x
        sta     sptr+1
        rts
@room:  and     #$7F
        jsr     ObjPtr
        ldy     #5
        lda     (ptr2),y
        sta     sptr
        iny
        lda     (ptr2),y
        sta     sptr+1
        rts

; the sentence line: the verb, the first thing, the preposition, the thing under the cursor
ShowSentence:
        lda     hover
        cmp     shownHover
        bne     :+
        rts
:       sta     shownHover
        jsr     CursorOff
        lda     #0
        sta     bcol
        lda     #TEXT_ROW
        sta     brow
        lda     #40
        sta     bw
        lda     #11
        sta     bh
        jsr     ClearBlock
        lda     #0
        sta     tcol
        lda     #TEXT_ROW
        sta     trow
        lda     #$55                ; green
        sta     color
        lda     #0
        sta     palBit
        ldx     verb
        bne     :+
        ldx     #V_IR
        lda     hover               ; nothing chosen and nothing under it: silence
        bne     :+
        rts
:       lda     VerbLo,x
        sta     sptr
        lda     VerbHi,x
        sta     sptr+1
        jsr     PrintLower          ; the verb, in small letters
        inc     tcol
        lda     #$FF
        sta     color
        lda     obj1
        beq     @hov
        jsr     NamePtr
        jsr     Print
        inc     tcol
        lda     needTwo
        beq     @end
        lda     #$55
        sta     color
        lda     verb
        cmp     #V_DAR
        beq     :+
        lda     #<StrCom
        ldx     #>StrCom
        bne     @prep
:       lda     #<StrPara
        ldx     #>StrPara
@prep:  sta     sptr
        stx     sptr+1
        jsr     Print
        inc     tcol
        lda     #$FF
        sta     color
@hov:   lda     hover
        beq     @end
        jsr     NamePtr
        jmp     Print
@end:   rts

StrCom:     .byte   "com", 0
StrPara:    .byte   "para", 0

; --- text ----------------------------------------------------------------------------------------
; the string at sptr at tcol, trow (stops at 0 or a line break, code 1; sptr past it)
Print:  ldy     #0
        lda     (sptr),y
        beq     @end
        cmp     #1
        beq     @end
        jsr     PrintChar
        inc     sptr
        bne     :+
        inc     sptr+1
:       inc     tcol
        lda     tcol
        cmp     #28
        bcc     Print
@end:   rts

; the same, the capitals in small letters (the verbs in the sentence)
PrintLower:
        ldy     #0
        lda     (sptr),y
        beq     @end
        cmp     #'A'
        bcc     :+
        cmp     #'Z' + 1
        bcs     :+
        ora     #$20
:       jsr     PrintChar
        inc     sptr
        bne     :+
        inc     sptr+1
:       inc     tcol
        bne     PrintLower
@end:   rts

; A = a character code at tcol, trow (ORed, in color/palBit; the caller clears the place)
PrintChar:
        sec
        sbc     #32
        tax
        lda     GlyLo,x
        sta     gp
        lda     GlyHi,x
        sta     gp+1
        ldx     tcol
        lda     ColByte,x
        sta     t2
        lda     ColShift,x
        sta     t3
        ldy     #0
@row:   sty     t4
        tya
        clc
        adc     trow
        tax
        lda     LineLo,x
        clc
        adc     t2
        sta     ptr
        lda     LineHi,x
        sta     ptr+1
        ldy     t4
        lda     (gp),y
        and     color
        beq     @next
        jsr     Spread
        ldy     #0
        lda     (ptr),y
        ora     t5
        ora     palBit
        sta     (ptr),y
        lda     t6
        beq     @next
        iny
        lda     (ptr),y
        ora     t6
        ora     palBit
        sta     (ptr),y
@next:  ldy     t4
        iny
        cpy     #11
        bcc     @row
        rts

; a speech: the string at sptr in its lines (code 1 between them), in a black box over the top
; of the room, until the button (or a while)
Speech: jsr     CursorOff
        lda     sptr                ; count the lines
        sta     ptr2
        lda     sptr+1
        sta     ptr2+1
        ldy     #0
        ldx     #1
@c:     lda     (ptr2),y
        beq     @box
        cmp     #1
        bne     :+
        inx
:       iny
        bne     @c
@box:   stx     lines
        txa                         ; the box: rows 0 .. 12 lines + 4
        asl
        asl
        sta     t7
        asl
        clc
        adc     t7
        adc     #4
        sta     bh
        sta     t7
        lda     #0
        sta     bcol
        sta     brow
        lda     #40
        sta     bw
        jsr     ClearBlock
        lda     #3
        sta     trow
@line:  lda     #0
        sta     tcol
        jsr     Print
        ldy     #0
        lda     (sptr),y
        beq     @wait
        inc     sptr                ; past the line break
        bne     :+
        inc     sptr+1
:       lda     trow
        clc
        adc     #12
        sta     trow
        bne     @line
@wait:  lda     #1
        sta     talking
        jsr     WaitRelease
        lda     #0                  ; up to ~6 s, or the button
        sta     waitT
        lda     lines
        asl
        adc     #2
        sta     waitT+1
@w:     jsr     ReadKeys
        and     #KEY_FIRE | KEY_RET
        bne     @done
        lda     #4
        jsr     Wait
        dec     waitT
        bne     @w
        dec     waitT+1
        bne     @w
@done:  jsr     WaitRelease
        lda     #0
        sta     talking
        lda     #0                  ; the room again under the box
        sta     bcol
        sta     brow
        lda     #40
        sta     bw
        lda     t7
        sta     bh
        jsr     Restore
        jmp     RedrawHeroes

; --- the scripts (tools/compile.py: the op codes) ------------------------------------------------
RunScript:
        lda     #0
        sta     stopScr
        sta     callN
ScriptNext:
        lda     stopScr
        bne     @end
        jsr     Fetch
        cmp     #NUM_OPS
        bcs     @end
        asl
        tax
        lda     OpTable+1,x
        pha
        lda     OpTable,x
        pha
        rts                         ; to the op (its address - 1); it goes on at ScriptNext
@end:   rts

Fetch:  ldy     #0
        lda     (sp),y
        inc     sp
        bne     :+
        inc     sp+1
:       rts

Fetch2: jsr     Fetch               ; t0, t1 (and A = t1)
        sta     t0
        jsr     Fetch
        sta     t1
        rts

; each op returns with RTS to OpRet, which goes on
.macro OP name
        .word   name - 1
.endmacro

OpTable:
        OP      OpEnd               ; 0
        OP      OpSay               ; 1 SAY addr: the active hero says
        OP      OpSayC              ; 2 SAYC who addr: someone says
        OP      OpJmp               ; 3 JMP addr
        OP      OpJs                ; 4 JS flag addr: jump if the flag is set
        OP      OpJns               ; 5 JNS flag addr
        OP      OpSet               ; 6 SET flag
        OP      OpClr               ; 7 CLR flag
        OP      OpJhas              ; 8 JHAS item addr
        OP      OpJnhas             ; 9 JNHAS item addr
        OP      OpGive              ; 10 GIVE item
        OP      OpTake              ; 11 TAKE item
        OP      OpGoto              ; 12 GOTO room column (the script ends)
        OP      OpPatch             ; 13 PATCH addr: a picture piece into page 2 (and 1)
        OP      OpJhero             ; 14 JHERO h addr: jump if the active hero is h
        OP      OpJother            ; 15 JOTHER addr: jump if the other hero is here
        OP      OpSound             ; 16 SOUND n
        OP      OpWalk              ; 17 WALK column
        OP      OpFace              ; 18 FACE dir
        OP      OpHold              ; 19 HOLD flag: set, and cleared when this hero leaves
        OP      OpXfer              ; 20 XFER: obj1 to the other hero
        OP      OpWait              ; 21 WAIT n (x ~50 ms)
        OP      OpMoveOther         ; 22 MOVEOTHER room column: the other hero there
        OP      OpEndGame           ; 23 ENDGAME
        OP      OpCall              ; 24 CALL addr (a sub-script; returns at its END)
        OP      OpRedraw            ; 25 REDRAW: the room again (after PATCHes in page 2 only)
        OP      OpJrnd              ; 26 JRND mask addr: jump if (random AND mask) = 0
        OP      OpPatch2            ; 27 PATCH2 addr: into page 2 only
        OP      OpJholdOther        ; 28 JHOLDO flag addr: jump if the other hero (here) holds it
        OP      OpTune              ; 29 TUNE n
NUM_OPS     = 30

callSp:     .res    8               ; the CALL stack (4 levels)
callN:      .byte   0

OpEnd:  lda     callN               ; the end of a sub-script: back to its caller
        beq     @stop
        dec     callN
        lda     callN
        asl
        tax
        lda     callSp,x
        sta     sp
        lda     callSp+1,x
        sta     sp+1
        jmp     ScriptNext
@stop:  lda     #1
        sta     stopScr
        jmp     ScriptNext

OpCall: jsr     Fetch2
        ldx     callN
        txa
        asl
        tax
        lda     sp
        sta     callSp,x
        lda     sp+1
        sta     callSp+1,x
        inc     callN
        lda     t0
        sta     sp
        lda     t1
        sta     sp+1
        jmp     ScriptNext

OpSay:  jsr     Fetch2
        ldx     hero
        lda     HeroColor,x
        ldx     #0
        jmp     SayIt
OpSayC: jsr     Fetch
        tax
        lda     WhoColor,x
        pha
        lda     WhoPal,x
        pha
        jsr     Fetch2
        pla
        tax
        pla
SayIt:  sta     color
        stx     palBit
        lda     t0
        sta     sptr
        lda     t1
        sta     sptr+1
        jsr     Speech
        jmp     ScriptNext

OpJmp:  jsr     Fetch2
Jump:   lda     t0
        sta     sp
        lda     t1
        sta     sp+1
        jmp     ScriptNext

OpJs:   jsr     Fetch
        jsr     FlagTest
        pha
        jsr     Fetch2
        pla
        bne     Jump
        jmp     ScriptNext
OpJns:  jsr     Fetch
        jsr     FlagTest
        pha
        jsr     Fetch2
        pla
        beq     Jump
        jmp     ScriptNext

OpSet:  jsr     Fetch
        jsr     FlagSet
        jmp     ScriptNext
OpClr:  jsr     Fetch
        sta     t2
        jsr     FlagClr
        ldx     #1                  ; a hero holding it lets go
:       lda     heroHold,x
        cmp     t2
        bne     :+
        lda     #0
        sta     heroHold,x
:       dex
        bpl     :--
        jmp     ScriptNext

OpJhas: jsr     Fetch
        jsr     HasItem
        pha
        jsr     Fetch2
        pla
        bne     Jump
        jmp     ScriptNext
OpJnhas:
        jsr     Fetch
        jsr     HasItem
        pha
        jsr     Fetch2
        pla
        beq     Jump
        jmp     ScriptNext

OpGive: jsr     Fetch
        ldx     hero
        jsr     GiveTo
        jsr     DrawInventory
        jmp     ScriptNext
OpTake: jsr     Fetch
        ldx     hero
        jsr     TakeFrom
        jsr     DrawInventory
        jmp     ScriptNext

OpXfer: lda     obj1                ; obj1 from the active hero to the other one
        ldx     hero
        jsr     TakeFrom
        lda     hero
        eor     #1
        tax
        lda     obj1
        jsr     GiveTo
        jsr     DrawInventory
        jmp     ScriptNext

OpGoto: jsr     Fetch2
        jsr     OtherHere           ; the other hero follows, unless holding something
        beq     @alone
        ldx     other
        lda     heroHold,x
        bne     @alone
        lda     t0
        sta     heroRoom,x
        lda     t1                  ; beside: 4 columns towards the middle
        cmp     #19
        bcc     :+
        sbc     #4
        jmp     @o
:       adc     #4
@o:     sta     heroX,x
@alone: ldx     hero
        jsr     LeaveHolds
        ldx     hero
        lda     t0
        sta     heroRoom,x
        lda     t1
        sta     heroX,x
        lda     t0
        sta     pendRoom
        lda     #1
        sta     stopScr
        lda     #0
        sta     callN
        jsr     Door
        jmp     ScriptNext

OpMoveOther:
        jsr     Fetch2
        lda     hero
        eor     #1
        tax
        jsr     LeaveHolds
        lda     hero
        eor     #1
        tax
        lda     t0
        sta     heroRoom,x
        lda     t1
        sta     heroX,x
        jmp     ScriptNext

; X = a hero leaving: the flag it holds is let go
LeaveHolds:
        lda     heroHold,x
        beq     :+
        jsr     FlagClr
        lda     #0
        sta     heroHold,x
:       rts

OpHold: jsr     Fetch
        ldx     hero
        sta     heroHold,x
        jsr     FlagSet
        jmp     ScriptNext

OpJholdOther:
        jsr     Fetch
        sta     t2
        jsr     Fetch2
        jsr     OtherHere
        beq     @no
        ldx     other
        lda     heroHold,x
        cmp     t2
        bne     @no
        jmp     Jump
@no:    jmp     ScriptNext

OpPatch:
        jsr     Fetch2
        jsr     PatchPage2
        jsr     CursorOff
        lda     bcol                ; (the patch's place, kept: Restore moves brow, bh)
        sta     pcol
        clc
        adc     bw
        sta     pcol2
        lda     brow
        sta     prow
        clc
        adc     bh
        sta     prow2
        jsr     Restore
        jsr     OtherHere           ; the heroes it covers, drawn again
        beq     :+
        ldx     other
        jsr     Covered
        bcc     :+
        ldx     other
        jsr     DrawHero
:       ldx     hero
        jsr     Covered
        bcc     :+
        ldx     hero
        jsr     DrawHero
:       jmp     ScriptNext

; X = a hero: C = 1 if its rectangle meets pcol..pcol2 - 1, prow..prow2 - 1
Covered:
        lda     heroX,x             ; hero right (x + 3) > pcol and hero left < pcol2
        clc
        adc     #HERO_W
        cmp     pcol
        beq     @no
        bcc     @no
        lda     heroX,x
        cmp     pcol2
        bcs     @no
        lda     ROOM_FLOOR          ; rows: floor + 1 > prow and floor - 43 < prow2
        clc
        adc     #1
        cmp     prow
        beq     @no
        bcc     @no
        lda     ROOM_FLOOR
        sec
        sbc     #HERO_H - 1
        cmp     prow2
        bcs     @no
        sec
        rts
@no:    clc
        rts
OpPatch2:
        jsr     Fetch2
        jsr     PatchPage2
        jmp     ScriptNext

; the patch at t0/t1 (column, row, width, height, bytes) into page 2; bcol.. set
PatchPage2:
        lda     t0
        sta     ptr2
        lda     t1
        sta     ptr2+1
        ldy     #0
        lda     (ptr2),y
        sta     bcol
        iny
        lda     (ptr2),y
        sta     brow
        iny
        lda     (ptr2),y
        sta     bw
        iny
        lda     (ptr2),y
        sta     bh
        lda     ptr2                ; the bytes
        clc
        adc     #4
        sta     spr
        lda     ptr2+1
        adc     #0
        sta     spr+1
        lda     brow
        sta     hy
        lda     bh
        sta     t4
@row:   ldx     hy
        lda     LineLo,x
        clc
        adc     bcol
        sta     ptr
        lda     LineHi,x
        ora     #$80
        sta     ptr+1
        ldy     bw
        dey
:       lda     (spr),y
        sta     (ptr),y
        dey
        bpl     :-
        lda     spr
        clc
        adc     bw
        sta     spr
        bcc     :+
        inc     spr+1
:       inc     hy
        dec     t4
        bne     @row
        rts

OpRedraw:
        jsr     CursorOff
        jsr     ShowRoom
        jsr     RedrawHeroes
        jmp     ScriptNext

OpJhero:
        jsr     Fetch
        sta     t2
        jsr     Fetch2
        lda     hero
        cmp     t2
        bne     :+
        jmp     Jump
:       jmp     ScriptNext

OpJother:
        jsr     Fetch2
        jsr     OtherHere
        beq     :+
        jmp     Jump
:       jmp     ScriptNext

OpJrnd: jsr     Fetch
        sta     t2
        jsr     Fetch2
        jsr     Random
        and     t2
        bne     :+
        jmp     Jump
:       jmp     ScriptNext

OpSound:
        jsr     Fetch
        jsr     PlaySound
        jmp     ScriptNext

OpTune: jsr     Fetch
        jsr     PlayTuneN
        jmp     ScriptNext

OpWalk: jsr     Fetch
        jsr     WalkTo
        jmp     ScriptNext

OpFace: jsr     Fetch
        ldx     hero
        sta     heroFace,x
        jsr     RedrawHeroes
        jmp     ScriptNext

OpWait: jsr     Fetch
        sta     t2
:       lda     #38
        jsr     Wait
        dec     t2
        bne     :-
        jmp     ScriptNext

OpEndGame:
        jmp     Ending

; --- flags and items -----------------------------------------------------------------------------
; A = a flag: A = 0 or 1 (X, Y kept)
FlagTest:
        stx     t6
        sty     t5
        jsr     FlagBit
        and     gflags,x
        beq     :+
        lda     #1
:       ldx     t6
        ldy     t5
        rts

FlagSet:
        stx     t6
        jsr     FlagBit
        ora     gflags,x
        sta     gflags,x
        ldx     t6
        rts

FlagClr:
        stx     t6
        jsr     FlagBit
        eor     #$FF
        and     gflags,x
        sta     gflags,x
        ldx     t6
        rts

; A = a flag: X = its byte, A = its bit
FlagBit:
        pha
        lsr
        lsr
        lsr
        tax
        pla
        and     #7
        tay
        lda     Bits,y
        ldy     t5
        rts

Bits:   .byte   1, 2, 4, 8, 16, 32, 64, 128

; A = an item: A = 1 if the active hero has it
HasItem:
        sta     t2
        ldx     hero
        lda     invN,x
        sta     t3
        lda     #0
        jsr     InvIndex
        ldy     t3
        beq     @no
:       lda     inv,x
        cmp     t2
        beq     @yes
        inx
        dey
        bne     :-
@no:    lda     #0
        rts
@yes:   lda     #1
        rts

; A = an item, X = a hero: added (if not there)
GiveTo: sta     t2
        stx     t4                  ; (HasItem uses t2, t3)
        lda     hero
        pha
        stx     hero
        lda     t2
        jsr     HasItem
        bne     @out
        ldx     t4
        lda     invN,x
        cmp     #INV_MAX
        bcs     @out
        inc     invN,x
        jsr     InvIndex
        lda     t2
        sta     inv,x
@out:   pla
        sta     hero
        rts

; A = an item, X = a hero: removed
TakeFrom:
        sta     t2
        stx     t3
        lda     hero
        pha
        stx     hero
        lda     #0
        jsr     InvIndex
        ldx     t3
        ldy     invN,x
        beq     @out
        sty     t4
        lda     #0
        jsr     InvIndex
@f:     lda     inv,x
        cmp     t2
        beq     @rm
        inx
        dec     t4
        bne     @f
        beq     @out
@rm:    dec     t4                  ; the rest moves up
        beq     @last
        lda     inv+1,x
        sta     inv,x
        inx
        bne     @rm
@last:  ldx     t3
        dec     invN,x
        lda     invTop,x            ; the scroll stays in range
        beq     @out
        clc
        adc     #INV_SHOWN
        cmp     invN,x
        bcc     @out
        beq     @out
        dec     invTop,x
@out:   pla
        sta     hero
        rts

; --- keys, time, random numbers --------------------------------------------------------------------
ReadKeys:
        lda     keys
        sta     oldKeys
        lda     #0
        sta     keys
        ldx     #5
@k:     lda     KeyRow,x
        sta     KBOUT
        lda     KBIN
        lsr
        bcc     :+
        lda     KeyBit,x
        ora     keys
        sta     keys
:       dex
        bpl     @k
        lda     oldKeys
        eor     #$FF
        and     keys
        sta     newKeys
        lda     keys
        rts

KeyRow:     .byte   $40, $20, $08, $10, $04, $80    ; UP, DOWN, LEFT, RIGHT, SPACE, RETURN
KeyBit:     .byte   $01, $02, $04, $08, $10, $20

WaitRelease:
:       jsr     Random
        jsr     ReadKeys
        and     #KEY_FIRE | KEY_RET
        bne     :-
        rts

WaitButton:
        jsr     WaitRelease
:       jsr     Random
        jsr     ReadKeys
        lda     newKeys
        and     #KEY_FIRE | KEY_RET | KEY_ARROWS
        beq     :-
        jmp     WaitRelease

; A x ~1.3 ms
Wait:   tay
@o:     ldx     #0
@i:     dex
        bne     @i
        dey
        bne     @o
        rts

Random: lsr     rnd+1               ; 16-bit Galois LFSR; A = the low byte
        ror     rnd
        bcc     :+
        lda     rnd+1
        eor     #$B4
        sta     rnd+1
:       lda     rnd
        rts

; --- unpacking (tools/lz.py) ---------------------------------------------------------------------
; src set: unpack to the page at Y * 256
UnpackSrc:
        sty     dst+1
        lda     #0
        sta     dst
        ldy     #0
@group: lda     (src),y
        sta     flags
        jsr     @next
        lda     #8
        sta     count
@item:  lsr     flags
        bcs     @match
        lda     (src),y
        sta     (dst),y
        jsr     @next
        jsr     @out
        jmp     @done
@match: lda     (src),y             ; distance (low), then distance high << 4 | length - 3
        sta     mptr
        jsr     @next
        lda     (src),y
        jsr     @next
        pha
        lsr
        lsr
        lsr
        lsr
        sta     mptr+1
        ora     mptr
        bne     :+
        pla                         ; distance 0: the end
        rts
:       sec
        lda     dst
        sbc     mptr
        sta     mptr
        lda     dst+1
        sbc     mptr+1
        sta     mptr+1
        pla
        and     #$0F
        clc
        adc     #3
        tax
@copy:  lda     (mptr),y
        sta     (dst),y
        inc     mptr
        bne     :+
        inc     mptr+1
:       jsr     @out
        dex
        bne     @copy
@done:  dec     count
        bne     @item
        beq     @group
@next:  inc     src
        bne     :+
        inc     src+1
:       rts
@out:   inc     dst
        bne     :+
        inc     dst+1
:       rts

        .include "sound.s"
        .include "title.s"
        .include "tables.inc"
