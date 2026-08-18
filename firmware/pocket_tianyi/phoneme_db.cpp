/*
 * Pocket Tianyi - Phoneme Database Implementation
 * SD card (TF) primary, LittleFS internal flash fallback.
 * Full pinyin-to-syllable lookup table.
 */

#include "phoneme_db.h"
#include "config.h"
#include <SPI.h>

// Phoneme name tables
const char *initialNames[] = {
    "b", "p", "m", "f", "d", "t", "n", "l",
    "g", "k", "h", "j", "q", "x",
    "zh", "ch", "sh", "r", "z", "c", "s", "w", "y"
};

const char *finalNames[] = {
    "a", "o", "e", "i", "u", "v",
    "ai", "ei", "ao", "ou",
    "an", "en", "ang", "eng", "ong", "er",
    "ia", "ie", "iao", "iu",
    "ian", "in", "iang", "ing", "iong",
    "ua", "uo", "uai", "ui",
    "uan", "un", "uang",
    "ue", "vn"
};

// Internal pinyin map
struct {
    const char *py;
    int8_t initial;
    int8_t final;
} static pinyinTable[] = {
    {"a",INIT_NONE,FINAL_A},{"ai",INIT_NONE,FINAL_AI},{"ao",INIT_NONE,FINAL_AO},
    {"an",INIT_NONE,FINAL_AN},{"ang",INIT_NONE,FINAL_ANG},
    {"o",INIT_NONE,FINAL_O},{"ou",INIT_NONE,FINAL_OU},
    {"e",INIT_NONE,FINAL_E},{"ei",INIT_NONE,FINAL_EI},{"en",INIT_NONE,FINAL_EN},
    {"eng",INIT_NONE,FINAL_ENG},{"er",INIT_NONE,FINAL_ER},
    {"yi",INIT_NONE,FINAL_I},{"i",INIT_NONE,FINAL_I},
    {"ya",INIT_NONE,FINAL_IA},{"ia",INIT_NONE,FINAL_IA},
    {"ye",INIT_NONE,FINAL_IE},{"ie",INIT_NONE,FINAL_IE},
    {"yao",INIT_NONE,FINAL_IAO},{"iao",INIT_NONE,FINAL_IAO},
    {"you",INIT_NONE,FINAL_IU},{"iu",INIT_NONE,FINAL_IU},
    {"yan",INIT_NONE,FINAL_IAN},{"ian",INIT_NONE,FINAL_IAN},
    {"yin",INIT_NONE,FINAL_IN},{"in",INIT_NONE,FINAL_IN},
    {"yang",INIT_NONE,FINAL_IANG},{"iang",INIT_NONE,FINAL_IANG},
    {"ying",INIT_NONE,FINAL_ING},{"ing",INIT_NONE,FINAL_ING},
    {"yong",INIT_NONE,FINAL_IONG},{"iong",INIT_NONE,FINAL_IONG},
    {"wu",INIT_NONE,FINAL_U},{"u",INIT_NONE,FINAL_U},
    {"wa",INIT_NONE,FINAL_UA},{"ua",INIT_NONE,FINAL_UA},
    {"wo",INIT_NONE,FINAL_UO},{"uo",INIT_NONE,FINAL_UO},
    {"wai",INIT_NONE,FINAL_UAI},{"uai",INIT_NONE,FINAL_UAI},
    {"wei",INIT_NONE,FINAL_UI},{"ui",INIT_NONE,FINAL_UI},
    {"wan",INIT_NONE,FINAL_UAN},{"uan",INIT_NONE,FINAL_UAN},
    {"wen",INIT_NONE,FINAL_UN},{"un",INIT_NONE,FINAL_UN},
    {"wang",INIT_NONE,FINAL_UANG},{"uang",INIT_NONE,FINAL_UANG},
    {"weng",INIT_NONE,FINAL_UE},{"ueng",INIT_NONE,FINAL_UE},
    {"yu",INIT_NONE,FINAL_V},{"v",INIT_NONE,FINAL_V},
    {"yue",INIT_NONE,FINAL_UE},{"ve",INIT_NONE,FINAL_UE},
    {"yun",INIT_NONE,FINAL_VN},{"vn",INIT_NONE,FINAL_VN},
    // B/P/M/F
    {"ba",INIT_B,FINAL_A},{"bo",INIT_B,FINAL_O},{"bai",INIT_B,FINAL_AI},
    {"bei",INIT_B,FINAL_EI},{"bao",INIT_B,FINAL_AO},{"ban",INIT_B,FINAL_AN},
    {"ben",INIT_B,FINAL_EN},{"bang",INIT_B,FINAL_ANG},{"beng",INIT_B,FINAL_ENG},
    {"bi",INIT_B,FINAL_I},{"biao",INIT_B,FINAL_IAO},{"bian",INIT_B,FINAL_IAN},
    {"bin",INIT_B,FINAL_IN},{"bing",INIT_B,FINAL_ING},{"bu",INIT_B,FINAL_U},
    {"pa",INIT_P,FINAL_A},{"po",INIT_P,FINAL_O},{"pai",INIT_P,FINAL_AI},
    {"pei",INIT_P,FINAL_EI},{"pao",INIT_P,FINAL_AO},{"pou",INIT_P,FINAL_OU},
    {"pan",INIT_P,FINAL_AN},{"pen",INIT_P,FINAL_EN},{"pang",INIT_P,FINAL_ANG},
    {"peng",INIT_P,FINAL_ENG},{"pi",INIT_P,FINAL_I},{"piao",INIT_P,FINAL_IAO},
    {"pian",INIT_P,FINAL_IAN},{"pin",INIT_P,FINAL_IN},{"ping",INIT_P,FINAL_ING},{"pu",INIT_P,FINAL_U},
    {"ma",INIT_M,FINAL_A},{"mo",INIT_M,FINAL_O},{"me",INIT_M,FINAL_E},
    {"mai",INIT_M,FINAL_AI},{"mei",INIT_M,FINAL_EI},{"mao",INIT_M,FINAL_AO},
    {"mou",INIT_M,FINAL_OU},{"man",INIT_M,FINAL_AN},{"men",INIT_M,FINAL_EN},
    {"mang",INIT_M,FINAL_ANG},{"meng",INIT_M,FINAL_ENG},{"mi",INIT_M,FINAL_I},
    {"miao",INIT_M,FINAL_IAO},{"miu",INIT_M,FINAL_IU},{"mian",INIT_M,FINAL_IAN},
    {"min",INIT_M,FINAL_IN},{"ming",INIT_M,FINAL_ING},{"mu",INIT_M,FINAL_U},
    {"fa",INIT_F,FINAL_A},{"fo",INIT_F,FINAL_O},{"fei",INIT_F,FINAL_EI},
    {"fou",INIT_F,FINAL_OU},{"fan",INIT_F,FINAL_AN},{"fen",INIT_F,FINAL_EN},
    {"fang",INIT_F,FINAL_ANG},{"feng",INIT_F,FINAL_ENG},{"fu",INIT_F,FINAL_U},
    // D/T/N/L
    {"da",INIT_D,FINAL_A},{"de",INIT_D,FINAL_E},{"di",INIT_D,FINAL_I},{"du",INIT_D,FINAL_U},
    {"ta",INIT_T,FINAL_A},{"te",INIT_T,FINAL_E},{"ti",INIT_T,FINAL_I},{"tu",INIT_T,FINAL_U},
    {"na",INIT_N,FINAL_A},{"ne",INIT_N,FINAL_E},{"ni",INIT_N,FINAL_I},{"nu",INIT_N,FINAL_U},
    {"nv",INIT_N,FINAL_V},{"nve",INIT_N,FINAL_UE},
    {"la",INIT_L,FINAL_A},{"le",INIT_L,FINAL_E},{"li",INIT_L,FINAL_I},{"lu",INIT_L,FINAL_U},
    {"lv",INIT_L,FINAL_V},{"lve",INIT_L,FINAL_UE},
    // G/K/H
    {"ga",INIT_G,FINAL_A},{"ge",INIT_G,FINAL_E},{"gu",INIT_G,FINAL_U},
    {"ka",INIT_K,FINAL_A},{"ke",INIT_K,FINAL_E},{"ku",INIT_K,FINAL_U},
    {"ha",INIT_H,FINAL_A},{"he",INIT_H,FINAL_E},{"hu",INIT_H,FINAL_U},
    // J/Q/X
    {"ji",INIT_J,FINAL_I},{"ju",INIT_J,FINAL_V},
    {"qi",INIT_Q,FINAL_I},{"qu",INIT_Q,FINAL_V},
    {"xi",INIT_X,FINAL_I},{"xu",INIT_X,FINAL_V},
    // ZH/CH/SH/R
    {"zha",INIT_ZH,FINAL_A},{"zhe",INIT_ZH,FINAL_E},{"zhi",INIT_ZH,FINAL_I},{"zhu",INIT_ZH,FINAL_U},
    {"cha",INIT_CH,FINAL_A},{"che",INIT_CH,FINAL_E},{"chi",INIT_CH,FINAL_I},{"chu",INIT_CH,FINAL_U},
    {"sha",INIT_SH,FINAL_A},{"she",INIT_SH,FINAL_E},{"shi",INIT_SH,FINAL_I},{"shu",INIT_SH,FINAL_U},
    {"re",INIT_R,FINAL_E},{"ri",INIT_R,FINAL_I},{"ru",INIT_R,FINAL_U},
    // Z/C/S
    {"za",INIT_Z,FINAL_A},{"ze",INIT_Z,FINAL_E},{"zi",INIT_Z,FINAL_I},{"zu",INIT_Z,FINAL_U},
    {"ca",INIT_C,FINAL_A},{"ce",INIT_C,FINAL_E},{"ci",INIT_C,FINAL_I},{"cu",INIT_C,FINAL_U},
    {"sa",INIT_S,FINAL_A},{"se",INIT_S,FINAL_E},{"si",INIT_S,FINAL_I},{"su",INIT_S,FINAL_U},
};

