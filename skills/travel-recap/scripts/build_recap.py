#!/usr/bin/env python3
"""recap.json -> 单文件翻页 HTML（1080x1920 竖版画布）+ caption.md

用法: python3 build_recap.py recap.json [--theme dusk|ink|fresh|hoo] [--out DIR]

页面画布固定 1080x1920：网页翻页、PNG 导出、视频共用同一套排版。
"""
import argparse, base64, html, json, mimetypes, sys
from pathlib import Path

E = html.escape

# ---- 主题 -----------------------------------------------------------------
THEMES = {
    # bg1/bg2 渐变底，fg 正文，muted 次要文字，accent 强调，card 卡片底
    "dusk":  dict(bg1="#2b1d3a", bg2="#d9714f", fg="#fff6ec", muted="rgba(255,246,236,.72)",
                  accent="#ffd37a", card="rgba(255,255,255,.12)"),
    "ink":   dict(bg1="#0e1116", bg2="#232a36", fg="#f3efe6", muted="rgba(243,239,230,.65)",
                  accent="#e8c27a", card="rgba(255,255,255,.07)"),
    "fresh": dict(bg1="#f4f1e8", bg2="#cfe3d4", fg="#1f2d27", muted="rgba(31,45,39,.65)",
                  accent="#2f7d5b", card="rgba(255,255,255,.65)"),
    "hoo":   dict(bg1="#261A55", bg2="#5237A0", fg="#ffffff", muted="rgba(255,255,255,.72)",
                  accent="#D8F36A", card="rgba(255,255,255,.12)"),
}

# ---- 文字长度上限（固定画布，溢出就是瑕疵）-----------------------------------
LIMITS = {
    "title": 12, "subtitle": 20, "tagline": 16,
    "day.title": 10, "day.summary": 56, "day.highlight": 18,
    "hl.title": 12, "hl.story": 50,
    "meaning.headline": 22, "meaning.body": 90, "praise": 28,
    "closing.line": 14,
}
warnings = []


def chk(key, text, where=""):
    if text and len(text) > LIMITS[key]:
        warnings.append(f"[太长] {where or key}: {len(text)} 字 > 建议 {LIMITS[key]} 字 →「{text[:18]}…」")
    return text or ""


def photo_uri(p, base):
    if not p:
        return None
    f = (base / p).resolve()
    if not f.exists():
        warnings.append(f"[缺图] 找不到图片 {p}")
        return None
    mt = mimetypes.guess_type(f.name)[0] or "image/jpeg"
    return f"data:{mt};base64," + base64.b64encode(f.read_bytes()).decode()


# ---- 各页面 ----------------------------------------------------------------
def slide(name, inner, photo=None, cls=""):
    ph = ""
    if photo:
        ph = f'<div class="photo" style="background-image:url({photo})"></div><div class="shade"></div>'
        cls += " has-photo"
    return (f'<section class="slide {cls}" data-name="{name}">{ph}'
            f'<div class="orb o1"></div><div class="orb o2"></div>'
            f'<div class="content">{inner}</div></section>')


def s_cover(r, base):
    ph = photo_uri(r.get("cover_photo"), base)
    meta = " · ".join(x for x in [r.get("dates"), r.get("travelers")] if x)
    inner = f'''
      <div class="eyebrow">TRAVEL RECAP</div>
      <div class="grow"></div>
      <div class="tagline">{E(chk("tagline", r.get("tagline"), "tagline"))}</div>
      <h1 class="cover-title">{E(chk("title", r["title"], "title"))}</h1>
      <div class="sub">{E(chk("subtitle", r.get("subtitle"), "subtitle"))}</div>
      <div class="rule"></div>
      <div class="meta">{E(meta)}</div>
      <div class="swipe">向左滑动 →</div>'''
    return slide("cover", inner, ph, "cover")


def s_stats(r, base):
    items = r.get("stats", [])[:4]
    cells = "".join(f'<div class="stat"><div class="num">{E(str(s["value"]))}</div>'
                    f'<div class="lab">{E(s["label"])}</div></div>' for s in items)
    inner = f'''
      <div class="eyebrow">THE TRIP IN NUMBERS</div>
      <h2>这趟旅行，<br>用数字说</h2>
      <div class="stats">{cells}</div>'''
    return slide("stats", inner)


