/*
 * Pocket Tianyi - T9 Pinyin Input Engine
 * Multi-tap on piano keys to compose Chinese syllables.
 *
 * Key mapping (per octave, 7 white keys):
 *   Key 0 (C):  INITIAL group 0 (bpmf)  / FINAL group 0 (a,ai,ao,an,ang)
 *   Key 1 (D):  INITIAL group 1 (dtnl)  / FINAL group 1 (o,ou,ong)
 *   Key 2 (E):  INITIAL group 2 (gkh)   / FINAL group 2 (e,ei,en,eng,er)
 *   Key 3 (F):  INITIAL group 3 (jqx)   / FINAL group 3 (i,ia,ie,iu,in,ing)
 *   Key 4 (G):  INITIAL group 4 (zh,ch,sh,r) / FINAL group 4 (u,ua,uo,ui,un)
 *   Key 5 (A):  INITIAL group 5 (zcs)   / FINAL group 5 (v,ve,ue,vn)
 *   Key 6 (B):  INITIAL group 6 (wy)    / FINAL group 6 (ian,iang,iong)
 *
 * Tone selection: tap same key 1-4 times = tone 1-4, 5 times = neutral
 */

#include "pinyin_engine.h"
#include <string.h>

// ── T9 group data ──
// Initial groups (声母组), 7 groups, each with candidates
static const char *initials[7] = {
    "bpmf",     // C: b p m f
    "dtnl",     // D: d t n l
    "gkh",      // E: g k h
    "jqx",      // F: j q x
    "zhchshr",  // G: zh ch sh r
    "zcs",      // A: z c s
    "wy",       // B: w y
};

// Final groups (韵母组)
static const char *finals[7] = {
    "a ai ao an ang",       // C
    "o ou ong",             // D
    "e ei en eng er",       // E
    "i ia ie iu in ing",    // F
    "u ua uo ui un",        // G
    "v ve vn",              // A (v = ü)
    "ian iang iong",        // B
};

PinyinEngine pinyin;

void pinyinInit() {
    memset(&pinyin, 0, sizeof(pinyin));
}

// Get candidates for current stage + group
static int getCandidates(int groupIdx, char dest[5][8]) {
    if (groupIdx < 0 || groupIdx >= 7) return 0;

    const char *src = NULL;
    if (pinyin.stage == STAGE_INITIAL) {
        src = initials[groupIdx];
    } else if (pinyin.stage == STAGE_FINAL) {
        src = finals[groupIdx];
    }

    if (!src) return 0;

    int count = 0;
    const char *p = src;
    const char *end = src + strlen(src);

    while (p < end && count < 5) {
        // Skip spaces
        while (p < end && *p == ' ') p++;
        if (p >= end) break;

        const char *start = p;
        while (p < end && *p != ' ') p++;
        int len = p - start;
        if (len > 7) len = 7;
        if (len > 0) {
            memcpy(dest[count], start, len);
            dest[count][len] = '\0';
            count++;
        }
    }
    return count;
}

void pinyinTap(int keyIndex) {
    int group = keyIndex % 7;
    if (group < 0) group = 0;
    if (group > 6) group = 6;

    uint32_t now = millis();

    if (pinyin.stage == STAGE_TONE) {
        // Tone stage: tap count = tone (1-4), 5+ = neutral
        if (now - pinyin.tapTimer < TAP_TIMEOUT_MS && group == pinyin.tapGroup) {
            pinyin.tapCount++;
        } else {
            pinyin.tapGroup = group;
            pinyin.tapCount = 1;
        }
        pinyin.tapTimer = now;

        if (pinyin.tapCount > 5) pinyin.tapCount = 1; // wrap

        // Show candidates
        if (pinyin.sylLen < (int)sizeof(pinyin.curSyllable) - 2) {
            int tone = pinyin.tapCount;
            if (tone > 4) tone = 0;
            snprintf(pinyin.candidates[0], 8, "%s%d", pinyin.curSyllable, tone);
            pinyin.candidateCount = 1;
            pinyin.selectedCandidate = 0;
        }
        return;
    }

    // Initial/Final: T9 multi-tap within same group = cycle
    if (group == pinyin.tapGroup && now - pinyin.tapTimer < TAP_TIMEOUT_MS) {
        pinyin.tapCount++;
    } else {
        pinyin.tapGroup = group;
        pinyin.tapCount = 1;
    }
    pinyin.tapTimer = now;

    // Get candidates
    char cands[5][8];
    int count = getCandidates(group, cands);
    if (count == 0) return;

    pinyin.candidateCount = count;
    for (int i = 0; i < count; i++) {
        strcpy(pinyin.candidates[i], cands[i]);
    }
    pinyin.selectedCandidate = (pinyin.tapCount - 1) % count;
}