#define PINTABLE_SIZE (sizeof(pinyinTable)/sizeof(pinyinTable[0]))

static bool s_ready = false;
static StorageSource s_storage = STORAGE_LITTLEFS;

static bool fileExists(const char *p) {
    if (s_storage == STORAGE_SD) return SD.exists(p);
    return LittleFS.exists(p);
}

static File openFile(const char *p) {
    if (s_storage == STORAGE_SD) return SD.open(p, "r");
    return LittleFS.open(p, "r");
}

bool phonemeInit() {
    pinMode(SD_CS, OUTPUT);
    digitalWrite(SD_CS, HIGH);  // deselect SD first
    delay(10);

    if (SD.begin(SD_CS, SPI, 20000000)) {
        s_storage = STORAGE_SD;
        s_ready = true;
        Serial.println("Phoneme DB: TF card (SD)");
        return true;
    }
    Serial.println("No TF card, using internal flash...");
    if (!LittleFS.begin(true)) {
        Serial.println("ERROR: LittleFS mount failed");
        return false;
    }
    s_storage = STORAGE_LITTLEFS;
    s_ready = true;
    return true;
}

bool phonemeLoad(int finalIdx, int tone, Phoneme &out) {
    memset(&out, 0, sizeof(out));
    if (!s_ready) return false;
    if (finalIdx < 0 || finalIdx >= FINAL_COUNT) finalIdx = FINAL_A;

    char fn[32];
    if (tone > 0 && tone <= 4) snprintf(fn, 32, "/f_%s%d.raw", finalNames[finalIdx], tone);
    else snprintf(fn, 32, "/f_%s.raw", finalNames[finalIdx]);

    if (!fileExists(fn)) {
        snprintf(fn, 32, "/f_%s.raw", finalNames[finalIdx]);
        if (!fileExists(fn)) {
            if (finalIdx != FINAL_A) return phonemeLoad(FINAL_A, 0, out);
            return false;
        }
    }

    File f = openFile(fn);
    if (!f) return false;
    size_t sz = f.size();
    if (sz < 16) { f.close(); return false; }

    uint8_t *buf = (uint8_t*)malloc(sz);
    if (!buf) { f.close(); return false; }
    f.read(buf, sz);
    f.close();

    uint32_t *h = (uint32_t*)buf;
    out.header.magic      = h[0];
    out.header.sampleCount = h[1];
    out.header.sourceFreq  = h[2];
    out.header.markCount   = h[3];

    if (out.header.magic != PHONEME_MAGIC) { free(buf); return false; }

    out.pitchMarks = (uint32_t*)(buf + 16);
    out.pcmData    = (int16_t*)(buf + 16 + out.header.markCount * 4);
    out.ownedBuf   = buf;
    out.fromSD     = (s_storage == STORAGE_SD);
    return true;
}

void phonemeFree(Phoneme &ph) {
    if (ph.ownedBuf) { free(ph.ownedBuf); ph.ownedBuf = NULL; }
    memset(&ph, 0, sizeof(ph));
}

bool phonemeLookup(const char *pinyin, ChineseSyllable &out) {
    if (!pinyin || !pinyin[0]) return false;
    for (size_t i = 0; i < PINTABLE_SIZE; i++) {
        if (strcasecmp(pinyin, pinyinTable[i].py) == 0) {
            out.initialIdx = pinyinTable[i].initial;
            out.finalIdx   = pinyinTable[i].final;
            out.tone = 0;
            return true;
        }
    }
    out.initialIdx = INIT_NONE;
    out.finalIdx = FINAL_A;
    out.tone = 0;
    return false;
}

const char* getInitialName(int idx) {
    if (idx < 0 || idx >= INIT_COUNT) return "?";
    return initialNames[idx];
}

const char* getFinalName(int idx) {
    if (idx < 0 || idx >= FINAL_COUNT) return "?";
    return finalNames[idx];
}
