"""WSOLA 声库示例：演示合成流程。

前提: 需要先运行 `python record.py --list` 查看并录制音素，放入 voicebank_audio/ 目录。
"""

import os
import sys
import numpy as np

from wsola import wsola_stretch, WSOLA
from voicebank import VoiceBank
from synthesizer import Synthesizer, ChinesePhonemeSynthesizer, save_wav, play_audio

SAMPLE_RATE = 44100
VOICEBANK_DIR = os.path.join(os.path.dirname(__file__), "voicebank_data")
AUDIO_DIR = os.path.join(os.path.dirname(__file__), "voicebank_audio")


def demo_wsola_basic():
    print("=" * 60)
    print("Demo 1: WSOLA Time Stretch")
    print("=" * 60)

    t = np.linspace(0, 2, 2 * SAMPLE_RATE, endpoint=False)
    audio = np.sin(2 * np.pi * 440 * t, dtype=np.float32)

    print(f"Original: {len(audio)/SAMPLE_RATE:.2f}s")
    stretched = wsola_stretch(audio, target_duration=3.0, sample_rate=SAMPLE_RATE)
    print(f"Stretched: {len(stretched)/SAMPLE_RATE:.2f}s")
    print("  Pitch unchanged, duration changed.")
    print()


def demo_voicebank_create():
    print("=" * 60)
    print("Demo 2: Create Voice Bank")
    print("=" * 60)

    vbank = VoiceBank(VOICEBANK_DIR, sample_rate=SAMPLE_RATE)

    if os.path.isdir(AUDIO_DIR):
        count = vbank.load_directory(AUDIO_DIR)
        print(f"Loaded {count} syllables from {AUDIO_DIR}")
    else:
        print(f"Directory {AUDIO_DIR} does not exist")
        print("Create it and put recorded WAV files inside.")
        print("Examples: ba.wav, ma.wav, zhong.wav ...")
        print()
        print("Generating demo phonemes...")
        vowels = ["i", "a", "u", "e", "o", "ai", "ei", "ao", "ou"]
        for v in vowels:
            dur = 0.3 + 0.1 * len(v)
            t = np.linspace(0, dur, int(dur * SAMPLE_RATE), endpoint=False)
            freq_map = {"i": 300, "a": 200, "u": 280, "e": 250, "o": 230,
                        "ai": 220, "ei": 260, "ao": 210, "ou": 240}
            freq = freq_map.get(v, 260)
            audio = np.sin(2 * np.pi * freq * t, dtype=np.float32) * 0.5
            vbank.add_audio(v, audio)
            print(f"  Added: {v} ({dur:.2f}s, {freq}Hz)")

        for cons, vs in [("b", "a"), ("m", "a"), ("d", "a"), ("n", "i")]:
            dur = 0.35
            t = np.linspace(0, dur, int(dur * SAMPLE_RATE), endpoint=False)
            audio = np.sin(2 * np.pi * 200 * t, dtype=np.float32) * 0.5
            audio += np.sin(2 * np.pi * 400 * t, dtype=np.float32) * 0.3
            vbank.add_audio(cons + vs, audio)
            print(f"  Added: {cons+vs}")

    print(f"\nVoice bank stats: {vbank.stats()}")
    return vbank


def demo_synthesize(vbank):
    print()
    print("=" * 60)
    print("Demo 3: Speech Synthesis")
    print("=" * 60)

    synth = Synthesizer(vbank, sample_rate=SAMPLE_RATE)

    sentences = [
        ["a", "i", "u", "e", "o"],
        ["a", "ai", "ao", "an", "ang"],
    ]

    for sent in sentences:
        py_str = " ".join(sent)
        print(f"\nSynthesize: {py_str}")

        if all(vbank.has(p) for p in sent):
            result = synth.synthesize(sent, gap_ms=50)
            save_wav(f"output_{sent[0]}.wav", result)
        else:
            missing = [p for p in sent if not vbank.has(p)]
            print(f"  Missing phonemes: {missing}")

    if vbank.has("ba") and vbank.has("ma") and vbank.has("da") and vbank.has("ni"):
        print("\nSynthesize: ba ma da ni")
        result = synth.synthesize(["ba", "ma", "da", "ni"], gap_ms=80)
        save_wav("output_bamadani.wav", result)

        print("Change tempo with WSOLA:")
        for tempo, label in [(0.5, "slow"), (1.0, "normal"), (2.0, "fast")]:
            durs = [vbank.get_duration(p) / tempo for p in ["ba", "ma", "da", "ni"]]
            result = synth.synthesize(["ba", "ma", "da", "ni"], durations=durs)
            save_wav(f"output_bamadani_{label}.wav", result)

    print()


def demo_chinese_synth(vbank):
    print()
    print("=" * 60)
    print("Demo 4: Chinese Pinyin Synthesis")
    print("=" * 60)

    chn = ChinesePhonemeSynthesizer(vbank, sample_rate=SAMPLE_RATE)

    print("Validating demo sentences...")
    missing = chn.validate_pinyin("a i u e o")
    if missing:
        print(f"  Missing syllables: {missing}")
    else:
        print("  All syllables OK")

    phrases = ["a e i o u", "ai ei ao ou", "an en ang eng"]
    for phrase in phrases:
        missing = chn.validate_pinyin(phrase)
        if not missing:
            result = chn.speak(phrase, tempo=0.8)
            save_wav(f"output_{phrase.replace(' ', '_')}.wav", result)


def main():
    print("=" * 60)
    print("  WSOLA Chinese Voice Bank - Demo")
    print("=" * 60)
    print()

    demo_wsola_basic()
    vbank = demo_voicebank_create()
    demo_synthesize(vbank)
    demo_chinese_synth(vbank)

    print()
    print("=" * 60)
    print("Demo complete!")
    print()
    print("Next steps:")
    print(f"  1. Run `python record.py --list` to see recording guide")
    print(f"  2. Record WAV files into {AUDIO_DIR}/")
    print(f"  3. Re-run this demo to synthesize")
    print("=" * 60)


if __name__ == "__main__":
    main()
