// Перевірка сайту «очима» Claude: скріншоти + автоматичні тести якості.
// Запуск: node .claude/skills/studio-playbook/scripts/check-site.mjs projects/sites/<slug>/index.html
import { createRequire } from 'node:module';
import { resolve, dirname, join } from 'node:path';
import { pathToFileURL } from 'node:url';
import { mkdirSync } from 'node:fs';
const require = createRequire(import.meta.url);
const { chromium } = require('playwright');

const file = process.argv[2];
if (!file) { console.error('Вкажи шлях до index.html'); process.exit(2); }
const abs = resolve(file);
const outDir = join(dirname(abs), '_check');
mkdirSync(outDir, { recursive: true });

const viewports = [
  { name: 'mobile-375', width: 375, height: 812 },
  { name: 'tablet-768', width: 768, height: 1024 },
  { name: 'desktop-1440', width: 1440, height: 900 },
];
const problems = [];
const browser = await chromium.launch();

// У хмарному контейнері CDN може бути заблокований. Тоді підміняємо GSAP/Lenis
// локальними копіями з npm (та сама версія), щоб перевірити саме анімації сайту.
import { execSync } from 'node:child_process';
import { existsSync, readFileSync } from 'node:fs';
import { homedir } from 'node:os';
const cache = join(homedir(), '.cache', 'studio-cdn');
const npmLocal = (pkg, ver, path) => {
  const dir = join(cache, `${pkg}@${ver}`);
  const f = join(dir, 'node_modules', pkg, path);
  if (!existsSync(f)) {
    try { execSync(`npm i --prefix "${dir}" ${pkg}@${ver} --no-save --silent`, { stdio: 'ignore' }); } catch {}
  }
  return existsSync(f) ? readFileSync(f) : null;
};
const cdnMap = [
  [/cdnjs\.cloudflare\.com\/ajax\/libs\/gsap\/([\d.]+)\/(\w+)\.min\.js/, (m) => npmLocal('gsap', m[1], `dist/${m[2]}.min.js`)],
  [/unpkg\.com\/lenis@([\d.]+)\/dist\/(.+)$/, (m) => npmLocal('lenis', m[1], `dist/${m[2]}`)],
];
const fallbackUsed = new Set();
async function withCdnFallback(page) {
  await page.route(/cdnjs\.cloudflare\.com|unpkg\.com/, async (route) => {
    const url = route.request().url();
    try { const res = await route.fetch({ timeout: 5000 }); if (res.ok()) return route.fulfill({ response: res }); } catch {}
    for (const [re, get] of cdnMap) {
      const m = url.match(re);
      const body = m && get(m);
      if (body) { fallbackUsed.add(url); return route.fulfill({ body, contentType: 'application/javascript' }); }
    }
    return route.abort();
  });
}

for (const vp of viewports) {
  for (const motion of ['no-preference', 'reduce']) {
    if (motion === 'reduce' && vp.name !== 'mobile-375') continue;
    const page = await browser.newPage({ viewport: vp, reducedMotion: motion });
    await withCdnFallback(page);
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('console', m => m.type() === 'error' && !/Failed to load resource/.test(m.text()) && errors.push(m.text()));
    page.on('requestfailed', r => errors.push(`не завантажилось: ${r.url()}`));
    await page.goto(pathToFileURL(abs).href, { waitUntil: 'load', timeout: 30000 }).catch(e => errors.push(e.message));
    // прокрутка донизу, щоб спрацювали ScrollTrigger-анімації
    await page.evaluate(async () => {
      for (let y = 0; y < document.body.scrollHeight; y += innerHeight / 2) { scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); }
      scrollTo(0, 0); await new Promise(r => setTimeout(r, 400));
    });
    const tag = `${vp.name}${motion === 'reduce' ? '-reduced-motion' : ''}`;
    await page.screenshot({ path: join(outDir, `${tag}.png`), fullPage: true });

    const r = await page.evaluate(() => {
      const out = {};
      out.overflowX = document.documentElement.scrollWidth - innerWidth;
      out.wideEls = [...document.querySelectorAll('body *')]
        .filter(el => { const b = el.getBoundingClientRect(); return b.width && b.right > innerWidth + 1 && getComputedStyle(el).position !== 'fixed'; })
        .slice(0, 5).map(el => el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ')[0] : ''));
      out.smallTargets = [...document.querySelectorAll('a, button, [role=button]')]
        .filter(el => { const b = el.getBoundingClientRect(); return b.width && b.height && (b.height < 44 && b.width < 44); })
        .slice(0, 5).map(el => (el.textContent || el.getAttribute('aria-label') || el.tagName).trim().slice(0, 30));
      out.noAlt = [...document.images].filter(i => !i.hasAttribute('alt')).length;
      out.title = document.title;
      out.desc = !!document.querySelector('meta[name=description]');
      out.og = !!document.querySelector('meta[property="og:image"]');
      out.lang = document.documentElement.lang;
      out.h1 = document.querySelectorAll('h1').length;
      out.lorem = /lorem ipsum/i.test(document.body.innerText);
      out.hiddenText = [...document.querySelectorAll('h1,h2,h3,p')]
        .filter(el => el.getBoundingClientRect().height && +getComputedStyle(el).opacity < 0.05).length;
      return out;
    });
    const p = (msg) => problems.push(`[${tag}] ${msg}`);
    if (r.overflowX > 1) p(`горизонтальний скрол +${r.overflowX}px (винуваті: ${r.wideEls.join(', ')})`);
    if (vp.name === 'mobile-375' && r.smallTargets.length) p(`малі цілі < 44px: ${r.smallTargets.join(' | ')}`);
    if (r.hiddenText) p(`${r.hiddenText} текстових блоків лишились невидимими (opacity≈0) після скролу — анімація не завершилась`);
    errors.forEach(e => p(`помилка: ${e}`));
    if (vp.name === 'desktop-1440') {
      if (!r.title) p('немає <title>');
      if (!r.desc) p('немає meta description');
      if (!r.og) p('немає og:image');
      if (!r.lang) p('немає <html lang>');
      if (r.h1 !== 1) p(`h1 має бути один, зараз ${r.h1}`);
      if (r.noAlt) p(`${r.noAlt} зображень без alt`);
      if (r.lorem) p('є lorem ipsum');
    }
    await page.close();
  }
}
await browser.close();
console.log(`Скріншоти: ${outDir}`);
if (fallbackUsed.size) console.log(`ℹ️  CDN недоступний із контейнера — підставлено npm-копії: ${[...fallbackUsed].join(', ')}`);
if (problems.length) { console.log(`\n⚠️  Знайдено ${problems.length}:\n- ` + problems.join('\n- ')); process.exit(1); }
console.log('✅ Автоперевірки пройдено. Тепер подивись скріншоти очима.');
