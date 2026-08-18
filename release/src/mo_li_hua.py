"""茉莉花"""

import sys, numpy as np
sys.path.insert(0, ".")
from voicebank import VoiceBank
from synthesize_final import psola_one, concat_crossfade, save

SR = 44100
N = {1:261.63,2:293.66,3:329.63,4:349.23,5:392,6:440,7:493.88}

# 茉莉花 (江苏民歌) BPM≈80
JASMINE = [
    # 好 一朵 茉 莉 花
    ("hao",3,0.75),("yi",3,0.25),("duo",5,0.5),("mo",6,0.5),
    ("li",1,0.75),("hua",1,1.5),
    # 芬 芳 美 丽 满 枝 桠
    ("fen",5,0.5),("fang",5,0.5),("mei",5,0.5),("li",3,0.5),
    ("man",5,1.5),("zhi",6,1.0),("ya",5,2.0),
    # 又 香 又 白 人 人 夸
    ("you",3,0.5),("xiang",3,0.5),("you",5,0.5),("bai",6,0.5),
    ("ren",1,0.5),("ren",1,0.5),("kua",6,2.0),
    # 好 一朵 茉 莉 花
    ("hao",5,0.5),("yi",5,0.5),("duo",3,0.5),("mo",5,1.5),
    ("li",6,1.0),("hua",5,2.5),
]

def main():
    vbank = VoiceBank(r"D:\Users\li\Desktop\wsola\voicebank_audio", SR)
    vbank.load_directory(r"D:\Users\li\Desktop\wsola\voicebank_audio")

    missing = [py for py,_,_ in JASMINE if not vbank.has(py)]
    if missing:
        print(f"Missing: {missing}")
        return

    segs = [psola_one(vbank.get(py), N.get(nn,392), dur) for py,nn,dur in JASMINE]
    out = concat_crossfade(segs)
    save("output/mo_li_hua.wav", out)
    print(f"Saved: output/mo_li_hua.wav ({len(out)/SR:.1f}s)")

    try:
        import winsound
        winsound.PlaySound("output/mo_li_hua.wav", winsound.SND_FILENAME)
    except: pass

if __name__ == "__main__":
    main()
