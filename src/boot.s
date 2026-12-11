; A Fazenda do Saci: the disk's boot loader, and the disk reader the game keeps calling.
; (After the boot loader of the Kung Fu Master port, src/boot.s there.)
;
; The disk interface's boot ROM (CALL 49408) reads physical sectors 0-3 of track 0 to
; $0800-$0BFF and jumps to $0801: this code copies itself to $0400-$07FF and stays there. The
; disk from track 1 on is a row of pages, one a sector: page index = (track - 1) * 16 + the
; physical sector. At boot it reads the parts listed in build/bootparts.inc (tools/mkdsk.py:
; page index, pages, destination page) and jumps to START with the RAM under the ROM selected.
;
; LoadPages ($0430, JSR): reads lpCount pages from page index lpFirst (2 bytes) to page lpDest
; and up; the motor on while it reads. Keeps $0200-$03FF (tables) and $EE-$FE (zero page).

PHASE_OFF   = $C090         ; + phase * 2 (+ 1: on)
MOTOR_OFF   = $C098
MOTOR_ON    = $C099
DATA        = $C09C         ; the read latch (Q6 off, Q7 off)
COLOUR      = $C050
RAMSEL      = $C05B         ; the RAM under the ROM ($C100-$C1FF stays the interface's ROM)

DecTable    = $0200         ; nibble -> 6-bit value (256 bytes)
Aux         = $0300         ; a sector's 86 low-bit values
Done        = $0360         ; the sectors read on this track (16)

dst         = $F0           ; 2 bytes: where the sector goes
track       = $F2
ht          = $F3           ; the head: half tracks
target      = $F4
left        = $F5           ; sectors still to read on this track
chk         = $F6
tmp         = $F7
sector      = $F8
lpFirst     = $F9           ; 2 bytes: LoadPages' first page index
lpCount     = $FB           ; pages (1-255)
lpDest      = $FC           ; the first destination page
lpLast      = $FD           ; 2 bytes: the last page index + 1
cur         = $EE           ; 2 bytes: the first page index still to read

        .org    $0400

        .byte   4                   ; the sectors the boot ROM reads (0 to 3)

; at $0801 (the boot ROM jumps here): copies the 4 pages to $0400 and goes on there
        ldy     #0
@copy:  lda     $0800,y
        sta     $0400,y
        lda     $0900,y
        sta     $0500,y
        lda     $0A00,y
        sta     $0600,y
        lda     $0B00,y
        sta     $0700,y
        iny
        bne     @copy
        jmp     Boot

        .res    $0430 - *
; --- the entry the game calls ------------------------------------------------------------------
        jmp     LoadPages

Boot:   sei
        cld
        sta     COLOUR
        sta     RAMSEL
        ldx     #63                 ; the decoding table
@dec:   ldy     WriteTable,x
        txa
        sta     DecTable,y
        dex
        bpl     @dec
        lda     #0                  ; the boot ROM left the head on track 0
        sta     ht
        ldx     #0
@part:  lda     BootParts,x
        sta     lpFirst
        lda     BootParts+1,x
        sta     lpFirst+1
        lda     BootParts+2,x
        beq     @go
        sta     lpCount
        lda     BootParts+3,x
        sta     lpDest
        txa
        pha
        jsr     LoadPages
        pla
        clc
        adc     #4
        tax
        bne     @part
@go:    jmp     START

BootParts:
        .include "bootparts.inc"    ; (index low, high, pages, destination page)...; 0, 0, 0

; --- LoadPages ------------------------------------------------------------------------------
LoadPages:
        lda     MOTOR_ON
        lda     lpFirst             ; lpLast = lpFirst + lpCount
        clc
        adc     lpCount
        sta     lpLast
        lda     lpFirst+1
        adc     #0
        sta     lpLast+1
        lda     lpFirst
        sta     cur
        lda     lpFirst+1
        sta     cur+1
@track: lda     cur+1               ; the track of cur: index / 16 + 1
        sta     tmp
        lda     cur
        lsr     tmp
        ror
        lsr     tmp
        ror
        lsr     tmp
        ror
        lsr     tmp
        ror
        clc
        adc     #1
        sta     track
        asl
        jsr     Seek
        ldx     #15                 ; the sectors wanted on this track
@mk:    txa                         ; Done[s] = 0 if wanted, else 1
        jsr     Wanted
        sta     Done,x
        dex
        bpl     @mk
        lda     #0
        sta     left
        ldx     #15
@cnt:   lda     Done,x
        bne     :+
        inc     left
:       dex
        bpl     @cnt
@sector:
        jsr     ReadAddress
        bcs     @sector
        ldx     sector
        lda     Done,x
        bne     @sector
        txa                         ; the destination: lpDest + (this page - the first index)
        jsr     PageOf              ; the page index's low byte (the offset fits in 8 bits)
        sec
        sbc     lpFirst
        clc
        adc     lpDest
        sta     dst+1
        lda     #0
        sta     dst
        jsr     ReadData
        bcs     @sector             ; a bad checksum: again
        ldx     sector
        lda     #1
        sta     Done,x
        dec     left
        bne     @sector
        ; this track is done: the next track's first page, if any left
        lda     #0                  ; cur = track * 16 (the next track's first index)
        sta     cur+1
        lda     track
        asl
        rol     cur+1
        asl
        rol     cur+1
        asl
        rol     cur+1
        asl
        rol     cur+1
        sta     cur
        cmp     lpLast              ; cur < lpLast: more
        lda     cur+1
        sbc     lpLast+1
        bcc     @track
        lda     MOTOR_OFF
        rts

; the page index (low byte) of sector A on this track: (track - 1) * 16 + A
PageOf: sta     tmp
        lda     track
        sec
        sbc     #1
        asl
        asl
        asl
        asl
        ora     tmp
        rts

; A = a sector of this track: 0 if its page is in [lpFirst, lpLast), else 1 (X kept)
Wanted: jsr     PageOf              ; the 16-bit index: (track - 1) * 16 + s
        sta     tmp
        lda     track
        sec
        sbc     #1
        lsr
        lsr
        lsr
        lsr
        sta     target              ; (the high byte; target is free here)
        lda     tmp                 ; index >= lpFirst?
        cmp     lpFirst
        lda     target
        sbc     lpFirst+1
        bcc     @no
        lda     tmp                 ; index < lpLast?
        cmp     lpLast
        lda     target
        sbc     lpLast+1
        bcs     @no
        lda     #0
        rts
@no:    lda     #1
        rts

; --- Seek: A = the half track to go to, one phase at a time (about 13 ms each)
Seek:   sta     target
@step:  lda     ht
        cmp     target
        beq     @there
        bcc     @up
        dec     ht
        bcs     @move
@up:    inc     ht
@move:  lda     ht                  ; the new half track's phase on
        and     #3
        asl
        tay
        lda     PHASE_OFF+1,y
        jsr     Wait
        lda     ht                  ; the others off
        and     #3
        sta     tmp
        ldx     #3
@off:   cpx     tmp
        beq     :+
        txa
        asl
        tay
        lda     PHASE_OFF,y
:       dex
        bpl     @off
        jmp     @step
@there: jsr     Wait                ; settling
        rts

Wait:   ldx     #10
@outer: ldy     #0
@inner: dey
        bne     @inner
        dex
        bne     @outer
        rts

; --- ReadAddress: the next address field on this track: sector (C = 0), or C = 1 (another
; track, or a bad checksum)
ReadAddress:
@sync:  lda     DATA
        bpl     @sync
@d5:    cmp     #$D5
        bne     @sync
:       lda     DATA
        bpl     :-
        cmp     #$AA
        bne     @d5
:       lda     DATA
        bpl     :-
        cmp     #$96
        bne     @d5
        ldy     #4                  ; volume, track, sector, checksum (4-and-4)
        lda     #0
        sta     chk
@field: jsr     Read44
        sta     Fields-1,y
        eor     chk
        sta     chk
        dey
        bne     @field
        lda     chk                 ; the four together: 0
        bne     @bad
        lda     Fields+2            ; the track
        cmp     track
        bne     @bad
        lda     Fields+1            ; the sector
        sta     sector
        clc
        rts
@bad:   sec
        rts

Read44: lda     DATA
        bpl     Read44
        sec
        rol
        sta     tmp
:       lda     DATA
        bpl     :-
        and     tmp
        rts

Fields: .res    4                   ; checksum, sector, track, volume

; --- ReadData: the data field to (dst): C = 1 if bad
ReadData:
        ldy     #32                 ; the data field's prologue, right after
@sync:  dey
        beq     @bad
:       lda     DATA
        bpl     :-
@d5:    cmp     #$D5
        bne     @sync
:       lda     DATA
        bpl     :-
        cmp     #$AA
        bne     @d5
:       lda     DATA
        bpl     :-
        cmp     #$AD
        bne     @d5
        lda     #0
        sta     chk
        ldy     #0
@aux:   lda     DATA                ; 86 low-bit values, then 256 of the high 6 bits; each
        bpl     @aux                ; nibble is the value XOR the one before
        tax
        lda     chk
        eor     DecTable,x
        sta     chk
        sta     Aux,y
        iny
        cpy     #86
        bne     @aux
        ldy     #0
@high:  lda     DATA
        bpl     @high
        tax
        lda     chk
        eor     DecTable,x
        sta     chk
        sta     (dst),y
        iny
        bne     @high
:       lda     DATA                ; the checksum
        bpl     :-
        tax
        lda     chk
        eor     DecTable,x
        bne     @bad
        ldx     #0                  ; the bytes: the high 6 bits, then the low 2 (kept swapped:
@byte:  lda     (dst),y             ; bit 1, then bit 0), 86 values apart
        lsr     Aux,x
        rol
        lsr     Aux,x
        rol
        sta     (dst),y
        inx
        cpx     #86
        bne     :+
        ldx     #0
:       iny
        bne     @byte
        clc
        rts
@bad:   sec
        rts

WriteTable:
        .byte   $96, $97, $9A, $9B, $9D, $9E, $9F, $A6, $A7, $AB, $AC, $AD, $AE, $AF, $B2, $B3
        .byte   $B4, $B5, $B6, $B7, $B9, $BA, $BB, $BC, $BD, $BE, $BF, $CB, $CD, $CE, $CF, $D3
        .byte   $D6, $D7, $D9, $DA, $DB, $DC, $DD, $DE, $DF, $E5, $E6, $E7, $E9, $EA, $EB, $EC
        .byte   $ED, $EE, $EF, $F2, $F3, $F4, $F5, $F6, $F7, $F9, $FA, $FB, $FC, $FD, $FE, $FF

        .assert * <= $0800, error, "the boot loader is over 4 sectors"
