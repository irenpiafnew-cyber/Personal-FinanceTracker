#!/usr/bin/env node
/* QA сайту студії: скріншоти + автоматичні перевірки.
   Запуск з кореня репозиторію:
     node .claude/skills/site-qa/scripts/qa.js projects/sites/<slug>/index.html
     node .claude/skills/site-qa/scripts/qa.js https://example.vercel.app projects/sites/<slug>/qa
   Результат: <папка сайту>/qa/ — PNG-скріншоти, report.json, report.md (чернетка звіту). */
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

const target = process.argv[2];
if (!target) { console.error('Вкажи шлях до index.html або URL'); process.exit(2); }
const isUrl = /^https?:\/\//.test(target);
const url = isUrl ? target : 'file://' + path.resolve(target);
const outDir = process.argv[3] || (isUrl ? 'qa-report' : path.join(path.dirname(target), 'qa'));
fs.mkdirSync(outDir, { recursive: true });

const RUNS = [
  { name: 'mobile-light', width: 390, height: 844, scheme: 'light', mobile: true },
  { name: 'mobile-dark', width: 390, height: 844, scheme: 'dark', mobile: true },
  { name: 'desktop-light', width: 1440, height: 900, scheme: 'light' },
  { name: 'desktop-dark', width: 1440, height: 900, scheme: 'dark' },
];
const MAX_SHOT_HEIGHT = 12000;

