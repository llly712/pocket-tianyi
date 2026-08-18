/*
 * Pocket Tianyi - T9 Pinyin Input Engine
 * Multi-tap input on piano keys: tap key to cycle through initials/finals/tones.
 */

#ifndef PINYIN_ENGINE_H
#define PINYIN_ENGINE_H

#include <Arduino.h>
#include "config.h"

// Pinyin input state machine
enum PinyinStage {
    STAGE_INITIAL = 0,   // selecting initial (声母)
    STAGE_FINAL,         // selecting final (韵母)
    STAGE_TONE,          // selecting tone (声调)
};

struct PinyinEngine {
    char     lyricBuf[LYRIC_BUF_MAX];  // accumulated pinyin string (e.g. "ni hao shi jie")
    int      bufLen;
    int      cursor;

    // Current syllable being composed
    char     curSyllable[16];
    int      sylLen;
    PinyinStage stage;

    // T9 multi-tap state
    int      tapGroup;    // which group (key) is being tapped
    int      tapCount;    // number of taps within timeout
    uint32_t tapTimer;    // last tap millis

    // Candidate display
    char     candidates[5][8];  // current group candidates
    int      candidateCount;
    int      selectedCandidate;

    bool     composing;   // currently composing a syllable
};

extern PinyinEngine pinyin;

void    pinyinInit();
void    pinyinTap(int keyIndex);       // handle key tap for T9 input
void    pinyinConfirm();               // confirm current selection
void    pinyinBackspace();             // delete last
void    pinyinClear();                 // clear buffer
void    pinyinNextStage();             // advance to next stage
void    pinyinPrevStage();             // go back to previous stage
void    pinyinConfirmSyllable();       // confirm syllable → add to buffer
void    pinyinConfirmSyllable();     // confirm syllable → add to buffer
bool    pinyinShouldPlay();         // returns true if user triggered PLAY
void    pinyinAckPlay();            // acknowledge play trigger
void    pinyinPlayRequest();        // called when G#3 black key is pressed
const char* pinyinGetBuffer();
const char* pinyinGetCandidates();

#endif
