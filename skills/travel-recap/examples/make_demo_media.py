#!/usr/bin/env python3
"""生成示范用的"替身素材"：8 张示意插画风照片、2 段动态视频、1 首合成背景音乐。
真实使用时这些都换成用户自己的照片/视频/音乐——这里只为在没有真实素材的环境里把整条管线跑通。
用法: python3 make_demo_media.py <输出目录>
"""
import math, random, subprocess, sys, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
rnd = random.Random(7)

def grad(w, h, top, bot):
    t = np.linspace(0, 1, h)[:, None, None]
    a = np.array(top)[None, None, :] * (1 - t) + np.array(bot)[None, None, :] * t
    return Image.fromarray(np.repeat(a, w, axis=1).astype("uint8"))

def hills(im, color, base, amp, seed, freq=1.0):
    w, h = im.size; r = random.Random(seed); ph = [r.random() * 6 for _ in range(3)]
    pts = [(0, h)] + [(x, base + amp * (math.sin(x / w * 5 * freq + ph[0]) * .5 + math.sin(x / w * 11 * freq + ph[1]) * .3 + math.sin(x / w * 2 + ph[2]) * .4)) for x in range(0, w + 8, 8)] + [(w, h)]
    ImageDraw.Draw(im).polygon(pts, fill=color)

def glow(im, cx, cy, r, color, a=200):
    L = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (a,))
    L = L.filter(ImageFilter.GaussianBlur(r / 2.2)); im.paste(L, (0, 0), L)