def s_route(r, base):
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
        tx = x + 50 if right else x - 50
        anchor = "start" if right else "end"
        marks += (f'<circle cx="{x}" cy="{y}" r="26" class="dot"/>'
                  f'<text x="{x}" y="{y+9}" text-anchor="middle" class="dotn">{i+1}</text>'
                  f'<text x="{tx}" y="{y-2}" text-anchor="{anchor}" class="stopname">{E(s["name"])}</text>'
                  f'<text x="{tx}" y="{y+44}" text-anchor="{anchor}" class="stopnote">{E(s.get("note",""))}</text>')
    inner = f'''
      <div class="eyebrow">THE ROUTE</div>
      <h2>一路<br>走过的地方</h2>
      <svg class="route" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
        <path d="{d}" class="path"/>{marks}</svg>'''
    return slide("route", inner)


def s_day(r, base, d):
    ph = photo_uri(d.get("photo"), base)
    hl = "".join(f'<li>{E(chk("day.highlight", h, f"day{d["day"]}.highlight"))}</li>'
                 for h in d.get("highlights", [])[:3])
    inner = f'''
      <div class="eyebrow">DAY {int(d["day"]):02d} · {E(d.get("date",""))}</div>
      <div class="city">{E(d.get("city",""))}</div>
      <div class="grow"></div>
      <h2 class="daytitle">{E(chk("day.title", d["title"], f"day{d['day']}.title"))}</h2>
      <p class="summary">{E(chk("day.summary", d.get("summary"), f"day{d['day']}.summary"))}</p>
      <ul class="hl">{hl}</ul>'''
    return slide(f"day-{int(d['day']):02d}", inner, ph, "day")


def s_highlight(r, base, i, h):
    ph = photo_uri(h.get("photo"), base)
    inner = f'''
      <div class="eyebrow">HIGHLIGHT {i}/3 · DAY {int(h.get("day",0)):02d}</div>
      <div class="bignum">{i}</div>
      <div class="grow"></div>
      <h2 class="hltitle">{E(chk("hl.title", h["title"], f"highlight{i}.title"))}</h2>
      <p class="story">“{E(chk("hl.story", h["story"], f"highlight{i}.story"))}”</p>'''
    return slide(f"highlight-{i}", inner, ph, "highlight")


def s_meaning(r, base):
    m = r.get("meaning", {})
    pr = "".join(f'<li>{E(chk("praise", p, "praise"))}</li>' for p in r.get("praise", [])[:4])
    inner = f'''
      <div class="eyebrow">WHAT IT MEANT</div>
      <h2 class="mh">{E(chk("meaning.headline", m.get("headline"), "meaning.headline"))}</h2>
      <p class="mbody">{E(chk("meaning.body", m.get("body"), "meaning.body"))}</p>
      <div class="praise-h">值得称道</div>
      <ul class="praise">{pr}</ul>'''
    return slide("meaning", inner)


def s_closing(r, base):
    c = r.get("closing", {})
    inner = f'''
      <div class="grow"></div>
      <h1 class="closing">{E(chk("closing.line", c.get("line", "下一站，等你"), "closing.line"))}</h1>
      <div class="rule"></div>
      <div class="meta">{E(c.get("signature", ""))}</div>
      <div class="grow"></div>'''
    return slide("closing", inner, None, "closing")


