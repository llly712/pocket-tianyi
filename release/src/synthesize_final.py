"""PSOLA Final — C4 固定源音高, 段间交叉混音消除爆音。"""

import os, sys, time, numpy as np, wave
sys.path.insert(0, ".")
from voicebank import VoiceBank

SR = 48000
C4 = 261.63
NOTE = {1:C4,2:293.66,3:329.63,4:349.23,5:392,6:440,7:493.88}
OCT = {8:523.25,9:587.33,10:659.25,11:698.46,12:783.99,13:880,14:987.77}

BDAY_C4 = [
    ("zhu",5,0.75),("ni",5,0.75),("sheng",6,1.0),("ri",5,1.0),
    ("kuai",1,1.0),("le",7,1.5),
    ("zhu",5,0.75),("ni",5,0.75),("sheng",6,1.0),("ri",5,1.0),
    ("kuai",2,1.0),("le",1,1.5),
    ("zhu",5,0.75),("ni",5,0.75),("sheng",5,1.0),("ri",3,1.0),
    ("kuai",1,1.0),("le",7,1.0),("le",6,1.5),
    ("zhu",4,0.75),("ni",4,0.75),("sheng",3,1.0),("ri",1,1.0),
    ("kuai",2,1.0),("le",1,2.0),
]

BDAY_C5 = [
    ("zhu",12,0.75),("ni",12,0.75),("sheng",13,1.0),("ri",12,1.0),
    ("kuai",8,1.0),("le",14,1.5),
    ("zhu",12,0.75),("ni",12,0.75),("sheng",13,1.0),("ri",12,1.0),
    ("kuai",9,1.0),("le",8,1.5),
    ("zhu",12,0.75),("ni",12,0.75),("sheng",12,1.0),("ri",10,1.0),
    ("kuai",8,1.0),("le",14,1.0),("le",13,1.5),
    ("zhu",11,0.75),("ni",11,0.75),("sheng",10,1.0),("ri",8,1.0),
    ("kuai",9,1.0),("le",8,2.0),
]


def trim_silence(audio, threshold_db=-40):
    """掐掉首尾低于阈值的静音/气息。"""
    peak = np.max(np.abs(audio))
    if peak < 1e-10: return audio
    threshold = peak * (10 ** (threshold_db / 20))
    above = np.abs(audio) > threshold
    idx = np.where(above)[0]
    if len(idx) < 4: return audio
    start = max(0, idx[0] - 100)
    end = min(len(audio), idx[-1] + 100)
    return audio[start:end]