def finish(im, name, when, size):
    n = np.array(im.convert("RGB")).astype("int16") + np.random.default_rng(1).normal(0, 5, (im.height, im.width, 1)).astype("int16")
    im = Image.fromarray(np.clip(n, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(1.1))
    ex = Image.Exif(); ex.get_ifd(0x8769)[0x9003] = when
    im.save(out / name, "JPEG", quality=90, exif=ex)

def scene(kind, size, when, name):
    w, h = size
    if kind == "machiya":      # 町屋夜晚：暖光格窗
        im = grad(w, h, (30, 20, 38), (80, 40, 40)).convert("RGBA"); d = ImageDraw.Draw(im)
        for i in range(4):
            for j in range(3):
                x0 = w * .12 + i * w * .2; y0 = h * .22 + j * h * .22
                d.rectangle([x0, y0, x0 + w * .16, y0 + h * .17], fill=(255, 190, 110, 255))
                for k in range(1, 4):
                    d.line([x0 + k * w * .04, y0, x0 + k * w * .04, y0 + h * .17], fill=(70, 40, 30, 255), width=6)
                d.line([x0, y0 + h * .085, x0 + w * .16, y0 + h * .085], fill=(70, 40, 30, 255), width=6)
        glow(im, w * .5, h * .5, w * .55, (255, 160, 80), 120)
    elif kind == "maple":      # 东福寺红叶
        im = grad(w, h, (245, 190, 140), (120, 60, 70)).convert("RGBA")
        hills(im, (60, 40, 60, 255), h * .62, h * .06, 3); hills(im, (35, 22, 40, 255), h * .74, h * .05, 5)
        for _ in range(520):
            x, y = rnd.random() * w, h * (.1 + rnd.random() * .55); r = rnd.randint(14, 60)
            c = rnd.choice([(210, 50, 40), (235, 100, 40), (180, 30, 50), (245, 150, 50)])
            glow(im, x, y, r, c, 150)
    elif kind == "torii":      # 日出前的鸟居
        im = grad(w, h, (255, 170, 110), (60, 30, 60)).convert("RGBA"); d = ImageDraw.Draw(im)
        glow(im, w * .5, h * .46, w * .35, (255, 210, 140), 220)
        for i in range(9):
            s = 1 - i * .1; cx = w / 2; y = h * (.5 + .42 * (1 - s) * .55); gw = w * .62 * s; gh = h * .5 * s
            col = (int(210 * s + 40), int(50 * s + 10), int(40 * s + 20), 255)
            d.rectangle([cx - gw / 2, y - gh, cx - gw / 2 + gw * .09, y], fill=col)
            d.rectangle([cx + gw / 2 - gw * .09, y - gh, cx + gw / 2, y], fill=col)
            d.rectangle([cx - gw * .62, y - gh - gh * .06, cx + gw * .62, y - gh + gh * .02], fill=col)
            d.rectangle([cx - gw * .55, y - gh * .85, cx + gw * .55, y - gh * .8], fill=col)
    elif kind == "bamboo":     # 岚山竹林
        im = grad(w, h, (200, 235, 190), (30, 80, 50)).convert("RGBA"); d = ImageDraw.Draw(im)
        for i in range(34):
            x = rnd.random() * w; bw = rnd.randint(18, 46); g = rnd.randint(70, 150)
            d.rectangle([x, 0, x + bw, h], fill=(30, g, 60, 200))
            for yy in range(0, h, rnd.randint(180, 300)): d.rectangle([x - 4, yy, x + bw + 4, yy + 10], fill=(20, 60, 40, 220))
        glow(im, w * .65, h * .15, w * .4, (255, 255, 200), 140)
    elif kind == "kiyomizu":   # 清水寺点灯夜
        im = grad(w, h, (12, 18, 50), (70, 30, 60)).convert("RGBA")
        hills(im, (10, 10, 25, 255), h * .7, h * .05, 9)
        for _ in range(420):
            x, y = rnd.random() * w, h * (.25 + rnd.random() * .5); glow(im, x, y, rnd.randint(10, 48), rnd.choice([(255, 120, 60), (230, 60, 60), (255, 190, 90)]), 170)
        d = ImageDraw.Draw(im); d.rectangle([w * .25, h * .6, w * .75, h * .64], fill=(120, 40, 30, 255))
        for i in range(6): d.rectangle([w * .27 + i * w * .085, h * .64, w * .285 + i * w * .085, h * .78], fill=(90, 30, 25, 255))
    elif kind == "deer":       # 奈良公园
        im = grad(w, h, (190, 225, 245), (170, 200, 120)).convert("RGBA"); d = ImageDraw.Draw(im)
        hills(im, (120, 170, 90, 255), h * .6, h * .04, 11); hills(im, (90, 140, 70, 255), h * .72, h * .03, 12)
        d.ellipse([w * .3, h * .55, w * .62, h * .68], fill=(150, 100, 60, 255)); d.rectangle([w * .33, h * .64, w * .35, h * .78], fill=(110, 70, 40, 255)); d.rectangle([w * .55, h * .64, w * .57, h * .78], fill=(110, 70, 40, 255))
        d.ellipse([w * .55, h * .46, w * .68, h * .57], fill=(150, 100, 60, 255)); d.line([w * .6, h * .46, w * .58, h * .38, w * .55, h * .4], fill=(90, 60, 30, 255), width=7); d.line([w * .64, h * .46, w * .67, h * .38, w * .7, h * .4], fill=(90, 60, 30, 255), width=7)
        glow(im, w * .2, h * .12, w * .2, (255, 255, 220), 200)
    elif kind == "neon":       # 道顿堀
        im = grad(w, h, (15, 10, 40), (60, 15, 70)).convert("RGBA"); d = ImageDraw.Draw(im)
        for i in range(14):
            x, y = rnd.random() * w * .8, h * (.1 + rnd.random() * .65); bw, bh = rnd.randint(120, 320), rnd.randint(60, 200)
            c = rnd.choice([(255, 60, 150), (0, 230, 255), (255, 220, 60), (140, 80, 255)])
            glow(im, x + bw / 2, y + bh / 2, max(bw, bh) * .8, c, 150); d.rounded_rectangle([x, y, x + bw, y + bh], 18, outline=c + (255,), width=10)
        glow(im, w * .5, h * .9, w * .5, (255, 80, 160), 130)
    else:                      # onsen 温泉薄雾
        im = grad(w, h, (170, 215, 215), (40, 90, 100)).convert("RGBA")
        hills(im, (30, 60, 70, 255), h * .66, h * .04, 21)
        for _ in range(60): glow(im, rnd.random() * w, h * (.45 + rnd.random() * .4), rnd.randint(80, 220), (255, 255, 255), 60)
    finish(im, name, when, size)

specs = [("machiya", (1600, 2000), "2026:11:14 18:20:00", "IMG_0101.jpg"), ("maple", (2000, 1500), "2026:11:14 16:45:00", "IMG_0102.jpg"),
         ("torii", (1600, 2000), "2026:11:15 05:42:00", "IMG_0103.jpg"), ("bamboo", (1600, 2000), "2026:11:15 10:30:00", "IMG_0104.jpg"),
         ("kiyomizu", (2000, 1500), "2026:11:15 19:10:00", "IMG_0105.jpg"), ("deer", (2000, 1500), "2026:11:16 09:50:00", "IMG_0106.jpg"),
         ("neon", (1600, 2000), "2026:11:16 20:30:00", "IMG_0107.jpg"), ("onsen", (2000, 1500), "2026:11:17 09:15:00", "IMG_0108.jpg")]
for k, sz, wh, nm in specs: scene(k, sz, wh, nm)

# 两段竖版动态"视频"（替身）
def clip(name, c0, c1, c2, sp):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
        f"gradients=s=1080x1920:d=6:r=30:speed={sp}:c0={c0}:c1={c1}:c2={c2}:nb_colors=3:type=radial", "-vf", "noise=alls=14:allf=t,vignette=PI/4,format=yuv420p",
        "-c:v", "libx264", "-crf", "20", str(out / name)], check=True)
