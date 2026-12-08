#!/usr/bin/env node
// HTML(build_recap.py 的产物) -> 逐页 1080x1920 PNG
// 用法: node export_png.cjs index.html out_dir [scale=1]
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

(async () => {
  const [html, outDir, scale = '1'] = process.argv.slice(2);
  if (!html || !outDir) { console.error('用法: node export_png.cjs index.html out_dir [scale]'); process.exit(1); }
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: Number(scale) });
  await page.goto('file://' + path.resolve(html) + '?export=1');
  await page.evaluate(() => document.fonts.ready);
  const slides = page.locator('.slide');
  const n = await slides.count();
  for (let i = 0; i < n; i++) {
    const name = await slides.nth(i).getAttribute('data-name');
    const file = path.join(outDir, `${String(i + 1).padStart(2, '0')}-${name}.png`);
    await slides.nth(i).screenshot({ path: file });
    console.log('✔', file);
  }
  // 溢出自检：内容高度超过画布则提示
  const over = await page.evaluate(() => [...document.querySelectorAll('.slide')]
    .map((s, i) => [i + 1, s.querySelector('.content').scrollHeight - s.clientHeight]).filter(x => x[1] > 2));
  over.forEach(([i, d]) => console.warn(`⚠ 第 ${i} 页内容溢出 ${d}px，请精简文案`));
  await browser.close();
})();
