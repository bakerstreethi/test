#!/usr/bin/env node
// 把网页里的动画（照片推拉、文字出现、视频片段、转场）按时间轴逐帧录制，并混入背景音乐 -> 竖版 MP4
// 用法: node render_video.cjs index.html out.mp4 [--fps 30] [--draft] [--music file] [--no-music]
//   --draft  快速预览（15fps、720x1280、低码率），确认效果再出正式版
// 依赖: Playwright(Chromium) + ffmpeg。素材里的视频用 webm 版逐帧定位（Playwright 自带的 Chromium 不含 H.264）。
const { chromium } = require('playwright');
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');

const argv = process.argv.slice(2);
const [html, out] = argv;
const opt = (k, d) => { const i = argv.indexOf(k); return i > 0 ? argv[i + 1] : d; };
const draft = argv.includes('--draft');
const fps = Number(opt('--fps', draft ? 15 : 30));
if (!html || !out) { console.error('用法: node render_video.cjs index.html out.mp4 [--fps 30] [--draft] [--music f] [--no-music]'); process.exit(1); }

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  await page.goto('file://' + path.resolve(html) + '?mode=seek');
  await page.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => { }))); });
  const { total } = await page.evaluate(() => window.__tl);
  const music = await page.evaluate(() => window.__music);
  let mfile = argv.includes('--no-music') ? null : (opt('--music', null) || (music.src ? path.join(path.dirname(path.resolve(html)), music.src) : null));
  if (mfile && !fs.existsSync(mfile)) { console.warn('⚠ 找不到音乐', mfile); mfile = null; }

  const args = ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(fps), '-c:v', 'mjpeg', '-i', '-'];
  if (mfile) args.push('-stream_loop', '-1', '-ss', String(music.start || 0), '-i', mfile);
  args.push('-t', total.toFixed(3));
  args.push('-vf', draft ? 'scale=720:1280' : 'null');
  args.push('-c:v', 'libx264', '-preset', draft ? 'veryfast' : 'medium', '-crf', draft ? '28' : '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart');
  if (mfile) args.push('-af', `afade=t=in:d=0.6,afade=t=out:st=${Math.max(total - 2.5, 0).toFixed(2)}:d=2.5`, '-c:a', 'aac', '-b:a', '192k');
  args.push(out);
  const ff = spawn('ffmpeg', args, { stdio: ['pipe', 'inherit', 'inherit'] });
  const done = new Promise((res, rej) => { ff.on('close', c => c === 0 ? res() : rej(new Error('ffmpeg 退出码 ' + c))); });

  const n = Math.ceil(total * fps);
  const t0 = Date.now();
  for (let f = 0; f < n; f++) {
    await page.evaluate(t => window.__seek(t), f / fps);
    const buf = await page.screenshot({ type: 'jpeg', quality: draft ? 80 : 93 });
    if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
    if (f % (fps * 5) === 0) console.log(`  ${(f / fps).toFixed(0)}s / ${total.toFixed(0)}s · ${((Date.now() - t0) / 1000).toFixed(0)}s elapsed`);
  }
  ff.stdin.end();
  await done;
  await browser.close();
  console.log(`✔ ${out} · ${total.toFixed(1)}s · ${fps}fps${draft ? ' (draft)' : ''}${mfile ? ' · 含音乐' : ' · 无音乐'}`);
})().catch(e => { console.error(e); process.exit(1); });
