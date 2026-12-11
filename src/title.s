; --- the title and the ending -------------------------------------------------------------------

; the whole page 2 to page 1
ShowPage2:
        lda     #0
        sta     bcol
        sta     brow
        lda     #40
        sta     bw
        lda     #192
        sta     bh
        jmp     Restore

; the title: its picture and its tune, until the button (or an arrow)
Title:  lda     #<TitleLz
        sta     src
        lda     #>TitleLz
        sta     src+1
        ldy     #$A0
        jsr     UnpackSrc
        jsr     ShowPage2
        jsr     WaitRelease
@loop:  lda     #<TuneTitle
        sta     tptr
        lda     #>TuneTitle
        sta     tptr+1
        lda     #1
        sta     tabort
        jsr     PlayTune
        bcs     @go
        ldx     #0                  ; a pause, watching the keys
@p:     stx     t7
        jsr     Random
        jsr     ReadKeys
        lda     newKeys
        and     #KEY_FIRE | KEY_RET
        bne     @go
        lda     #10
        jsr     Wait
        ldx     t7
        inx
        bne     @p
        beq     @loop
@go:    jsr     WaitRelease
        jmp     ClearScreen

; the ending: its picture, its tune, then the title again
Ending: ldx     #$FF
        txs
        jsr     CursorOff
        lda     #<EndLz
        sta     src
        lda     #>EndLz
        sta     src+1
        ldy     #$A0
        jsr     UnpackSrc
        jsr     ShowPage2
        lda     #3                  ; TuneEnd
        jsr     PlayTuneN
        jsr     WaitButton
        jmp     Start
