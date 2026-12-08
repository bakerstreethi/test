const $$ = s => [...document.querySelectorAll(s)];
const cells = $$('.cell'), slides = $$('.slide'), deck = document.getElementById('deck');
const dots = $$('.ui i'), bgm = document.getElementById('bgm');
const TL = slides.map(s => ({ start: +s.dataset.start, dur: +s.dataset.dur, step: +s.dataset.step }));
const last = TL[TL.length - 1];
window.__tl = { total: last.start + last.dur, count: slides.length, slides: TL };
window.__music = MUSIC;
const root = document.documentElement.style;
const seekMode = location.search.includes('mode=seek');

/* ---------- 确定性时间轴：PNG 导出与视频录制共用 ---------- */
const settle = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
async function seekVideo(v, t) {
  if (!v.duration || isNaN(v.duration)) await new Promise(r => { v.addEventListener('loadedmetadata', r, { once: true }); setTimeout(r, 3000); });
  const d = v.duration || 1, tt = ((t % d) + d) % d;
  if (Math.abs(v.currentTime - tt) < 0.002) return;
  await new Promise(r => { const h = () => { v.removeEventListener('seeked', h); r(); }; v.addEventListener('seeked', h); v.currentTime = tt; setTimeout(r, 2000); });
}
async function show(i, lt, opacity) {
  const s = slides[i], c = cells[i], jobs = [];
  c.style.visibility = 'visible'; c.style.opacity = opacity; c.style.zIndex = i;
  if (!s.classList.contains('active')) s.classList.add('active');
  s.getAnimations({ subtree: true }).forEach(a => { a.pause(); a.currentTime = Math.max(lt, 0) * 1000; });
  s.querySelectorAll('video').forEach(v => { v.pause(); jobs.push(seekVideo(v, (+v.dataset.start || 0) + Math.max(lt, 0))); });
  return jobs;
}
function hide(i) { cells[i].style.visibility = 'hidden'; slides[i].classList.remove('active'); }
window.__seek = async t => {            // 视频：t 为全局秒
  let jobs = [];
  for (let i = 0; i < slides.length; i++) {
    const lt = t - TL[i].start;
    if (lt < -1e-6 || lt > TL[i].dur + 1e-6) { hide(i); continue; }
    jobs = jobs.concat(await show(i, lt, i > 0 ? Math.min(1, Math.max(0, lt / FADE)) : 1));
  }
  await Promise.all(jobs); await settle();
};
window.__seekSlide = async (i, lt) => { // PNG：只显示第 i 页的 lt 时刻
  let jobs = [];
  for (let j = 0; j < slides.length; j++) { if (j !== i) hide(j); }
  jobs = await show(i, lt, 1);
  await Promise.all(jobs); await settle();
};

/* ---------- 查看器 ---------- */
if (seekMode) { document.body.classList.add('seek'); root.setProperty('--s', 1); }
else {
  const fit = () => root.setProperty('--s', Math.min(innerWidth / 1080, innerHeight / 1920) * (innerWidth < 700 ? 1 : .96));
  fit(); addEventListener('resize', fit);
  let auto = false, timer = null, muted = false;
  const cur = () => Math.round(deck.scrollLeft / innerWidth);
  const go = i => cells[Math.max(0, Math.min(cells.length - 1, i))].scrollIntoView({ behavior: 'smooth', inline: 'center' });
  const upd = () => { document.getElementById('play').textContent = auto ? '⏸' : '▶'; };
  function schedule() {
    clearTimeout(timer); if (!auto) return;
    const i = cur();
    if (i >= cells.length - 1) { auto = false; upd(); return; }
    timer = setTimeout(() => go(i + 1), TL[i].step * 1000);
  }
  function setActive(i) {
    slides.forEach((s, j) => {
      const on = j === i; s.classList.toggle('active', on);
      s.querySelectorAll('video').forEach(v => { if (on) { v.currentTime = 0; v.play().catch(() => { }); } else v.pause(); });
    });
    dots.forEach((d, j) => d.classList.toggle('on', j === i));
    schedule();
  }
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) setActive(cells.indexOf(e.target)); }), { root: deck, threshold: .6 });
  cells.forEach(c => io.observe(c));
  const stopAuto = () => { auto = false; clearTimeout(timer); upd(); };
  ['touchstart', 'wheel', 'pointerdown'].forEach(ev => deck.addEventListener(ev, stopAuto, { passive: true }));
  addEventListener('keydown', e => { if (e.key === 'ArrowRight' || e.key === ' ') { stopAuto(); go(cur() + 1); } if (e.key === 'ArrowLeft') { stopAuto(); go(cur() - 1); } });
  document.querySelector('.nav.l').onclick = () => { stopAuto(); go(cur() - 1); };
  document.querySelector('.nav.r').onclick = () => { stopAuto(); go(cur() + 1); };
  document.getElementById('play').onclick = () => { auto = !auto; upd(); if (auto && cur() >= cells.length - 1) go(0); schedule(); };
  document.getElementById('snd').onclick = e => { muted = !muted; if (bgm) bgm.muted = muted; e.target.textContent = muted ? '🔇' : '🔊'; };
  document.getElementById('start').onclick = () => {
    document.getElementById('splash').style.display = 'none';
    if (bgm) { bgm.currentTime = MUSIC.start || 0; bgm.play().catch(() => { }); }
    auto = true; upd(); setActive(0);
  };
  upd();
}