def psola_one(audio, target_f0, target_dur, sr=SR, src_f0=C4):
    audio = audio.astype(np.float32).ravel()

    # 掐头去尾静音
    audio = trim_silence(audio)
    N = len(audio)

    src_period = max(4, int(sr / src_f0))
    tgt_period = max(4, int(sr / max(target_f0, 80)))
    tgt_len = max(tgt_period * 2, int(target_dur * sr))

    if N < src_period * 4:
        from wsola import wsola_stretch
        return wsola_stretch(audio, target_dur, sr)

    marks = [0]
    pos = src_period // 2
    while pos < N - src_period:
        left = max(0, pos - src_period // 4)
        right = min(N, pos + src_period // 4)
        if right <= left + 1:
            pos += src_period; continue
        marks.append(left + int(np.argmax(audio[left:right])))
        pos = marks[-1] + src_period
    if marks[-1] < N - src_period:
        marks.append(N - 1)
    marks = np.array(marks, dtype=np.int32)
    nM = len(marks)

    if nM < 4:
        from wsola import wsola_stretch
        return wsola_stretch(audio, target_dur, sr)

    half_win = src_period
    win_len = half_win * 2
    window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(win_len, dtype=np.float32) /
                                 max(1, win_len - 1))

    output = np.zeros(tgt_len + win_len, dtype=np.float32)
    weight = np.zeros_like(output)
    nO = max(1, tgt_len // tgt_period)

    for oi in range(nO):
        si = min(oi * (nM - 1) // max(1, nO - 1), nM - 1) if nO > 1 else 0
        center = marks[si]
        start = max(0, center - half_win)
        end = min(N, center + half_win)
        seg = audio[start:end]
        sl = len(seg)
        if sl < 4: continue

        w = window[:sl]
        oc = oi * tgt_period + tgt_period // 2
        os_ = max(0, oc - half_win)
        pl = min(sl, len(output) - os_)
        if pl > 0:
            output[os_:os_ + pl] += seg[:pl] * w[:pl]
            weight[os_:os_ + pl] += w[:pl]

    output[weight > 0.005] /= weight[weight > 0.005]
    output = output[:tgt_len]

    fl = int(0.005 * sr)
    if fl > 0 and tgt_len > fl * 2:
        fi = 0.5 - 0.5 * np.cos(np.pi * np.arange(fl, dtype=np.float32) / fl)
        fo = 0.5 + 0.5 * np.cos(np.pi * np.arange(fl, dtype=np.float32) / fl)
        output[:fl] *= fi
        output[-fl:] *= fo

    peak = np.max(np.abs(output))
    return (output / peak * 0.95).astype(np.float32) if peak > 1e-10 else output


def psola_continuous(audio, target_dur, pitch_func, sr=SR, src_f0=C4):
    """一次 PSOLA 合成, 音高随时间连续变化。

    pitch_func(t): 返回 t 秒处的目标基频 (Hz), t ∈ [0, target_dur]
    """
    audio = audio.astype(np.float32).ravel()
    audio = trim_silence(audio)
    N = len(audio)

    src_period = max(4, int(sr / src_f0))
    tgt_len = int(target_dur * sr)

    if N < src_period * 4:
        from wsola import wsola_stretch
        return wsola_stretch(audio, target_dur, sr)

    # pitch marks
    marks = [0]
    pos = src_period // 2
    while pos < N - src_period:
        left = max(0, pos - src_period // 4)
        right = min(N, pos + src_period // 4)
        if right <= left + 1:
            pos += src_period; continue
        marks.append(left + int(np.argmax(audio[left:right])))
        pos = marks[-1] + src_period
    if marks[-1] < N - src_period:
        marks.append(N - 1)
    marks = np.array(marks, dtype=np.int32)
    nM = len(marks)

    if nM < 4:
        from wsola import wsola_stretch
        return wsola_stretch(audio, target_dur, sr)

    half_win = src_period
    win_len = half_win * 2
    window = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(win_len, dtype=np.float32) /
                                 max(1, win_len - 1))

    output = np.zeros(tgt_len + win_len * 2, dtype=np.float32)
    weight = np.zeros_like(output)

    # 按固定步进摆放帧, 每帧取当时 pitch_func(t) 决定目标周期
    base_period = max(4, int(sr / max(pitch_func(0), 80)))
    out_pos = 0
    oi = 0

    while out_pos < tgt_len:
        # 当前输出帧的时间位置
        t = out_pos / sr
        f0_now = max(pitch_func(t), 50)
        tgt_period = max(4, int(sr / f0_now))

        # 映射到源帧
        frac = oi / max(1, max(1, tgt_len // base_period) - 1)
        si = min(int(frac * (nM - 1)), nM - 1)
        center = marks[si]

        start = max(0, center - half_win)
        end = min(N, center + half_win)
        seg = audio[start:end]
        sl = len(seg)
        if sl >= 4:
            w = window[:sl]
            oc = out_pos
            osa = max(0, oc - half_win)
            pl = min(sl, len(output) - osa)
            if pl > 0:
                output[osa:osa + pl] += seg[:pl] * w[:pl]
                weight[osa:osa + pl] += w[:pl]

        out_pos += tgt_period
        oi += 1

    output[weight > 0.005] /= weight[weight > 0.005]
    output = output[:tgt_len]

    fl = int(0.005 * sr)
    if fl > 0 and tgt_len > fl * 2:
        fi = 0.5 - 0.5 * np.cos(np.pi * np.arange(fl, dtype=np.float32) / fl)
        fo = 0.5 + 0.5 * np.cos(np.pi * np.arange(fl, dtype=np.float32) / fl)
        output[:fl] *= fi
        output[-fl:] *= fo

    peak = np.max(np.abs(output))
    return (output / peak * 0.95).astype(np.float32) if peak > 1e-10 else output


def _de_emph(audio, sr):
    """去加重: 补偿预加重的频谱倾斜。"""
    out = audio.astype(np.float32).copy()
    for i in range(1, len(out)):
        out[i] += 0.65 * out[i - 1]
    return out


def concat_crossfade(segs, sr=SR, cf_ms=10):
    """交叉淡入淡出拼接多段。"""
    if len(segs) <= 1:
        return segs[0].astype(np.float32) if segs else np.zeros(sr, dtype=np.float32)

    cf = int(cf_ms / 1000 * sr)
    total = sum(len(s) for s in segs) - cf * (len(segs) - 1)
    out = np.zeros(max(total, 1), dtype=np.float32)

    pos = 0
    for i, seg in enumerate(segs):
        sl = len(seg)
        if i == 0:
            put = sl - cf // 2
            out[:put] = seg[:put]
            pos = put
        else:
            prev = segs[i - 1]
            pl = len(prev)
            ov_start = pos - cf // 2
            for j in range(cf):
                idx = ov_start + j
                if idx < 0 or idx >= total: continue
                t = j / max(1, cf - 1)
                wp = np.cos(t * np.pi / 2) ** 2  # 余弦平滑
                wn = np.sin(t * np.pi / 2) ** 2
                pj = pl - cf + j
                if 0 <= pj < pl: out[idx] += prev[pj] * wp
                if 0 <= j < sl:  out[idx] += seg[j] * wn
            rest_start = pos + cf // 2
            rest_len = sl - cf
            if rest_len > 0 and rest_start < total:
                put = min(rest_len, total - rest_start)
                out[rest_start:rest_start + put] = seg[cf:cf + put]
            pos = rest_start + rest_len

    peak = np.max(np.abs(out))
    return (out / peak * 0.95).astype(np.float32) if peak > 1e-10 else out


def save(path, audio):
    audio = np.nan_to_num(audio, 0).clip(-1, 1)
    p = np.max(np.abs(audio)) or 1
    d = (audio / p * 32767).clip(-32768, 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(d.tobytes())


def main():
    vbank_dir = os.path.join(os.path.dirname(__file__), "..", "voicebank_audio")
    vbank = VoiceBank(vbank_dir, SR)
    vbank.load_directory(vbank_dir)

    print("=== PSOLA Final (C4源, 交叉混音) ===\n")

    for label, bday in [("C4", BDAY_C4), ("C5", BDAY_C5)]:
        segs = []
        for py, nn, dur in bday:
            a = vbank.get(py)
            if a is None: continue
            f0 = OCT.get(nn, NOTE.get(nn, 392))
            segs.append(psola_one(a, f0, dur))
        out = concat_crossfade(segs)
        name = f"output/happy_final_{label.lower()}.wav"
        save(name, out)
        print(f"  {label}: {len(out)/SR:.1f}s -> {name}")

    print("\nCheck output/happy_final_c4.wav + output/happy_final_c5.wav")

    try:
        import winsound
        winsound.PlaySound("output/happy_final_c4.wav", winsound.SND_FILENAME)
        time.sleep(14)
        winsound.PlaySound("output/happy_final_c5.wav", winsound.SND_FILENAME)
    except: pass


if __name__ == "__main__":
    main()
