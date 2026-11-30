#!/usr/bin/env node
/* Чіткі скріншоти для кейсу (щільність ×3 — не розмиваються на слайдах 1080px).
   node .claude/skills/case-study/scripts/shoot.js <index.html або URL> <out.png> [--w 390] [--h 844] [--dpr 3] [--dark] [--y 0]
   --y — прокрутити сторінку до цієї позиції (px) перед знімком. */
const { chromium } = require('playwright');
const path = require('path');
const a = process.argv.slice(2);
const opt = (k, d) => { const i = a.indexOf('--' + k); return i > -1 ? a[i + 1] : d; };
const [src, out] = a;
if (!src || !out) { console.error('Потрібно: <сторінка> <out.png>'); process.exit(2); }
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: +opt('w', 390), height: +opt('h', 844) }, deviceScaleFactor: +opt('dpr', 3),
    colorScheme: a.includes('--dark') ? 'dark' : 'light', reducedMotion: 'reduce' }); // без анімацій — контент у фінальному стані
  await p.goto(/^https?:/.test(src) ? src : 'file://' + path.resolve(src), { waitUntil: 'networkidle' });
  await p.evaluate(y => scrollTo(0, y), +opt('y', 0));
  await p.waitForTimeout(500);
  await p.screenshot({ path: out });
  console.log('✅', out);
  await b.close();
})();
