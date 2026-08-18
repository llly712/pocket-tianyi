"""滑音/颤音 v2: 连续音高变化, 一次 PSOLA 完成"""

import sys, numpy as np
sys.path.insert(0, ".")
from voicebank import VoiceBank
from synthesize_final import psola_one, psola_continuous, concat_crossfade, save

SR = 44100
C4 = 261.63
NOTE = {1:C4,2:293.66,3:329.63,4:349.23,5:392,6:440,7:493.88}

def main():
    vbank = VoiceBank(r"D:\Users\li\Desktop\wsola\voicebank_audio", SR)
    vbank.load_directory(r"D:\Users\li\Desktop\wsola\voicebank_audio")
    a = vbank.get("a")

    out = []

    # 1. 平直对照 G4
    out.append(psola_one(a, NOTE[5], 1.0))
    out.append(np.zeros(int(0.25*SR)))

    # 2. 滑音 C4→G4 (一次PSOLA, 连续变音高)
    def glide_up(t):
        return NOTE[1] + (NOTE[5] - NOTE[1]) * min(t/1.5, 1.0)
    out.append(psola_continuous(a, 1.5, glide_up))
    out.append(np.zeros(int(0.25*SR)))

    # 3. 滑音 G4→C4
    def glide_down(t):
        return NOTE[5] - (NOTE[5] - NOTE[1]) * min(t/1.5, 1.0)
    out.append(psola_continuous(a, 1.5, glide_down))
    out.append(np.zeros(int(0.25*SR)))

    # 4. 颤音 G4 (一次PSOLA连续正弦调制)
    def vibrato_g4(t):
        return NOTE[5] * (1.0 + 0.009 * np.sin(2*np.pi*5.5*t))
    out.append(psola_continuous(a, 2.0, vibrato_g4))
    out.append(np.zeros(int(0.25*SR)))

    # 5. 颤音 C4
    def vibrato_c4(t):
        return NOTE[1] * (1.0 + 0.015 * np.sin(2*np.pi*5.0*t))
    out.append(psola_continuous(a, 2.0, vibrato_c4))
    out.append(np.zeros(int(0.25*SR)))

    # 6. 滑音 D→G + 尾颤
    def glide_vibrato(t):
        base = NOTE[2] + (NOTE[5] - NOTE[2]) * min(t/1.0, 1.0)
        if t > 1.0:
            base *= (1.0 + 0.01 * np.sin(2*np.pi*5.5*(t-1.0)))
        return base
    out.append(psola_continuous(a, 2.0, glide_vibrato))
    out.append(np.zeros(int(0.25*SR)))

    # 7. 生日歌 "le" 尾音带颤音
    note_7 = NOTE[7]
    def bday_vibrato(t):
        return note_7 * (1.0 + 0.012 * np.sin(2*np.pi*5.0*t))
    out.append(psola_continuous(vbank.get("le"), 2.0, bday_vibrato))
    out.append(np.zeros(int(0.25*SR)))

    full = np.concatenate(out)
    save("output/ornaments.wav", full)
    print(f"Saved: output/ornaments.wav ({len(full)/SR:.1f}s)")

    try:
        import winsound
        winsound.PlaySound("output/ornaments.wav", winsound.SND_FILENAME)
    except: pass

if __name__ == "__main__":
    main()