# ---- CSS / JS --------------------------------------------------------------
CSS = """
*{box-sizing:border-box;margin:0;padding:0}
:root{--s:1}
body{background:#111;font-family:"Noto Sans CJK SC","PingFang SC","Source Han Sans SC","Microsoft YaHei","WenQuanYi Zen Hei",sans-serif}
.serif,h1,h2{font-family:"Noto Serif CJK SC","Noto Serif SC","Source Han Serif SC","Songti SC","STSong","WenQuanYi Zen Hei",serif}
.deck{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;width:100vw;height:100vh;scrollbar-width:none}
.deck::-webkit-scrollbar{display:none}
.cell{flex:0 0 100vw;height:100vh;scroll-snap-align:center;display:flex;align-items:center;justify-content:center}
.frame{width:calc(1080px*var(--s));height:calc(1920px*var(--s));position:relative;overflow:hidden;border-radius:calc(28px*var(--s));box-shadow:0 20px 60px rgba(0,0,0,.5)}
.frame .slide{transform:scale(var(--s));transform-origin:0 0}
.ui{position:fixed;bottom:14px;left:0;right:0;display:flex;justify-content:center;gap:8px;pointer-events:none}
.ui i{width:8px;height:8px;border-radius:50%;background:rgba(255,255,255,.3);transition:.2s}
.ui i.on{background:#fff;width:22px;border-radius:8px}
.nav{position:fixed;top:50%;transform:translateY(-50%);font-size:34px;color:#fff;opacity:.55;background:none;border:0;cursor:pointer;padding:20px}
.nav.l{left:8px}.nav.r{right:8px}
@media (max-width:700px){.nav{display:none}}
body.export{background:none}
body.export .deck{display:block;overflow:visible;width:auto;height:auto}
body.export .cell{display:block;width:auto;height:auto}
body.export .frame{width:1080px;height:1920px;border-radius:0;box-shadow:none}
body.export .frame .slide{transform:none}
body.export .ui,body.export .nav{display:none}

.slide{width:1080px;height:1920px;position:relative;overflow:hidden;color:var(--fg);
  background:linear-gradient(165deg,var(--bg1) 0%,var(--bg2) 100%)}
.content{position:relative;z-index:3;height:100%;display:flex;flex-direction:column;padding:150px 96px 130px}
.grow{flex:1}
.orb{position:absolute;border-radius:50%;filter:blur(2px);z-index:1}
.o1{width:760px;height:760px;right:-260px;top:-200px;background:radial-gradient(circle,var(--accent) 0%,transparent 68%);opacity:.28}
.o2{width:620px;height:620px;left:-240px;bottom:-180px;background:radial-gradient(circle,var(--accent) 0%,transparent 70%);opacity:.16}
.photo{position:absolute;inset:0;background-size:cover;background-position:center;z-index:1}
.shade{position:absolute;inset:0;z-index:2;background:linear-gradient(180deg,rgba(0,0,0,.35) 0%,rgba(0,0,0,.05) 35%,rgba(0,0,0,.72) 100%)}
.has-photo{color:#fff}
.has-photo .orb{display:none}
.eyebrow{font-size:30px;letter-spacing:.32em;color:var(--accent);font-weight:600}
h1,h2,.story,.summary,.mbody{text-wrap:balance}
h1,h2{font-weight:700;line-height:1.15}
h2{font-size:96px;margin-top:44px}
.rule{width:120px;height:6px;background:var(--accent);border-radius:3px;margin:48px 0 36px}
.meta{font-size:36px;color:var(--muted);letter-spacing:.06em}

.cover-title{font-size:200px;letter-spacing:.04em;line-height:1.05}
.tagline{font-size:48px;color:var(--accent);margin-bottom:36px;letter-spacing:.1em}
.sub{font-size:48px;margin-top:40px;color:var(--fg);opacity:.92}
.swipe{margin-top:120px;font-size:30px;color:var(--muted);letter-spacing:.2em}

.stats{display:grid;grid-template-columns:1fr 1fr;gap:36px;margin-top:100px}
.stat{background:var(--card);border-radius:36px;padding:70px 50px;min-height:420px;display:flex;flex-direction:column;justify-content:center;backdrop-filter:blur(6px)}
.num{font-family:"Noto Serif CJK SC","WenQuanYi Zen Hei",serif;font-size:170px;font-weight:700;line-height:1;color:var(--accent)}
.lab{font-size:42px;margin-top:26px;line-height:1.3}

.route{margin-top:80px;align-self:center;overflow:visible}
.path{fill:none;stroke:var(--accent);stroke-width:5;stroke-dasharray:4 18;stroke-linecap:round;opacity:.9}
.dot{fill:var(--accent)}
.dotn{font-size:28px;font-weight:700;fill:var(--bg1)}
.stopname{font-size:60px;font-weight:700;fill:var(--fg);font-family:"Noto Serif CJK SC","WenQuanYi Zen Hei",serif}
.stopnote{font-size:34px;fill:var(--fg);opacity:.7}

.city{font-size:120px;margin-top:40px;font-family:"Noto Serif CJK SC","WenQuanYi Zen Hei",serif;font-weight:700;opacity:.95;line-height:1.1}
.daytitle{font-size:132px;margin-top:0}
.summary{font-size:44px;line-height:1.6;margin-top:46px;color:var(--fg);opacity:.92}
.hl{list-style:none;margin-top:56px;display:flex;flex-direction:column;gap:20px}
.hl li{font-size:40px;padding:26px 36px;border-radius:24px;background:var(--card);backdrop-filter:blur(6px);display:flex;align-items:center;gap:22px}
.hl li::before{content:"";width:16px;height:16px;border-radius:50%;background:var(--accent);flex:none}

.bignum{font-family:"Noto Serif CJK SC","WenQuanYi Zen Hei",serif;font-size:700px;line-height:.8;color:var(--accent);opacity:.9;margin-top:90px;font-weight:700}
.hltitle{font-size:112px;margin-top:0}
.story{font-size:48px;line-height:1.6;margin-top:50px;font-family:"Noto Serif CJK SC","WenQuanYi Zen Hei",serif}

.mh{font-size:104px}
.mbody{font-size:44px;line-height:1.7;margin-top:56px;opacity:.92}
.praise-h{margin-top:80px;font-size:34px;letter-spacing:.3em;color:var(--accent);font-weight:600}
.praise{list-style:none;margin-top:30px;display:flex;flex-direction:column;gap:18px}
.praise li{font-size:40px;line-height:1.4;padding:24px 34px;border-radius:24px;background:var(--card);backdrop-filter:blur(6px);display:flex;gap:20px}
.praise li::before{content:"✓";color:var(--accent);font-weight:700;flex:none}

.closing{font-size:120px;text-align:center;letter-spacing:.06em}
.closing + .rule{align-self:center}
.slide.closing .meta{text-align:center}
"""

