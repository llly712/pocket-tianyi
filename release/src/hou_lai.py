"""后来 - 刘若英 前两句"""

import sys, numpy as np
sys.path.insert(0, ".")
from voicebank import VoiceBank
from synthesize_final import psola_one, concat_crossfade, save

SR = 44100
C4 = 261.63
NOTE = {1:C4,2:293.66,3:329.63,4:349.23,5:392,6:440,7:493.88}

# 后来 我总算学会了如何去爱
# 可惜你早已远去消失在人海
# BPM ≈ 76
SONG = [
    # 后来  我  总  算  学会  了
    ("hou",3,1.0),("lai",3,1.0),
    ("wo",2,0.5),("zong",1,0.5),
    ("suan",1,0.5),("xue",2,0.5),("hui",3,0.5),("le",5,1.0),
    # 如何  去  爱
    ("ru",5,0.5),("he",3,0.5),
    ("qu",2,0.5),("ai",1,1.5),
    # 可惜  你  早  已  远去
    ("ke",2,1.0),("xi",2,1.0),
    ("ni",1,0.5),("zao",6,0.5),
    ("yi",6,0.5),("yuan",1,0.5),("qu",2,0.5),
    # 消失  在  人  海
    ("xiao",3,0.5),("shi",2,0.5),
    ("zai",1,0.5),("ren",1,0.5),("hai",6,1.5),
]

def main():
    vbank = VoiceBank(r"D:\Users\li\Desktop\wsola\voicebank_audio", SR)
    vbank.load_directory(r"D:\Users\li\Desktop\wsola\voicebank_audio")

    missing = [py for py,_,_ in SONG if not vbank.has(py)]
    if missing:
        print(f"Missing: {missing}")
        return

    segs = [psola_one(vbank.get(py), NOTE.get(nn,392), dur) for py,nn,dur in SONG]
    out = concat_crossfade(segs)
    save("output/hou_lai.wav", out)
    print(f"Saved: output/hou_lai.wav ({len(out)/SR:.1f}s)")

    try:
        import winsound
        winsound.PlaySound("output/hou_lai.wav", winsound.SND_FILENAME)
    except: pass

if __name__ == "__main__":
    main()
