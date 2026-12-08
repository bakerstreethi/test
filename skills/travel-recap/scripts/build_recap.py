#!/usr/bin/env python3
"""recap.json (+ media.json) -> 多媒体翻页网页 index.html + caption.md

用法: python3 build_recap.py recap.json [--theme dusk|ink|fresh|hoo] [--out DIR]

页面是 1080x1920 竖版画布，一套时间轴驱动三种用途：
  * 网页：手机滑动/电脑方向键翻页，轻点开启音乐并自动播放
  * PNG：export_png.cjs 把每页定格成图（小红书/Instagram 轮播）
  * 视频：render_video.cjs 按时间轴逐帧录制并配上音乐
"""
import argparse, html, json, shutil, sys
from pathlib import Path

E = html.escape
FADE = 0.7  # 页间交叉淡入秒数

THEMES = {
    "dusk":  dict(bg1="#2b1d3a", bg2="#d9714f", fg="#fff6ec", muted="rgba(255,246,236,.75)", accent="#ffd37a", card="rgba(255,255,255,.14)"),
    "ink":   dict(bg1="#0e1116", bg2="#232a36", fg="#f3efe6", muted="rgba(243,239,230,.68)", accent="#e8c27a", card="rgba(255,255,255,.09)"),
    "fresh": dict(bg1="#f4f1e8", bg2="#cfe3d4", fg="#1f2d27", muted="rgba(31,45,39,.68)", accent="#2f7d5b", card="rgba(255,255,255,.7)"),
    "hoo":   dict(bg1="#261A55", bg2="#5237A0", fg="#ffffff", muted="rgba(255,255,255,.74)", accent="#D8F36A", card="rgba(255,255,255,.14)"),
}

LIMITS = {"title": 12, "subtitle": 20, "tagline": 16, "day.title": 10, "day.summary": 56, "day.highlight": 18,
          "hl.title": 12, "hl.story": 50, "meaning.headline": 22, "meaning.body": 90, "praise": 28,
          "closing.line": 14, "caption": 12, "dedication": 16}
warnings = []
MEDIA = {}


def chk(key, text, where=""):
    if text and len(text) > LIMITS[key]:
        warnings.append(f"[太长] {where or key}: {len(text)} 字 > 建议 {LIMITS[key]} 字 →「{text[:18]}…」")
    return text or ""


# ---- 媒体 ------------------------------------------------------------------
def norm(spec):
    """['p01', {'id':'v02','caption':'..'}] -> [(item, caption)]"""
    out = []
    for s in spec or []:
        mid, cap = (s, "") if isinstance(s, str) else (s.get("id"), s.get("caption", ""))
        if mid not in MEDIA:
            warnings.append(f"[缺素材] media.json 里没有 {mid}")
            continue
        out.append((MEDIA[mid], chk("caption", cap, f"{mid}.caption")))
    return out


def tag(it, kb=None, cls="m"):
    """img 或 video。kb: 'a'/'b' 用 Ken Burns 缓慢推拉（视频本身在动，不加）"""
    if it["type"] == "video":
        return (f'<video class="{cls}" muted playsinline loop preload="auto" poster="{it["poster"]}" data-start="0">'
                f'<source src="{it["src"]}" type="video/mp4"><source src="{it["webm"]}" type="video/webm"></video>')
    k = f" kb{kb}" if kb else ""
    return f'<img class="{cls}{k}" src="{it["src"]}" alt="">'


def chars(text, d0=0.0, step=0.07):
    out = []
    for i, c in enumerate(text):
        out.append(" " if c == " " else f'<span class="ch" style="--d:{d0 + i * step:.2f}s">{E(c)}</span>')
    return "".join(out)


def rv(d=0.0):
    return f' style="--d:{d:.2f}s"'


def S(name, inner, cls="", bg=None, target=3.6):
    return dict(name=name, inner=inner, cls=cls, bg=bg, target=target)


# ---- 页面 ------------------------------------------------------------------
def s_cover(r, idx):
    m = norm([r["cover_media"]]) if r.get("cover_media") else []
    bg = tag(m[0][0], "a") if m else None
    meta = " · ".join(x for x in [r.get("dates"), r.get("travelers")] if x)
    ded = f'<div class="ded rv"{rv(2.4)}>献给 {E(chk("dedication", r["dedication"], "dedication"))}</div>' if r.get("dedication") else ""
    inner = f'''
      <div class="eyebrow rv"{rv(0.1)}>TRAVEL RECAP</div>
      <div class="grow"></div>
      <div class="tagline rv"{rv(0.5)}>{E(chk("tagline", r.get("tagline"), "tagline"))}</div>
      <h1 class="cover-title">{chars(chk("title", r["title"], "title"), 0.8)}</h1>
      <div class="sub rv"{rv(1.6)}>{E(chk("subtitle", r.get("subtitle"), "subtitle"))}</div>
      <div class="rule rv"{rv(1.9)}></div>
      <div class="meta rv"{rv(2.1)}>{E(meta)}</div>{ded}
      <div class="swipe rv"{rv(2.8)}>向左滑动 →</div>'''
    return S("cover", inner, "cover", bg, 4.8)