JS = """
const deck=document.getElementById('deck'),cells=[...document.querySelectorAll('.cell')],dots=[...document.querySelectorAll('.ui i')];
function fit(){const s=Math.min(innerWidth/1080,innerHeight/1920)*(innerWidth<700?1:.96);document.documentElement.style.setProperty('--s',s)}
if(location.search.includes('export=1')){document.body.classList.add('export');document.documentElement.style.setProperty('--s',1)}
else{fit();addEventListener('resize',fit)}
function go(i){i=Math.max(0,Math.min(cells.length-1,i));cells[i].scrollIntoView({behavior:'smooth',inline:'center'})}
function cur(){return Math.round(deck.scrollLeft/innerWidth)}
deck.addEventListener('scroll',()=>{const c=cur();dots.forEach((d,i)=>d.classList.toggle('on',i===c))});
addEventListener('keydown',e=>{if(e.key==='ArrowRight'||e.key===' ')go(cur()+1);if(e.key==='ArrowLeft')go(cur()-1)});
document.querySelector('.nav.l').onclick=()=>go(cur()-1);document.querySelector('.nav.r').onclick=()=>go(cur()+1);
dots[0]&&dots[0].classList.add('on');
"""


def caption_md(r):
    c = r.get("caption", {})
    out = [f"# 发布文案 · {r['title']}\n"]
    x = c.get("xiaohongshu")
    if x:
        out += ["## 小红书", f"**标题**：{x.get('title','')}\n", x.get("body", ""), "", " ".join(x.get("tags", [])), ""]
    i = c.get("instagram")
    if i:
        out += ["## Instagram", i.get("body", ""), "", " ".join(i.get("tags", [])), ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("recap")
    ap.add_argument("--theme", default=None, choices=THEMES.keys())
    ap.add_argument("--out", default=None, help="输出目录，默认与 recap.json 同目录")
    a = ap.parse_args()

    src = Path(a.recap).resolve()
    r = json.loads(src.read_text(encoding="utf-8"))
    base = src.parent
    out = Path(a.out).resolve() if a.out else base
    out.mkdir(parents=True, exist_ok=True)
    theme = a.theme or r.get("theme") or "dusk"
    t = THEMES[theme]

    slides = [s_cover(r, base)]
    if r.get("stats"):
        slides.append(s_stats(r, base))
    if r.get("route"):
        slides.append(s_route(r, base))
    for d in r.get("days", [])[:7]:
        slides.append(s_day(r, base, d))
    for i, h in enumerate(r.get("highlights", [])[:3], 1):
        slides.append(s_highlight(r, base, i, h))
    if r.get("meaning"):
        slides.append(s_meaning(r, base))
    slides.append(s_closing(r, base))

    cells = "".join(f'<div class="cell"><div class="frame">{s}</div></div>' for s in slides)
    dots = "".join("<i></i>" for _ in slides)
    var = ";".join(f"--{k}:{v}" for k, v in t.items())
    doc = f'''<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{E(r["title"])} · 旅行回顾</title>
<style>:root{{{var}}}{CSS}</style></head>
<body><div class="deck" id="deck">{cells}</div>
<button class="nav l">‹</button><button class="nav r">›</button><div class="ui">{dots}</div>
<script>{JS}</script></body></html>'''
    (out / "index.html").write_text(doc, encoding="utf-8")
    (out / "caption.md").write_text(caption_md(r), encoding="utf-8")

    print(f"✔ {len(slides)} 页 · 主题 {theme} → {out/'index.html'}")
    for w in warnings:
        print("⚠", w)
    if warnings:
        print("→ 请精简上述文案后重新生成，避免固定画布内文字溢出。")


if __name__ == "__main__":
    sys.exit(main())
