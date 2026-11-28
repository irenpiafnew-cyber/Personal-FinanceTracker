# Веб-інженерія

## Зафіксовані версії (CDN)
| Бібліотека | URL |
|---|---|
| GSAP + ScrollTrigger | `https://cdnjs.cloudflare.com/ajax/libs/gsap/3.12.5/gsap.min.js`, `…/3.12.5/ScrollTrigger.min.js` |
| Lenis | `https://unpkg.com/lenis@1.1.13/dist/lenis.min.js` |
| Three.js (тільки для 3D) | `https://cdn.jsdelivr.net/npm/three@0.160.0/build/three.module.js` |
Ніколи `@latest` — сайт зламається, коли вийде нова версія. Оновлюєш версію → прогони `check-site.mjs`.

## Коли переходити з одного index.html на Next.js
Переходь, якщо є хоч одне: > 3 сторінок; блог/CMS; форма, що пише в базу; спільні компоненти на кількох сайтах.
Стек: Next.js (App Router) + Tailwind, `next/font` для шрифтів (з `subsets: ['cyrillic','latin']`), `next/image` для картинок.

## Бюджет швидкодії (лендінг)
| Метрика | Ціль |
|---|---|
| LCP | < 2.5 с |
| CLS | < 0.1 (задавай `width/height` картинкам) |
| Вага сторінки | < 1.5 МБ |
| Картинки | WebP/AVIF, hero ≤ 250 КБ, решта `loading="lazy"` |
| Шрифти | ≤ 2 сімʼї, `display=swap`, `preconnect` до fonts.gstatic.com |

## Деплой
- Статичний `index.html` → Vercel (скіл `vercel:deploy`) або GitHub Pages.
- Спершу preview, показати Ірині, потім production — тільки з її «так».

## SEO/соцмережі мінімум
`<html lang="uk">`, `<title>` ≤ 60 симв., description ≤ 155, `og:title/description/image` (1200×630), favicon (SVG).