def s_stats(r, idx):
    cells = []
    for i, s in enumerate(r.get("stats", [])[:4]):
        v = str(s["value"])
        val = (f'<div class="num count" style="--to:{v};--d:{0.5+i*0.25:.2f}s"></div>' if v.isdigit()
               else f'<div class="num">{E(v)}</div>')
        cells.append(f'<div class="stat rv"{rv(0.3+i*0.25)}>{val}<div class="lab">{E(s["label"])}</div></div>')
    inner = f'''<div class="eyebrow rv">THE TRIP IN NUMBERS</div>
      <h2 class="rv"{rv(0.15)}>这趟旅行，<br>用数字说</h2><div class="stats">{"".join(cells)}</div>'''
    return S("stats", inner, "", None, 3.8)


def s_route(r, idx):
    stops = r.get("route", [])[:7]
    n = len(stops)
    W, H = 888, 1080
    pts = [((190 if i % 2 == 0 else 698), 90 + (i * (H - 180) / max(n - 1, 1))) for i in range(n)]
    d = ""
    for i, (x, y) in enumerate(pts):
        if i == 0:
            d += f"M{x},{y} "
        else:
            px, py = pts[i - 1]
            my = (py + y) / 2
            d += f"C{px},{my} {x},{my} {x},{y} "
    marks = ""
    for i, ((x, y), s) in enumerate(zip(pts, stops)):
        right = x < W / 2
        tx, anchor = (x + 50, "start") if right else (x - 50, "end")
        dl = 0.5 + i * (1.6 / max(n, 1))
        marks += (f'<g class="stop" style="--d:{dl:.2f}s"><circle cx="{x}" cy="{y}" r="26" class="dot"/>'
                  f'<text x="{x}" y="{y+9}" text-anchor="middle" class="dotn">{i+1}</text>'
                  f'<text x="{tx}" y="{y-2}" text-anchor="{anchor}" class="stopname">{E(s["name"])}</text>'
                  f'<text x="{tx}" y="{y+44}" text-anchor="{anchor}" class="stopnote">{E(s.get("note",""))}</text></g>')
    inner = f'''<div class="eyebrow rv">THE ROUTE</div><h2 class="rv"{rv(0.15)}>一路<br>走过的地方</h2>
      <svg class="route" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
        <defs><mask id="rm"><path d="{d}" pathLength="1" class="reveal"/></mask></defs>
        <path d="{d}" class="path" mask="url(#rm)"/>{marks}</svg>'''
    return S("route", inner, "", None, 4.2)


POL = {  # 拍立得摆位：(x, y, 旋转, 宽, 图高)；整组必须落在 y<1000，下面要给标题和文字留位置
    2: [(70, 110, -5, 440, 500), (560, 300, 4, 440, 500)],
    3: [(40, 100, -6, 370, 400), (650, 140, 5, 370, 400), (390, 430, -2, 370, 400)],
    4: [(80, 100, -5, 370, 380), (640, 130, 4, 370, 380), (110, 500, 3, 370, 380), (620, 520, -4, 370, 380)],
}


def pols(ms):
    ms = ms[:4]
    out = ""
    for i, ((it, cap), (x, y, rot, w, h)) in enumerate(zip(ms, POL[len(ms)])):
        out += (f'<div class="pol" style="--x:{x}px;--y:{y}px;--r:{rot}deg;--w:{w}px;--h:{h}px;--d:{0.3+i*0.35:.2f}s">'
                f'<div class="ph">{tag(it, "a" if i % 2 == 0 else "b")}</div><div class="cap">{E(cap)}</div></div>')
    return f'<div class="pols">{out}</div>'


