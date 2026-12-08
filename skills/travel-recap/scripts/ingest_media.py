#!/usr/bin/env python3
"""导入用户的照片和视频片段 -> 网页友好的素材 + media.json + contact.jpg（编号总览图）

用法: python3 ingest_media.py <素材文件夹> <项目目录> [--clip-len 6] [--max-photo 2000]

做了什么（以及为什么）：
  * 照片：按 EXIF 方向转正、缩到长边 ≤2000px、存成 JPG。**EXIF（含 GPS 位置）一律不写入成品**——
    这是私人素材，成品可能被分享，不能把家庭住址之类的定位信息带出去。
  * 视频：截取前 N 秒（可用 name@起点秒 指定，如 IMG_0042.mov@3.5），去掉声音，
    转成 H.264 mp4（手机/Safari）+ VP9 webm（Chromium，用于逐帧录制），并截一张封面。
  * 按拍摄时间排序，编号 p01.. / v01..，写入 media.json（含尺寸、亮度、主色、时间）。
  * contact.jpg：所有素材缩略图 + 编号，让你一眼看完全部素材来做分配，不用一张张打开。
"""
import argparse, json, subprocess, sys, shutil, datetime as dt
from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageStat

PHOTO = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".heif"}
VIDEO = {".mp4", ".mov", ".m4v", ".webm", ".avi", ".mkv"}


def exif_time(im, path):
    try:
        ex = im.getexif()
        v = ex.get_ifd(0x8769).get(0x9003) or ex.get(0x0132)
        if v:
            return dt.datetime.strptime(str(v)[:19], "%Y:%m:%d %H:%M:%S")
    except Exception:
        pass
    return dt.datetime.fromtimestamp(path.stat().st_mtime)


def run(cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout


def probe(path):
    j = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)]))
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []):
        rot = int(sd.get("rotation", 0))
    rot = rot or int(v.get("tags", {}).get("rotate", 0))
    if abs(rot) in (90, 270):
        w, h = h, w
    t = j["format"].get("tags", {}).get("creation_time")
    when = None
    if t:
        try:
            when = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).replace(tzinfo=None)
        except Exception:
            pass
    return w, h, float(j["format"].get("duration", 0)), when


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("project")
    ap.add_argument("--clip-len", type=float, default=6.0)
    ap.add_argument("--max-photo", type=int, default=2000)
    a = ap.parse_args()

    proj = Path(a.project)
    mdir = proj / "media"
    mdir.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in Path(a.src).iterdir() if p.is_file() and not p.name.startswith("."))

    raw = []
    for f in files:
        name, start = f.name, 0.0
        ext = f.suffix.lower()
        if ext in PHOTO:
            try:
                im = ImageOps.exif_transpose(Image.open(f))
            except Exception as e:
                print(f"⚠ 跳过 {f.name}: {e}（HEIC 请先转成 JPG）")
                continue
            raw.append(("photo", f, exif_time(Image.open(f), f), 0.0))
        elif ext in VIDEO:
            w, h, d, when = probe(f)
            raw.append(("video", f, when or dt.datetime.fromtimestamp(f.stat().st_mtime), 0.0))
    # 支持 文件名@起点 的覆盖写法：把 clip_start 放在同目录 clips.json（{"IMG_1.mov": 3.5}）
    starts = {}
    cj = Path(a.src) / "clips.json"
    if cj.exists():
        starts = json.loads(cj.read_text(encoding="utf-8"))

    raw.sort(key=lambda r: r[2])
    items, n_p, n_v = [], 0, 0
    for kind, f, when, _ in raw:
        if kind == "photo":
            n_p += 1
            mid = f"p{n_p:02d}"
            im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
            im.thumbnail((a.max_photo, a.max_photo))
            out = mdir / f"{mid}.jpg"
            im.save(out, "JPEG", quality=88, optimize=True)  # 不带 exif
            tiny = im.resize((1, 1), Image.LANCZOS).getpixel((0, 0))
            items.append(dict(id=mid, type="photo", src=f"media/{mid}.jpg", w=im.width, h=im.height,
                              taken_at=when.isoformat(timespec="minutes"), orig=f.name,
                              brightness=round(ImageStat.Stat(im.convert("L")).mean[0] / 255, 2),
                              dominant="#%02x%02x%02x" % tiny))
        else:
            n_v += 1
            mid = f"v{n_v:02d}"
            w, h, dur, _ = probe(f)
            ss = float(starts.get(f.name, 0))
            clip = min(a.clip_len, max(dur - ss, 0.5))
            vf = "scale=w=1280:h=1280:force_original_aspect_ratio=decrease:force_divisible_by=2,fps=30"
            base = ["ffmpeg", "-y", "-loglevel", "error", "-ss", str(ss), "-t", f"{clip:.2f}", "-i", str(f), "-an", "-vf", vf]
            mp4, webm, poster = mdir / f"{mid}.mp4", mdir / f"{mid}.webm", mdir / f"{mid}.jpg"
            run(base + ["-c:v", "libx264", "-crf", "24", "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)])
            run(base + ["-c:v", "libvpx-vp9", "-crf", "36", "-b:v", "0", "-deadline", "realtime", "-cpu-used", "5", "-row-mt", "1", str(webm)])
            run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.4", "-i", str(mp4), "-frames:v", "1", str(poster)])
            pim = Image.open(poster).convert("RGB")
            ow, oh = pim.size
            items.append(dict(id=mid, type="video", src=f"media/{mid}.mp4", webm=f"media/{mid}.webm",
                              poster=f"media/{mid}.jpg", w=ow, h=oh, duration=round(clip, 2),
                              taken_at=when.isoformat(timespec="minutes"), orig=f.name,
                              brightness=round(ImageStat.Stat(pim.convert("L")).mean[0] / 255, 2),
                              dominant="#%02x%02x%02x" % pim.resize((1, 1), Image.LANCZOS).getpixel((0, 0))))

    (proj / "media.json").write_text(json.dumps({"items": items}, ensure_ascii=False, indent=1), encoding="utf-8")

    # 总览图
    if items:
        cols, tw, th = 6, 300, 380
        rows = (len(items) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * tw, rows * (th + 34)), "#111")
        dr = ImageDraw.Draw(sheet)
        for i, it in enumerate(items):
            p = proj / (it.get("poster") or it["src"])
            im = ImageOps.fit(Image.open(p).convert("RGB"), (tw - 8, th - 8))
            x, y = (i % cols) * tw, (i // cols) * (th + 34)
            sheet.paste(im, (x + 4, y + 4))
            dr.text((x + 8, y + th + 6), f'{it["id"]}  {it["taken_at"][5:]}  {"VIDEO " + str(it["duration"]) + "s" if it["type"]=="video" else ""}', fill="#fff")
        sheet.save(proj / "contact.jpg", quality=85)
    print(f"✔ {n_p} 张照片 · {n_v} 段视频 → {proj/'media.json'}；总览图 {proj/'contact.jpg'}（EXIF/GPS 已移除）")


if __name__ == "__main__":
    sys.exit(main())
