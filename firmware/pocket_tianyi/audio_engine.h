/*
 * audio_engine.h — TD-PSOLA audio engine for Pocket Tianyi
 * Wraps the user's td_psola.c implementation.
 *
 * Flow:
 *   NoteOn → load voicebank .raw from TF card → psola_synth → buffer → I2S
 *   PIT bend → resample step change (±200 cents via linear interpolation)
 *   Key hold → loop (position wraps back to 0)
 *   NoteOff → stop + free
 */
#ifndef AUDIO_ENGINE_H
#define AUDIO_ENGINE_H

#include <Arduino.h>

void    audioInit();
void    audioNoteOnPinyin(const char *pinyin, int midiNote, float velocity, float durSec);
void    audioNoteOnMulti(int midiNote, float velocity);  // pre-rendered samples
void    audioNoteOn(int midiNote, float velocity, int finalIdx);
void    audioNoteOff();
void    audioSetBend(float cents);
bool    audioActive();
int     audioFillBuffer(int16_t *buf, int maxSamples);
float   midiToFreq(int midiNote);

#endif
