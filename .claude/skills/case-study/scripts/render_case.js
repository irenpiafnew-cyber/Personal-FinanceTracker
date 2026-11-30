#!/usr/bin/env node
/* Рендер кейсу: og.png (1200×630, прев'ю посилання) + карусель slide-N.png (1080×1350, Instagram/LinkedIn).
   node .claude/skills/case-study/scripts/render_case.js projects/cases/<slug>/case.json
   Шляхи до картинок у case.json — від кореня репозиторію. Перевіряє: текст не виходить за межі слайду. */
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

const spec = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const outDir = path.dirname(process.argv[2]);
const url = p => 'file://' + path.resolve(p);
const tpl = url(path.join(__dirname, '../templates/slide.html'));
const tokens = url(spec.tokens || 'projects/brand/tokens.css');
const fix = d => ({ ...d, image: d.image ? url(d.image) : undefined });

(async () => {
  const b = await chromium.launch();
  const jobs = [{ file: 'og.png', data: { kind: 'og', ...fix(spec.og) } },
    ...spec.slides.map((s, i) => ({ file: `slide-${i + 1}.png`, data: { brand: spec.brand, page: `${i + 1}/${spec.slides.length}`, ...fix(s) } }))];
  let bad = 0;
  for (const j of jobs) {
    const [w, h] = j.data.kind === 'og' ? [1200, 630] : [1080, 1350];
    const p = await b.newPage({ viewport: { width: w, height: h } });
    await p.goto(tpl + '?' + new URLSearchParams({ data: JSON.stringify(j.data), tokens }));
    await p.evaluate(() => document.fonts.ready);
    await p.waitForFunction(() => [...document.images].every(i => i.complete));
    // Переповнення: будь-який текстовий блок за межами слайду або під футером
    const over = await p.evaluate(() => {
      const H = innerHeight, W = innerWidth, foot = document.querySelector('.foot')?.getBoundingClientRect().top ?? H;
      return [...document.querySelectorAll('h1,h2,p,li,.m,.btn')].filter(n => { const r = n.getBoundingClientRect(); return r.right > W + 1 || r.bottom > foot + 1; })
        .map(n => n.textContent.slice(0, 30));
    });
    // Порожнеча: контент займає < 55% висоти слайду — композиція «провалюється»
    const fill = await p.evaluate(() => { const ns = [...document.querySelectorAll('.s > :not(.foot)')]; if (!ns.length) return 1;
      const top = Math.min(...ns.map(n => n.getBoundingClientRect().top)), bot = Math.max(...ns.map(n => n.getBoundingClientRect().bottom));
      return (bot - top) / innerHeight; });
    // Скріншот має лишитись помітним і не наїжджати на текст
    const shotOk = await p.evaluate(() => { const s = document.querySelector('.s:not(.og) .shot'); if (!s) return true; const r = s.getBoundingClientRect();
      const textBottom = Math.max(...[...document.querySelectorAll('.s > :not(.shot):not(.foot):not(.gap)')].map(n => n.getBoundingClientRect().bottom));
      const foot = document.querySelector('.foot')?.getBoundingClientRect().top ?? innerHeight;
      return r.height > 120 && r.top - textBottom >= 16 && r.bottom <= foot - 8; });
    // Різкість: оригінал не менший за місце на слайді (інакше браузер розтягує — і розмиває)
    const blurry = await p.evaluate(() => [...document.images].filter(i => i.naturalWidth < i.getBoundingClientRect().width)
      .map(i => `${decodeURIComponent(i.src.split('/').pop())} ${i.naturalWidth}px на ${Math.round(i.getBoundingClientRect().width)}px`));
    await p.screenshot({ path: path.join(outDir, j.file) });
    const okay = !over.length && shotOk && fill >= 0.55 && !blurry.length;
    if (!okay) bad++;
    console.log(`${okay ? '✅' : '❌'} ${j.file}${over.length ? ' — не влазить: ' + over.join(' | ') : ''}${shotOk ? '' : ' — скріншот замалий або наїжджає на текст/футер'}${blurry.length ? ' — розмито (зроби знімок shoot.js з --dpr 3): ' + blurry.join(', ') : ''}${fill < 0.55 ? ` — порожньо: контент займає ${Math.round(fill * 100)}% висоти` : ''}`);
    await p.close();
  }
  await b.close();
  process.exit(bad ? 1 : 0);
})();