clip("MOV_0201.mp4", "0xf5a05a", "0x7a2e5c", "0x2a1a4a", .06)   # 日出/鸟居
clip("MOV_0202.mp4", "0x00e5ff", "0xff2e93", "0x1b1464", .09)   # 霓虹/道顿堀

# 合成背景音乐：96 BPM 的轻快吉他拨弦感琶音 + 柔和铺底 + 轻鼓点
sr, bpm, bars = 44100, 96, 20
beat = 60 / bpm; T = bars * 4 * beat; n = int(T * sr); t = np.arange(n) / sr; L = np.zeros(n); R = np.zeros(n)
chords = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)]
def note(m): return 440 * 2 ** ((m - 69) / 12)
def pluck(f, dur):
    tt = np.arange(int(dur * sr)) / sr
    return (np.sin(2 * np.pi * f * tt) + .4 * np.sin(4 * np.pi * f * tt) + .15 * np.sin(6 * np.pi * f * tt)) * np.exp(-tt * 5.5)
for bar in range(bars):
    ch = chords[(bar // 2) % 4]
    for e in range(8):
        s = int((bar * 4 + e * .5) * beat * sr); m = ch[[0, 1, 2, 1, 0, 2, 1, 2][e]] + 12
        p = pluck(note(m), .9) * .16; pan = .35 + .3 * (e % 2)
        L[s:s + len(p)] += p[:max(0, min(len(p), n - s))] * (1 - pan) if s < n else 0
        R[s:s + len(p)] += p[:max(0, min(len(p), n - s))] * pan if s < n else 0
    s0 = int(bar * 4 * beat * sr); ln = int(4 * beat * sr); tt = np.arange(ln) / sr
    env = np.minimum(tt / .8, 1) * np.minimum((4 * beat - tt) / .8, 1)
    pad = sum(np.sin(2 * np.pi * note(m - 12) * tt) for m in ch) * env * .05
    L[s0:s0 + ln] += pad[:max(0, min(ln, n - s0))]; R[s0:s0 + ln] += pad[:max(0, min(ln, n - s0))]
for b in range(bars * 4):
    s = int(b * beat * sr); tt = np.arange(int(.28 * sr)) / sr
    k = np.sin(2 * np.pi * (45 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 12) * .30
    if s < n: L[s:s + len(k)] += k[:n - s]; R[s:s + len(k)] += k[:n - s]
y = np.stack([L, R], 1); y = y / np.abs(y).max() * .85
with wave.open(str(out / "demo-music.wav"), "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes((y * 32767).astype("<i2").tobytes())
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "demo-music.wav"), "-c:a", "aac", "-b:a", "160k", str(out / "demo-music.m4a")], check=True)
(out / "demo-music.wav").unlink()
print("✔ demo media →", out)
