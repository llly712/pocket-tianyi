/*
 * Pocket Tianyi - Phoneme Database
 * Reads pre-computed phoneme data from LittleFS.
 * Includes full Mandarin pinyin lookup table.
 */

#ifndef PHONEME_DB_H
#define PHONEME_DB_H

#include <Arduino.h>
#include <FS.h>
#include <LittleFS.h>
#include <SD.h>

#define PHONEME_MAGIC       0x50484E4D  // "PHNM"

// Storage source
enum StorageSource {
    STORAGE_LITTLEFS = 0,   // Internal flash
    STORAGE_SD,             // TF card (preferred if available)
};

struct PhonemeHeader {
    uint32_t magic;
    uint32_t sampleCount;
    uint32_t sourceFreq;    // *100, e.g. 26200 = 262.00 Hz
    uint32_t markCount;
};

struct Phoneme {
    PhonemeHeader header;
    const int16_t *pcmData;
    const uint32_t *pitchMarks;
    uint8_t *ownedBuf;     // malloc'd buffer, if loaded from FS
    File    sdFile;        // open file handle (for SD streaming)
    bool    fromSD;        // true if loaded from SD card
};

struct ChineseSyllable {
    int initialIdx;  // -1 = none (zero initial)
    int finalIdx;    // index into finals table
    int tone;        // 1-4, 0=neutral
};

// Initials (声母) - indices
enum {
    INIT_NONE = -1,
    INIT_B = 0, INIT_P, INIT_M, INIT_F,
    INIT_D, INIT_T, INIT_N, INIT_L,
    INIT_G, INIT_K, INIT_H,
    INIT_J, INIT_Q, INIT_X,
    INIT_ZH, INIT_CH, INIT_SH, INIT_R,
    INIT_Z, INIT_C, INIT_S,
    INIT_W, INIT_Y,
    INIT_COUNT
};

// Finals (韵母) - indices
enum {
    FINAL_A = 0, FINAL_O, FINAL_E, FINAL_I, FINAL_U, FINAL_V,
    FINAL_AI, FINAL_EI, FINAL_AO, FINAL_OU,
    FINAL_AN, FINAL_EN, FINAL_ANG, FINAL_ENG, FINAL_ONG, FINAL_ER,
    FINAL_IA, FINAL_IE, FINAL_IAO, FINAL_IU,
    FINAL_IAN, FINAL_IN, FINAL_IANG, FINAL_ING, FINAL_IONG,
    FINAL_UA, FINAL_UO, FINAL_UAI, FINAL_UI,
    FINAL_UAN, FINAL_UN, FINAL_UANG,
    FINAL_UE, FINAL_VN,
    FINAL_COUNT
};

extern const char *initialNames[];
extern const char *finalNames[];

bool  phonemeInit();
bool  phonemeLoad(int finalIdx, int tone, Phoneme &out);
void  phonemeFree(Phoneme &ph);
bool  phonemeLookup(const char *pinyin, ChineseSyllable &out);
const char* getInitialName(int idx);
const char* getFinalName(int idx);

#endif
