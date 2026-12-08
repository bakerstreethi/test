#!/usr/bin/env python3
"""逐页 PNG -> 竖版 MP4（缓慢推近 + 交叉淡入淡出）。依赖 ffmpeg。

用法: python3 make_video.py pages_dir out.mp4 [--seconds 3.2] [--fade 0.6] [--music bgm.mp3]
"""
import argparse, subprocess, sys
from pathlib import Path

FPS = 30


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pages")
    ap.add_argument("out")
    ap.add_argument("--seconds", type=float, default=3.2, help="每页时长")
    ap.add_argument("--fade", type=float, default=0.6, help="转场时长")
    ap.add_argument("--music", default=None)
    a = ap.parse_args()

    pngs = sorted(Path(a.pages).glob("*.png"))
    if not pngs:
        sys.exit("目录里没有 PNG")
    n, d, f = len(pngs), a.seconds, a.fade
    frames = int(round((d + f) * FPS))  # 每段略长一点，给转场留余量

    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for p in pngs:
        cmd += ["-i", str(p)]
    if a.music:
        cmd += ["-i", a.music]

    parts = []
    for i in range(n):
        # 先放大到 1.1 倍再 zoompan，避免推近时锯齿
        parts.append(
            f"[{i}:v]scale=1188:2112,zoompan=z='1+0.07*on/{frames}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
            f":d={frames}:s=1080x1920:fps={FPS},setsar=1,format=yuv420p[v{i}]")
    last = "v0"
    for i in range(1, n):
        off = round(i * d, 3)  # 第 i 段在 i*d 处开始淡入
        parts.append(f"[{last}][v{i}]xfade=transition=fade:duration={f}:offset={off}[x{i}]")
        last = f"x{i}"
    total = round(n * d + f, 3)
    cmd += ["-filter_complex", ";".join(parts), "-map", f"[{last}]"]
    if a.music:
        cmd += ["-map", f"{n}:a", "-af", f"afade=t=out:st={max(total-2,0)}:d=2", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", "-t", str(total)]
    if a.music:
        cmd += ["-c:a", "aac", "-b:a", "192k"]
    cmd.append(a.out)

    subprocess.run(cmd, check=True)
    print(f"✔ {a.out}  {n} 页 · 约 {total:.1f}s · 1080x1920@{FPS}")


if __name__ == "__main__":
    main()