def s_day(r, idx, d):
    ms = norm(d.get("media"))
    bg, extra, cls, target = None, "", "day", 4.2
    if len(ms) == 1:
        bg = tag(ms[0][0], "a" if idx % 2 else "b")
    elif len(ms) >= 2:
        extra, cls, target = pols(ms), "day polaroids", 4.8
    pol = len(ms) >= 2
    head = f'DAY {int(d["day"]):02d} · {E(d.get("date",""))}' + (f' · {E(d.get("city",""))}' if pol else "")
    city = "" if pol else f'<div class="city rv"{rv(0.15)}>{E(d.get("city",""))}</div>'
    top = f'<div class="eyebrow rv">{head}</div>'
    text = f'''{("" if pol else top)}
      {city}<div class="grow"></div>{(top + '<div style="height:10px"></div>') if pol else ""}
      <h2 class="daytitle">{chars(chk("day.title", d["title"], f"day{d['day']}.title"), 0.45)}</h2>
      <p class="summary rv"{rv(1.2)}>{E(chk("day.summary", d.get("summary"), f"day{d['day']}.summary"))}</p>
      <ul class="hl">{"".join(f'<li class="rv"{rv(1.6+i*0.25)}>{E(chk("day.highlight", h, "day%d.highlight" % d["day"]))}</li>' for i, h in enumerate(d.get("highlights", [])[:3]))}</ul>'''
    s = S(f"day-{int(d['day']):02d}", extra + text, cls, bg, d.get("dur", target))
    return s


def s_highlight(r, idx, i, h):
    ms = norm(h.get("media"))
    bg = tag(ms[0][0], "b" if i % 2 else "a") if ms else None
    big = "" if ms else f'<div class="bignum rv">{i}</div>'
    inner = f'''<div class="eyebrow rv">HIGHLIGHT {i}/3 · DAY {int(h.get("day",0)):02d}</div>{big}<div class="grow"></div>
      <h2 class="hltitle">{chars(chk("hl.title", h["title"], f"highlight{i}.title"), 0.4)}</h2>
      <p class="story rv"{rv(1.2)}>“{E(chk("hl.story", h["story"], f"highlight{i}.story"))}”</p>'''
    return S(f"highlight-{i}", inner, "highlight", bg, h.get("dur", 4.2))


def s_meaning(r, idx):
    m = r.get("meaning", {})
    ms = norm(m.get("media"))[:3]
    strip = ""
    if ms:
        strip = '<div class="strip">' + "".join(
            f'<div class="sp" style="--r:{rot}deg;--d:{0.3+i*0.2:.2f}s">{tag(it, "a" if i % 2 == 0 else "b")}</div>'
            for i, ((it, _), rot) in enumerate(zip(ms, (-3, 2, -2)))) + "</div>"
    pr = "".join(f'<li class="rv"{rv(1.8+i*0.3)}>{E(chk("praise", p, "praise"))}</li>' for i, p in enumerate(r.get("praise", [])[:4]))
    inner = f'''<div class="eyebrow rv">WHAT IT MEANT</div>{strip}
      <h2 class="mh rv"{rv(0.4)}>{E(chk("meaning.headline", m.get("headline"), "meaning.headline"))}</h2>
      <p class="mbody rv"{rv(0.9)}>{E(chk("meaning.body", m.get("body"), "meaning.body"))}</p>
      <div class="praise-h rv"{rv(1.5)}>值得称道</div><ul class="praise">{pr}</ul>'''
    return S("meaning", inner, "meaning" + (" withstrip" if ms else ""), None, 6.0)


def s_closing(r, idx, wall_items):
    c = r.get("closing", {})
    wall = ""
    if wall_items:
        cells = ""
        for i in range(9):
            it = wall_items[i % len(wall_items)]
            cells += f'<div class="wc" style="--d:{0.1+i*0.12:.2f}s">{tag(it, "a" if i % 2 else "b")}</div>'
        wall = f'<div class="wall">{cells}</div>'
    inner = f'''<div class="grow"></div>
      <h1 class="closing rv"{rv(0.9)}>{E(chk("closing.line", c.get("line", "下一站，等你"), "closing.line"))}</h1>
      <div class="rule rv"{rv(1.3)}></div><div class="meta rv"{rv(1.5)}>{E(c.get("signature", ""))}</div><div class="grow"></div>'''
    return S("closing", inner, "closing", wall or None, 6.0)


CSS = open(Path(__file__).with_name("recap.css"), encoding="utf-8").read()
JS = open(Path(__file__).with_name("recap.js"), encoding="utf-8").read()


