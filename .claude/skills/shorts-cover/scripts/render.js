#!/usr/bin/env node
/* Рендер обкладинок з templates/cover.html у PNG.
   Запуск з кореня репозиторію:
   node .claude/skills/shorts-cover/scripts/render.js \
     --title "Це *не я*" --sub "мій AI-двійник" \
     --img projects/avatars/cartoon/iryna-cartoon.svg \
     --brand "Студія Ірини" --out projects/videos/covers/2026-11-28-znayomtes-ai-dvijnyk
   Створює: shorts.png (1080×1920), youtube.png (1280×720) і *-guides.png з безпечними зонами. */
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const args = {};
for (let i = 2; i < process.argv.length; i += 2) args[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
if (!args.title || !args.out) { console.error('Потрібно щонайменше --title і --out'); process.exit(2); }
const words = args.title.replace(/\*/g, '').trim().split(/\s+/).filter(w => /[\p{L}\p{N}]/u.test(w));
if (words.length > 5) console.warn(`⚠️ У заголовку ${words.length} слів — на обкладинці читається максимум 4.`);

const tpl = path.resolve(__dirname, '../templates/cover.html');
const fileUrl = p => 'file://' + path.resolve(p);
fs.mkdirSync(args.out, { recursive: true });

(async () => {
  const browser = await chromium.launch();
  for (const format of (args.formats || 'shorts,youtube').split(',')) {
    const [w, h] = format === 'youtube' ? [1280, 720] : [1080, 1920];
    const page = await browser.newPage({ viewport: { width: w, height: h } });
    for (const guides of ['0', '1']) {
      const q = new URLSearchParams({ format, title: args.title, sub: args.sub || '', brand: args.brand || '', guides,
        tokens: fileUrl(args.tokens || 'projects/brand/tokens.css'), ...(args.img ? { img: fileUrl(args.img) } : {}) });
      await page.goto(fileUrl(tpl) + '?' + q.toString());
      await page.evaluate(() => document.fonts.ready);
      await page.waitForTimeout(400);
      const file = path.join(args.out, `${format}${guides === '1' ? '-guides' : ''}.png`);
      await page.screenshot({ path: file });
      // Перевірка: текст не заходить у червоні зони інтерфейсу
      if (guides === '0') {
        const bad = await page.evaluate(fmt => {
          const W = innerWidth, H = innerHeight;
          const zones = fmt === 'youtube' ? [[W * .82, H * .86, W, H]] : [[0, H * .8, W, H], [W * .85, 0, W, H]];
          const out = [];
          for (const id of ['title', 'sub']) {
            const el = document.getElementById(id);
            if (!el.textContent) continue;
            const rg = document.createRange(); rg.selectNodeContents(el);
            for (const r of rg.getClientRects())
              for (const [x1, y1, x2, y2] of zones)
                if (r.right > x1 + 1 && r.left < x2 && r.bottom > y1 + 1 && r.top < y2) out.push(id);
          }
          return [...new Set(out)];
        }, format);
        console.log(`${bad.length ? '❌' : '✅'} ${file}${bad.length ? ' — текст у зоні інтерфейсу: ' + bad.join(', ') : ''}`);
      } else console.log(`   ${file}`);
    }
    await page.close();
  }
  await browser.close();
})();
