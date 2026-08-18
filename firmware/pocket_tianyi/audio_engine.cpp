/*
 * audio_engine.cpp — TD-PSOLA wrapper for Pocket Tianyi
 */
#include "audio_engine.h"
#include "td_psola.h"
#include "config.h"
#include <SD.h>
#include <LittleFS.h>
#include <string.h>
#include <math.h>

static psola_t s_psola;
static bool    s_active = false;
static int16_t *s_buf = NULL;
static int     s_bufLen = 0;
static float   s_position = 0.0f;
static float   s_step = 1.0f;
static float   s_volume = 0.8f;
static float   s_targetF0 = 262.0f;
static bool    s_haveSD = false;
static bool    s_haveFlash = false;

void audioInit() {
    psola_init(&s_psola, SAMPLE_RATE);
    psola_set_source_f0(&s_psola, 262);
    psola_set_denoise(&s_psola, 0.02f, 0.3f, 5, 50);
    s_haveSD = (SD.cardType() != CARD_NONE);
    s_haveFlash = false;  // skip LittleFS to avoid SPI conflict
    if (s_haveSD) Serial.println("Voicebank: TF card");
    else Serial.println("Voicebank: NONE");
}

// Try loading from SD, then Flash
static bool loadRaw(const char *filename, int16_t **outBuf, int *outLen) {
    // Try SD card first
    if (s_haveSD) {
        char path[64];
        snprintf(path, sizeof(path), "/voicebank/%s", filename);
        File f = SD.open(path, "r");
        if (f) {
            int samples = f.size() / 2;
            if (samples > PSOLA_MAX_SRC_LEN) samples = PSOLA_MAX_SRC_LEN;
            if (samples >= 500) {
                int16_t *buf = (int16_t*)malloc(samples * 2);
                if (buf) { f.read((uint8_t*)buf, samples*2); f.close();
                    *outBuf=buf; *outLen=samples; return true; }
            }
            f.close();
        }
    }
    // Try Flash fallback
    if (s_haveFlash) {
        char path[64];
        snprintf(path, sizeof(path), "/%s", filename);
        if (LittleFS.exists(path)) {
            File f = LittleFS.open(path, "r");
            if (f) {
                int samples = f.size() / 2;
                if (samples > PSOLA_MAX_SRC_LEN) samples = PSOLA_MAX_SRC_LEN;
                if (samples >= 500) {
                    int16_t *buf = (int16_t*)malloc(samples * 2);
                    if (buf) { f.read((uint8_t*)buf, samples*2); f.close();
                        *outBuf=buf; *outLen=samples; return true; }
                }
                f.close();
            }
        }
    }
    return false;
}

static void freeBuf() {
    if (s_buf) { free(s_buf); s_buf = NULL; }
    s_bufLen = 0;
    s_position = 0.0f;
}

bool loadAndSynth(const char *filename, float f0, float durSec) {
    freeBuf();

    int16_t *src = NULL;
    int srcLen = 0;
    if (!loadRaw(filename, &src, &srcLen)) {
        // Fallback: a.raw or a.wav
        if (!loadRaw("a.wav", &src, &srcLen)) {
            if (!loadRaw("a.raw", &src, &srcLen)) {
                return false;
            }
        }
    }

    // Allocate output buffer
    int outLen = PSOLA_MAX_OUT_LEN;
    int16_t *out = (int16_t*)malloc(outLen * 2);
    if (!out) { free(src); return false; }

    int actualOut = 0;
    int ret = psola_synth(&s_psola, src, srcLen, f0, durSec, out, &actualOut);
    free(src);

    if (ret != 0 || actualOut <= 0) {
        free(out);
        return false;
    }

    // Optional denoise
    psola_denoise(&s_psola, out, actualOut);

    s_buf = out;
    s_bufLen = actualOut;
    s_position = 0.0f;
    s_step = 1.0f;
    s_targetF0 = f0;
    return true;
}

void audioNoteOnPinyin(const char *pinyin, int midiNote, float velocity, float durSec) {
    s_active = false;
    freeBuf();
    s_volume = velocity;
    float f0 = midiToFreq(midiNote);

    // Build filename: pinyin.wav (e.g. "zhu.wav")
    char fname[32];
    if (pinyin && strlen(pinyin) > 0) {
        snprintf(fname, sizeof(fname), "%s.wav", pinyin);
    } else {
        snprintf(fname, sizeof(fname), "a.wav");
    }

    if (loadAndSynth(fname, f0, durSec)) {
        s_active = true;
        s_targetF0 = f0;
    }
}

