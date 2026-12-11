; --- sound: the speaker clicks on every access to $C030 (after Quatro em Linha) -------------------

; Y half periods of A (each 9 x A + 11 cycles)
Tone:   sta     bper
@t:     lda     SPK
        ldx     bper
@d:     dex
        nop
        nop
        bne     @d
        dey
        bne     @t
        rts

; Y clicks at random intervals (A: the mask of the delay)
Noise:  sta     nmask
@l:     jsr     Random
        and     nmask
        tax
        inx
@d:     dex
        bne     @d
        lda     SPK
        dey
        bne     @l
        rts

Blip:   lda     #30
        ldy     #20
        jsr     Tone
        lda     #20
        ldy     #30
        jmp     Tone

; a footstep: a soft thud
Step:   lda     #$7F
        ldy     #4
        jmp     Noise

; a door: a creak, then a knock
Door:   lda     #120
        sta     t2
:       lda     t2
        ldy     #3
        jsr     Tone
        lda     t2
        sec
        sbc     #4
        sta     t2
        cmp     #40
        bcs     :-
        lda     #$FF
        ldy     #30
        jmp     Noise

; A = a sound: 0 blip, 1 step, 2 door, 3 pick up, 4 splash, 5 fire, 6 bell, 7 neigh
PlaySound:
        asl
        tax
        lda     SoundTab+1,x
        pha
        lda     SoundTab,x
        pha
        rts
SoundTab:
        .word   Blip - 1, Step - 1, Door - 1, PickUp - 1, Splash - 1, Fire - 1, Bell - 1
        .word   Neigh - 1

PickUp: lda     #40
        ldy     #12
        jsr     Tone
        lda     #28
        ldy     #18
        jmp     Tone

Splash: lda     #$3F
        ldy     #120
        jsr     Noise
        lda     #$7F
        ldy     #60
        jmp     Noise

Fire:   lda     #12
        sta     t2
:       lda     #$1F
        ldy     #20
        jsr     Noise
        lda     #3
        jsr     Wait
        dec     t2
        bne     :-
        rts

Bell:   lda     #3
        sta     t2
:       lda     #60
        ldy     #200
        jsr     Tone
        lda     #61
        ldy     #120
        jsr     Tone
        lda     #40
        jsr     Wait
        dec     t2
        bne     :-
        rts

Neigh:  lda     #20
        sta     t2
:       lda     t2
        clc
        adc     #20
        ldy     #8
        jsr     Tone
        lda     t2
        adc     #24
        ldy     #8
        jsr     Tone
        dec     t2
        bne     :-
        rts

; A = a note (tools/mksnd.py; 0 a rest), X = units of 1/30 s
PlayNote:
        stx     nlen
        tay
        beq     @rest
        lda     NoteP,y
        sta     bper
        lda     NoteT,y
        sta     ntog
@u:     ldy     ntog
@t:     lda     SPK
        ldx     bper
@d:     dex
        nop
        nop
        bne     @d
        dey
        bne     @t
        dec     nlen
        bne     @u
        rts
@rest:  ldy     #27                 ; ~1/30 s
@r1:    ldx     #0
@r2:    dex
        bne     @r2
        dey
        bne     @r1
        dec     nlen
        bne     @rest
        rts

; A = a tune (TuneLo/TuneHi): played until it ends or the button is pressed (only peeked at:
; the press stays new for the main loop, so a click during a tune is not lost)
PlayTuneN:
        tax
        lda     TuneLo,x
        sta     tptr
        lda     TuneHi,x
        sta     tptr+1
        lda     #2
        sta     tabort
        jmp     PlayTune

; Z clear if SPACE or RETURN is down (keys/oldKeys untouched)
PeekFire:
        lda     #$04                ; SPACE's row
        sta     KBOUT
        lda     KBIN
        and     #1
        bne     :+
        lda     #$80                ; RETURN's row
        sta     KBOUT
        lda     KBIN
        and     #1
:       rts

; the tune at tptr: pairs (note, units), (0, 0) ends; with tabort set, the button stops it (C = 1)
PlayTune:
        ldy     #0
@n:     sty     tidx
        lda     tabort
        beq     :+
        cmp     #2
        beq     @peek
        jsr     ReadKeys
        lda     newKeys
        and     #KEY_FIRE | KEY_RET
        bne     @key
        ldy     tidx
        jmp     :+
@peek:  jsr     PeekFire
        bne     @key
        ldy     tidx
:       lda     (tptr),y
        sta     t2
        iny
        lda     (tptr),y
        beq     @end
        tax
        iny
        sty     tidx
        lda     t2
        jsr     PlayNote
        ldy     tidx
        jmp     @n
@end:   clc
        rts
@key:   sec
        rts

tabort: .byte   0

        .include "snd.inc"
