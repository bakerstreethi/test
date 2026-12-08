#!/usr/bin/env node
// index.html -> 逐页 1080x1920 PNG（定格在每页动画"收尾"的时刻，照片/视频取画面，文字全部到位）
// 用法: node export_png.cjs index.html out_dir [scale=1]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const [html, outDir, scale = '1'] = process.argv.slice(2);
  if (!html || !outDir) { console.error('用法: node export_png.cjs index.html out_dir [scale]'); process.exit(1); }
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ args: ['--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: Number(scale) });
  await page.goto('file://' + path.resolve(html) + '?mode=seek');
  await page.evaluate(async () => { await document.fonts.ready; await Promise.all([...document.images].map(i => i.decode().catch(() => { }))); });
  const tl = await page.evaluate(() => window.__tl);
  for (let i = 0; i < tl.count; i++) {
    const name = await page.locator('.slide').nth(i).getAttribute('data-name');
    await page.evaluate(([i, t]) => window.__seekSlide(i, t), [i, tl.slides[i].dur * 0.92]);
    const file = path.join(outDir, `${String(i + 1).padStart(2, '0')}-${name}.png`);
    await page.locator('.frame').nth(i).screenshot({ path: file });
    console.log('✔', file);
  }
  const over = await page.evaluate(() => [...document.querySelectorAll('.slide')]
    .map((s, i) => [i + 1, s.querySelector('.content').scrollHeight - s.clientHeight]).filter(x => x[1] > 2));
  over.forEach(([i, d]) => console.warn(`⚠ 第 ${i} 页内容溢出 ${d}px，请精简文案`));
  await browser.close();
})();