// ---- Код, що виконується в сторінці ----
function pageChecks(opts) {
  const sel = el => {
    if (el.id) return '#' + el.id;
    let s = el.tagName.toLowerCase();
    if (el.classList.length) s += '.' + [...el.classList].slice(0, 2).join('.');
    const p = el.parentElement;
    return p && p !== document.body ? (p.id ? '#' + p.id : p.tagName.toLowerCase() + (p.classList[0] ? '.' + p.classList[0] : '')) + ' > ' + s : s;
  };
  const visible = el => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden' && cs.display !== 'none' && !el.closest('dialog:not([open])');
  };
  // Колір → [r,g,b,a] (0..255, a 0..1)
  const cv = document.createElement('canvas').getContext('2d');
  const parse = c => {
    if (!c || c === 'transparent') return [0, 0, 0, 0];
    let m = c.match(/^rgba?\(([\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)(?:[ ,/]+([\d.]+%?))?\)/);
    if (m) return [+m[1], +m[2], +m[3], m[4] == null ? 1 : (m[4].endsWith('%') ? parseFloat(m[4]) / 100 : +m[4])];
    m = c.match(/^color\(srgb ([\d.e-]+) ([\d.e-]+) ([\d.e-]+)(?: \/ ([\d.]+))?\)/);
    if (m) return [m[1] * 255, m[2] * 255, m[3] * 255, m[4] == null ? 1 : +m[4]];
    // oklab/oklch/інші — через canvas
    cv.clearRect(0, 0, 1, 1); cv.fillStyle = '#000'; cv.fillStyle = c; cv.fillRect(0, 0, 1, 1);
    const d = cv.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], d[3] / 255];
  };
  const over = (top, bottom) => {
    const a = top[3] + bottom[3] * (1 - top[3]);
    if (a === 0) return [0, 0, 0, 0];
    return [0, 1, 2].map(i => (top[i] * top[3] + bottom[i] * bottom[3] * (1 - top[3])) / a).concat(a);
  };
  const lum = ([r, g, b]) => {
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b);
  };
  const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
  // Ефективний фон: шари від елемента вгору, стоп на картинці/градієнті
  const bgOf = el => {
    const layers = [];
    for (let e = el; e; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage !== 'none') return null;
      const c = parse(cs.backgroundColor);
      if (c[3] > 0) layers.push(c);
      if (c[3] >= 1) break;
    }
    const pageBg = parse(getComputedStyle(document.documentElement).backgroundColor);
    let acc = pageBg[3] > 0 ? pageBg : [255, 255, 255, 1];
    for (let i = layers.length - 1; i >= 0; i--) acc = over(layers[i], acc);
    return acc;
  };

  const res = {};
  const W = innerWidth;
  // 1. Горизонтальний скрол
  res.overflow = { scrollWidth: document.documentElement.scrollWidth, viewport: W, offenders: [] };
  if (document.documentElement.scrollWidth > W + 1) {
    for (const el of document.body.querySelectorAll('*')) {
      const r = el.getBoundingClientRect();
      if (r.width && (r.right > W + 1 || r.left < -1) && visible(el)) {
        let clipped = false;
        for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
          const o = getComputedStyle(p).overflowX;
          if (o === 'hidden' || o === 'clip' || o === 'auto' || o === 'scroll') { clipped = true; break; }
        }
        if (!clipped) res.overflow.offenders.push(sel(el) + ` (right=${Math.round(r.right)})`);
        if (res.overflow.offenders.length >= 6) break;
      }
    }
  }
  // 2. Малі зони натиску (лише мобільний). Посилання всередині тексту — виняток.
  res.tapTargets = [];
  if (opts.mobile) {
    for (const el of document.querySelectorAll('a[href], button, [role=button], input:not([type=hidden]), select, textarea, summary')) {
      if (!visible(el)) continue;
      if (el.matches('a') && el.closest('p, li') && !el.matches('.btn, [class*=button]')) continue;
      const r = el.getBoundingClientRect();
      if (r.width < 44 || r.height < 44) res.tapTargets.push(`${sel(el)} «${(el.innerText || el.getAttribute('aria-label') || '').trim().slice(0, 30)}» ${Math.round(r.width)}×${Math.round(r.height)}`);
    }
  }
  // 3. Контраст тексту
  res.contrast = { checked: 0, skipped: 0, fails: [] };
  const seen = new Set();
  for (const el of document.body.querySelectorAll('*')) {
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent.trim()).join(' ').trim();
    if (!own || !visible(el) || ['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName)) continue;
    let op = 1; for (let e = el; e; e = e.parentElement) op *= +getComputedStyle(e).opacity;
    if (op < 0.1) continue; // приховано анімацією
    const cs = getComputedStyle(el);
    const bg = bgOf(el);
    if (!bg) { res.contrast.skipped++; continue; }
    const fg = over(parse(cs.color), bg);
    const size = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700;
    const large = size >= 24 || (size >= 18.66 && bold);
    const need = large ? 3 : 4.5;
    const r = ratio(fg, bg);
    res.contrast.checked++;
    if (r < need) {
      const key = sel(el) + r.toFixed(2);
      if (seen.has(key)) continue; seen.add(key);
      res.contrast.fails.push(`${sel(el)} «${own.slice(0, 30)}» ${r.toFixed(2)}:1 (треба ${need}, ${Math.round(size)}px${bold ? ' bold' : ''})`);
    }
  }
  // 4. Прихований контент (рахується в режимі reduced-motion без скролу)
  res.hidden = [];
  for (const el of document.body.querySelectorAll('h1, h2, h3, p, li, a, button, img, figure')) {
    if (el.closest('dialog, [aria-hidden=true]')) continue;
    const r = el.getBoundingClientRect(); if (!r.width || !r.height) continue;
    let op = 1; for (let e = el; e; e = e.parentElement) op *= +getComputedStyle(e).opacity;
    if (op < 0.1 || getComputedStyle(el).visibility === 'hidden') res.hidden.push(sel(el));
  }
  // 5. Мета, структура, зображення
  const meta = n => document.querySelector(`meta[name="${n}"], meta[property="${n}"]`)?.content || null;
  res.meta = {
    lang: document.documentElement.lang || null,
    title: document.title || null,
    description: meta('description'),
    viewport: meta('viewport'),
    'og:title': meta('og:title'),
    'og:image': meta('og:image'),
    favicon: !!document.querySelector('link[rel~=icon]'),
    h1: document.querySelectorAll('h1').length,
  };
  res.images = { total: document.images.length, noAlt: [...document.images].filter(i => !i.hasAttribute('alt')).map(i => i.src.split('/').pop()) };
  res.fonts = [...new Set([...document.fonts].filter(f => f.status === 'loaded').map(f => f.family.replace(/"/g, '')))];
  res.pageHeight = document.documentElement.scrollHeight;
  return res;
}

async function scrollThrough(page) {
  await page.evaluate(async () => {
    const step = innerHeight * 0.6;
    for (let y = 0; y < document.documentElement.scrollHeight; y += step) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); }
    await new Promise(r => setTimeout(r, 800));
    scrollTo(0, 0); await new Promise(r => setTimeout(r, 600));
  });
}

(async () => {
  const browser = await chromium.launch();
  const report = { target, date: new Date().toISOString().slice(0, 10), runs: {}, console: [], failedRequests: [] };
  for (const run of RUNS) {
    const ctx = await browser.newContext({ viewport: { width: run.width, height: run.height }, colorScheme: run.scheme, isMobile: !!run.mobile, hasTouch: !!run.mobile });
    const page = await ctx.newPage();
    page.on('console', m => { if (m.type() === 'error') report.console.push(`[${run.name}] ${m.text()}`); });
    page.on('pageerror', e => report.console.push(`[${run.name}] ${e.message}`));
    page.on('requestfailed', r => report.failedRequests.push(`${r.url()} — ${r.failure()?.errorText}`));
    const t0 = Date.now();
    await page.goto(url, { waitUntil: 'networkidle', timeout: 45000 }).catch(e => report.console.push(`[${run.name}] goto: ${e.message}`));
    const loadMs = Date.now() - t0;
    await page.waitForTimeout(1200);
    await page.waitForTimeout(1000); // анімації першого екрана мають завершитись
    await page.screenshot({ path: path.join(outDir, `${run.name}-top.png`) });
    // Головна дія (перша кнопка поза навігацією) — видима на першому екрані, без скролу
    const cta = await page.evaluate(() => {
      const el = [...document.querySelectorAll('main .btn, main button, main a[class*=btn], header .btn')].find(e => !e.closest('nav, dialog'));
      if (!el) return { found: false };
      const r = el.getBoundingClientRect(); let op = 1; for (let e = el; e; e = e.parentElement) op *= +getComputedStyle(e).opacity;
      return { found: true, text: el.textContent.trim().slice(0, 30), bottom: Math.round(r.bottom), vh: innerHeight, visible: op > 0.5 };
    });
    await scrollThrough(page);
    const r = await page.evaluate(pageChecks, { mobile: !!run.mobile });
    r.loadMs = loadMs;
    r.cta = cta;
    const h = Math.min(r.pageHeight, MAX_SHOT_HEIGHT);
    await page.screenshot({ path: path.join(outDir, `${run.name}-full.png`), fullPage: true, clip: { x: 0, y: 0, width: run.width, height: h } });
    report.runs[run.name] = r;
    await ctx.close();
  }
  // Reduced motion: без скролу весь контент має бути видимий
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce', isMobile: true });
  const page = await ctx.newPage();
  await page.goto(url, { waitUntil: 'networkidle', timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(1000);
  report.reducedMotion = (await page.evaluate(pageChecks, { mobile: true })).hidden;
  await page.screenshot({ path: path.join(outDir, 'mobile-reduced-motion-full.png'), fullPage: true });
  await browser.close();

  report.console = [...new Set(report.console)];
  report.failedRequests = [...new Set(report.failedRequests)];
  fs.writeFileSync(path.join(outDir, 'report.json'), JSON.stringify(report, null, 2));

  // ---- Чернетка звіту ----
  const L = [];
  const mark = ok => (ok ? '✅' : '❌');
  let fails = 0;
  const row = (name, ok, detail, warn) => { if (!ok && !warn) fails++; L.push(`| ${name} | ${ok ? '✅' : warn ? '⚠️' : '❌'} | ${detail} |`); };
  L.push(`# QA: ${target}`, '', `Дата: ${report.date} · Скріншоти: \`*-top.png\` (перший екран), \`*-full.png\` (вся сторінка)`, '');
  L.push('| Перевірка | | Деталі |', '|---|---|---|');
  for (const [name, r] of Object.entries(report.runs)) {
    row(`Горизонтальний скрол · ${name}`, r.overflow.scrollWidth <= r.overflow.viewport + 1, r.overflow.offenders.join('<br>') || `${r.overflow.scrollWidth}px`);
    row(`Контраст тексту · ${name}`, r.contrast.fails.length === 0, r.contrast.fails.slice(0, 6).join('<br>') || `${r.contrast.checked} елементів ок` + (r.contrast.skipped ? `, ${r.contrast.skipped} на градієнті/фото — перевір очима` : ''));
    const c = r.cta;
    row(`Головна дія на першому екрані · ${name}`, c.found && c.visible && c.bottom <= c.vh, !c.found ? 'кнопку не знайдено' :
      `«${c.text}»: низ ${c.bottom}px з ${c.vh}px${c.visible ? '' : ', НЕВИДИМА (анімація чекає скролу?)'}`);
    if (name.startsWith('mobile')) row(`Зони натиску ≥ 44px · ${name}`, r.tapTargets.length === 0, r.tapTargets.slice(0, 6).join('<br>') || 'ок', true);
  }
  row('Reduced motion: контент видно без анімацій', report.reducedMotion.length === 0, report.reducedMotion.slice(0, 6).join('<br>') || 'ок');
  const m = report.runs['desktop-light'].meta;
  row('`lang`, `title`, `viewport`', !!(m.lang && m.title && m.viewport), `lang=${m.lang}, title=«${m.title}»`);
  row('meta description', !!m.description, m.description ? `${m.description.length} символів` : 'немає');
  row('og:image (прев\'ю в соцмережах)', !!m['og:image'], m['og:image'] || 'немає');
  row('favicon', m.favicon, m.favicon ? 'є' : 'немає');
  row('Один `<h1>`', m.h1 === 1, `${m.h1}`);
  const im = report.runs['desktop-light'].images;
  row('Зображення з `alt`', im.noAlt.length === 0, im.noAlt.join(', ') || `${im.total} зображень ок`);
  row('Помилки в консолі', report.console.length === 0, report.console.slice(0, 5).join('<br>') || 'немає');
  row('Неуспішні запити', report.failedRequests.length === 0, report.failedRequests.slice(0, 5).join('<br>') || 'немає');
  row('Шрифти завантажились', report.runs['desktop-light'].fonts.length > 0, report.runs['desktop-light'].fonts.join(', ') || 'жодного');
  L.push('', `**Автоматичних провалів: ${fails}.** ⚠️ — попередження, вирішує людина.`, '', '## Візуальний огляд (заповнює Claude після перегляду скріншотів)', '', '## Що виправити (за пріоритетом)', '');
  // Попередній звіт (з ручним візуальним оглядом) не затираємо — зберігаємо поруч
  const rp = path.join(outDir, 'report.md');
  if (fs.existsSync(rp) && /\n\| (🔴|🟡|⚪)/u.test(fs.readFileSync(rp, 'utf8'))) fs.copyFileSync  // лише заповнений огляд, не чернетку
   (rp, path.join(outDir, 'report.prev.md'));
  fs.writeFileSync(rp, L.join('\n'));
  console.log(L.join('\n'));
  console.log(`\nФайли: ${outDir}/`);
})();
