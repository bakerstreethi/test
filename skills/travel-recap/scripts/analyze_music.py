#!/usr/bin/env python3
"""估算背景音乐的 BPM，让翻页节奏踩在拍子上。

用法: python3 analyze_music.py music.mp3 [--write recap.json]
原理：解码成单声道 -> 能量起伏(onset) -> 自相关找周期。对节奏清晰的音乐足够用；
      对没有鼓点的氛围音乐结果不可靠，此时可忽略（页面会退回固定时长）。
"""
import argparse, json, subprocess
import numpy as np


def estimate(path):
    sr = 11025
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-t", "90", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    hop = 256
    n = len(x) // hop
    e = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1))
    on = np.maximum(np.diff(e), 0)
    on = on - np.convolve(on, np.ones(21) / 21, mode="same")
    ac = np.correlate(on, on, "full")[len(on) - 1:]
    fps = sr / hop
    lo, hi = int(fps * 60 / 170), int(fps * 60 / 65)
    seg = ac[lo:hi]
    # 轻微偏好 80–130 BPM，避免二倍/半倍频
    bpms = 60 * fps / np.arange(lo, hi)
    w = np.exp(-((np.log2(bpms / 105)) ** 2) / 0.5)
    k = int(np.argmax(seg * w))
    return float(np.round(bpms[k], 1)), conf(seg, k)


def conf(seg, k):
    return float(np.round(seg[k] / (np.abs(seg).mean() + 1e-9), 1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("music")
    ap.add_argument("--write", help="把 bpm 写进 recap.json 的 music.bpm")
    a = ap.parse_args()
    bpm, c = estimate(a.music)
    print(f"BPM ≈ {bpm}（置信度 {c}；<3 说明节奏不明显）")
    if a.write:
        r = json.load(open(a.write, encoding="utf-8"))
        r.setdefault("music", {})["bpm"] = bpm
        json.dump(r, open(a.write, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        print("已写入", a.write)