def caption_md(r):
    c = r.get("caption", {})
    out = [f"# 发布文案 · {r['title']}\n"]
    if c.get("xiaohongshu"):
        x = c["xiaohongshu"]
        out += ["## 小红书", f"**标题**：{x.get('title','')}\n", x.get("body", ""), "", " ".join(x.get("tags", [])), ""]
    if c.get("instagram"):
        i = c["instagram"]
        out += ["## Instagram", i.get("body", ""), "", " ".join(i.get("tags", [])), ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recap")
    ap.add_argument("--theme", default=None, choices=THEMES.keys())
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    src = Path(a.recap).resolve()
    r = json.loads(src.read_text(encoding="utf-8"))
    base = src.parent
    out = Path(a.out).resolve() if a.out else base
    out.mkdir(parents=True, exist_ok=True)

    mj = base / "media.json"
    if mj.exists():
        for it in json.loads(mj.read_text(encoding="utf-8"))["items"]:
            MEDIA[it["id"]] = it
        if out != base and (base / "media").exists():
            shutil.copytree(base / "media", out / "media", dirs_exist_ok=True)

    theme = a.theme or r.get("theme") or "dusk"

    S_ = [s_cover(r, 0)]
    if r.get("stats"):
        S_.append(s_stats(r, 1))
    if r.get("route"):
        S_.append(s_route(r, 2))
    for d in r.get("days", [])[:7]:
        S_.append(s_day(r, len(S_), d))
    for i, h in enumerate(r.get("highlights", [])[:3], 1):
        S_.append(s_highlight(r, len(S_), i, h))
    if r.get("meaning"):
        S_.append(s_meaning(r, len(S_)))

    # 回忆墙：优先用被分配过的素材，保持出现顺序，最多 9 张
    used, seen = [], set()
    for blk in [r.get("cover_media")] if r.get("cover_media") else []:
        pass
    for blk in r.get("days", []) + r.get("highlights", []):
        for s in blk.get("media", []):
            mid = s if isinstance(s, str) else s["id"]
            if mid in MEDIA and mid not in seen:
                seen.add(mid)
                used.append(MEDIA[mid])
    S_.append(s_closing(r, len(S_), used[:9]))

    # 时间轴：每页前进一步 step（对齐节拍），页面存活 = step + 淡入时间
    music = r.get("music") or {}
    bpm = music.get("bpm")
    beat = 60.0 / bpm if bpm else None
    t, parts = 0.0, []
    for i, s in enumerate(S_):
        step = max(1, round(s["target"] / beat)) * beat if beat else s["target"]
        dur = step + (FADE if i < len(S_) - 1 else 0)
        bg = ""
        if s["bg"]:
            bg = f'<div class="bg">{s["bg"]}</div><div class="shade"></div>'
        cls = s["cls"] + (" has-bg" if s["bg"] else "")
        parts.append(
            f'<div class="cell"><div class="frame"><section class="slide {cls}" data-name="{s["name"]}" '
            f'data-start="{t:.3f}" data-dur="{dur:.3f}" data-step="{step:.3f}" style="--dur:{dur:.2f}s">'
            f'{bg}<div class="orb o1"></div><div class="orb o2"></div><div class="leak"></div><div class="grain"></div>'
            f'<div class="content">{s["inner"]}</div></section></div></div>')
        t += step

    mfile = None
    if music.get("file"):
        mp = base / music["file"]
        if mp.exists():
            (out / "media").mkdir(exist_ok=True)
            if mp.resolve() != (out / "media" / mp.name).resolve():
                shutil.copy(mp, out / "media" / mp.name)
            mfile = f"media/{mp.name}"
        else:
            warnings.append(f"[缺音乐] 找不到 {music['file']}")
    mj_ = json.dumps({"src": mfile, "start": music.get("start", 0), "title": music.get("title", "")}, ensure_ascii=False)

    var = ";".join(f"--{k}:{v}" for k, v in THEMES[theme].items())
    dots = "".join("<i></i>" for _ in S_)
    audio = f'<audio id="bgm" src="{mfile}" loop preload="auto"></audio>' if mfile else ""
    doc = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="robots" content="noindex,nofollow">
<title>{E(r["title"])} · 旅行回顾</title>
<style>:root{{{var}}}{CSS}</style></head>
<body><div class="deck" id="deck">{"".join(parts)}</div>{audio}
<button class="nav l">‹</button><button class="nav r">›</button>
<div class="ui">{dots}</div>
<div class="ctl"><button id="play">⏸</button><button id="snd">🔊</button></div>
<div id="splash"><div class="sp-t">{E(r["title"])}</div><div class="sp-s">{E(r.get("subtitle",""))}</div>
<button id="start">{"▶ 轻点开启音乐与动画" if mfile else "▶ 开始观看"}</button></div>
<script>const MUSIC={mj_},FADE={FADE};{JS}</script></body></html>'''
    (out / "index.html").write_text(doc, encoding="utf-8")
    (out / "caption.md").write_text(caption_md(r), encoding="utf-8")

    n_media = sum(1 for p in parts if "<img" in p or "<video" in p)
    print(f"✔ {len(S_)} 页 · {t + 0:.1f}s · 主题 {theme} · {'BPM %s 对拍' % bpm if bpm else '固定节奏'} → {out/'index.html'}")
    for w in warnings:
        print("⚠", w)
    if warnings:
        print("→ 请处理上述提示后重新生成。")


if __name__ == "__main__":
    sys.exit(main())