void pinyinConfirm() {
    if (pinyin.candidateCount == 0) return;

    const char *sel = pinyin.candidates[pinyin.selectedCandidate];
    if (pinyin.stage == STAGE_INITIAL) {
        strcpy(pinyin.curSyllable, sel);
        pinyin.sylLen = strlen(pinyin.curSyllable);
        pinyin.stage = STAGE_FINAL;
        pinyin.tapCount = 0;
        pinyin.tapTimer = 0;
    } else if (pinyin.stage == STAGE_FINAL) {
        // Append final to initial
        if (pinyin.sylLen + strlen(sel) < (int)sizeof(pinyin.curSyllable)) {
            strcat(pinyin.curSyllable, sel);
            pinyin.sylLen = strlen(pinyin.curSyllable);
        }
        pinyin.stage = STAGE_TONE;
        pinyin.tapCount = 0;
        pinyin.tapTimer = 0;
    } else {
        pinyinConfirmSyllable();
    }
}

void pinyinNextStage() {
    if (pinyin.stage == STAGE_INITIAL) {
        // Confirm current initial first
        if (pinyin.candidateCount > 0) pinyinConfirm();
    } else if (pinyin.stage == STAGE_FINAL) {
        if (pinyin.candidateCount > 0) pinyinConfirm();
    } else {
        pinyinConfirmSyllable();
    }
}

void pinyinPrevStage() {
    if (pinyin.stage == STAGE_FINAL) {
        pinyin.stage = STAGE_INITIAL;
        pinyin.tapCount = 0;
        pinyin.curSyllable[0] = '\0';
        pinyin.sylLen = 0;
    } else if (pinyin.stage == STAGE_TONE) {
        pinyin.stage = STAGE_FINAL;
        pinyin.tapCount = 0;
    }
}

void pinyinConfirmSyllable() {
    // Get the composed syllable with tone
    char syl[16] = {0};
    if (pinyin.stage == STAGE_TONE && pinyin.candidateCount > 0) {
        // Use tone candidate
        const char *sel = pinyin.candidates[pinyin.selectedCandidate];
        // Parse tone from end
        int len = strlen(sel);
        if (len > 0 && sel[len-1] >= '1' && sel[len-1] <= '5') {
            // Just add the syllable without number
            strncpy(syl, sel, len - 1);
        } else {
            strcpy(syl, sel);
        }
    } else {
        // Just use curSyllable without tone
        strcpy(syl, pinyin.curSyllable);
    }

    if (strlen(syl) > 0) {
        // Replace special chars for lookup
        char clean[16];
        strcpy(clean, syl);
        // Replace 'v' with nothing in lookup (or handle ju/qu/xu)
        // Actually keep as-is, phonemeLookup handles it

        if (pinyin.bufLen + strlen(syl) + 1 < LYRIC_BUF_MAX) {
            if (pinyin.bufLen > 0) {
                pinyin.lyricBuf[pinyin.bufLen] = ' ';
                pinyin.bufLen++;
            }
            strcpy(pinyin.lyricBuf + pinyin.bufLen, syl);
            pinyin.bufLen += strlen(syl);
        }
    }

    // Reset for next syllable
    pinyin.curSyllable[0] = '\0';
    pinyin.sylLen = 0;
    pinyin.stage = STAGE_INITIAL;
    pinyin.tapCount = 0;
    pinyin.tapTimer = 0;
    pinyin.candidateCount = 0;
}

static bool s_playRequested = false;

bool pinyinShouldPlay() {
    if (s_playRequested) return true;
    return false;
}

void pinyinAckPlay() {
    s_playRequested = false;
}

void pinyinPlayRequest() {
    // First confirm current syllable if composing
    if (pinyin.curSyllable[0]) {
        pinyinConfirmSyllable();
    }
    s_playRequested = true;
}

void pinyinBackspace() {
    if (pinyin.curSyllable[0]) {
        // Clear current composing
        pinyin.curSyllable[0] = '\0';
        pinyin.sylLen = 0;
        pinyin.stage = STAGE_INITIAL;
        pinyin.tapCount = 0;
        pinyin.candidateCount = 0;
    } else if (pinyin.bufLen > 0) {
        // Delete last syllable from buffer
        while (pinyin.bufLen > 0 && pinyin.lyricBuf[pinyin.bufLen - 1] != ' ') {
            pinyin.bufLen--;
            pinyin.lyricBuf[pinyin.bufLen] = '\0';
        }
        if (pinyin.bufLen > 0) {
            pinyin.bufLen--;  // delete the space
            pinyin.lyricBuf[pinyin.bufLen] = '\0';
        }
    }
}

void pinyinClear() {
    pinyin.bufLen = 0;
    pinyin.lyricBuf[0] = '\0';
    pinyin.curSyllable[0] = '\0';
    pinyin.sylLen = 0;
    pinyin.stage = STAGE_INITIAL;
    pinyin.tapCount = 0;
}

const char* pinyinGetBuffer() {
    return pinyin.lyricBuf;
}

const char* pinyinGetCandidates() {
    static char buf[64];
    buf[0] = '\0';
    for (int i = 0; i < pinyin.candidateCount; i++) {
        if (i > 0) strcat(buf, " ");
        strcat(buf, pinyin.candidates[i]);
    }
    return buf;
}