void audioNoteOn(int midiNote, float velocity, int finalIdx) {
    // Fallback: use default "a" vowel
    audioNoteOnPinyin("a", midiNote, velocity, 1.5f);
}

// ── MIDI → note name (e.g. 60="C4", 61="Db4") ──
static const char *noteNamesSharp[] = {"C","C#","D","D#","E","F","F#","G","G#","A","A#","B"};
static const char *noteNamesFlat[]  = {"C","Db","D","Eb","E","F","Gb","G","Ab","A","Bb","B"};

static void midiToNoteName(int midi, char *buf) {
    int oct = midi / 12 - 1;
    int sem = midi % 12;
    snprintf(buf, 16, "%s%d", noteNamesFlat[sem], oct);
}

// ── Load pre-rendered "la" sample by MIDI ──
static bool loadMultiSample(int midiNote) {
    if (s_buf) { free(s_buf); s_buf = NULL; }
    s_bufLen = 0;

    if (midiNote < 57) midiNote = 57;
    if (midiNote > 79) midiNote = 79;

    char noteName[16];
    midiToNoteName(midiNote, noteName);
    char path[64];

    // Try SD card first
    if (s_haveSD) {
        snprintf(path, sizeof(path), "/voicebank_multi/%s.wav", noteName);
        File f = SD.open(path, "r");
        if (f) {
            int samples = f.size() / 2;
            if (samples > PSOLA_MAX_SRC_LEN) samples = PSOLA_MAX_SRC_LEN;
                if (samples >= 500) {
                    int16_t *buf = (int16_t*)malloc(samples * 2);
                    if (buf) {
                        f.read((uint8_t*)buf, samples * 2);
                        f.close();
                        s_buf = buf; s_bufLen = samples;
                        s_position = 0.0f; s_step = 1.0f;
                        return true;
                    }
                }
                f.close();
        }
    }

    // Flash fallback
    if (s_haveFlash) {
        snprintf(path, sizeof(path), "/voicebank_multi/%s.wav", noteName);
        if (LittleFS.exists(path)) {
            File f = LittleFS.open(path, "r");
            if (f) {
                int samples = f.size() / 2;
                if (samples > PSOLA_MAX_SRC_LEN) samples = PSOLA_MAX_SRC_LEN;
                if (samples >= 500) {
                    int16_t *buf = (int16_t*)malloc(samples * 2);
                    if (buf) {
                        f.read((uint8_t*)buf, samples * 2);
                        f.close();
                        s_buf = buf; s_bufLen = samples;
                        s_position = 0.0f; s_step = 1.0f;
                        return true;
                    }
                }
                f.close();
            }
        }
    }
    return false;
}

void audioNoteOnMulti(int midiNote, float velocity) {
    s_active = false;
    if (s_buf) { free(s_buf); s_buf = NULL; }
    s_volume = velocity;
    if (loadMultiSample(midiNote)) s_active = true;
}

void audioNoteOff() {
    s_active = false;
    if (s_buf) { free(s_buf); s_buf = NULL; }
    s_bufLen = 0;
}

void audioSetBend(float cents) {
    if (cents > 200.0f) cents = 200.0f;
    if (cents < -200.0f) cents = -200.0f;
    s_step = powf(2.0f, cents / 1200.0f);
}

bool audioActive() {
    return s_active && s_buf && s_bufLen > 0;
}

int audioFillBuffer(int16_t *buf, int maxSamples) {
    if (!audioActive()) return 0;

    int generated = 0;
    while (generated < maxSamples) {
        int idx = (int)s_position;
        float frac = s_position - (float)idx;

        if (idx >= s_bufLen - 1) {
            // Loop back (key-hold = continuous play)
            s_position = 0.0f;
            idx = 0; frac = 0;
        }

        if (idx + 1 >= s_bufLen) break;

        float a = (float)s_buf[idx];
        float b = (float)s_buf[idx + 1];
        float sample = (a + (b - a) * frac) * s_volume;

        if (sample > 32000.0f) sample = 32000.0f;
        if (sample < -32000.0f) sample = -32000.0f;
        buf[generated++] = (int16_t)sample;

        s_position += s_step;
    }
    return generated;
}

float midiToFreq(int midiNote) {
    return 440.0f * powf(2.0f, (float)(midiNote - 69) / 12.0f);
}
