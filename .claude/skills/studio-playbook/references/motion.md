# Анімація: токени й рецепти

## Токени руху (один набір на весь сайт)
```css
:root {
  --ease-out: cubic-bezier(.16, 1, .3, 1);   /* «дорогий» виїзд — дефолт */
  --ease-in-out: cubic-bezier(.65, 0, .35, 1); /* переходи між станами */
  --dur-xs: .15s;  /* hover кольору */
  --dur-s: .3s;    /* кнопки, модалки */
  --dur-m: .6s;    /* reveal блоку */
  --dur-l: 1.1s;   /* hero, split-text */
}
```
GSAP-аналог: `ease: "expo.out"` ≈ `--ease-out`.

## Правила
| ✅ | ❌ |
|---|---|
| Анімуй тільки `transform`, `opacity`, `clip-path` | `top/left/width/height`, `filter: blur` на великих блоках |
| Stagger 0.04–0.08 с між елементами | Все одночасно або stagger > 0.15 с (нудно) |
| Один вау-момент на екран | Анімація на кожному елементі |
| Reveal на 20–40px, не 100px | «Прилітання» з-за екрана |
| Стан «після» видимий без JS | `opacity:0` у CSS без запасного варіанту — без JS текст зникне |

## Reduced motion — шаблон
```js
const mm = gsap.matchMedia();
mm.add("(prefers-reduced-motion: no-preference)", () => {
  gsap.from(".reveal", { y: 30, opacity: 0, duration: .8, ease: "expo.out", stagger: .06,
    scrollTrigger: { trigger: ".reveal", start: "top 85%" } });
});
// при reduce — нічого не робимо: контент і так видимий
```
Lenis вмикати теж лише при `no-preference`.

## Рецепти вау-моментів (від простого до складного)
1. **Split-text reveal** — заголовок по словах: обгорни слова в `<span>` з `overflow:hidden`, анімуй `yPercent: 110 → 0`.
2. **Магнітна кнопка** — на `pointermove` зсув на 30% відстані до курсора, на `pointerleave` повернення з `elastic.out(1, .4)`.
3. **Pinned-секція** — `scrollTrigger: { pin: true, scrub: 1, end: "+=150%" }` + зміна кадрів усередині.
4. **Горизонтальний скрол** — pin + `x: -(track.scrollWidth - innerWidth)`; на мобільному — вимикай і роби звичайну стрічку.
5. **CSS scroll-driven** (`animation-timeline: view()`) — без JS, але перевір підтримку, давай запасний варіант через `@supports`.

## Перший екран — без scroll-reveal
Елементи, видимі одразу (hero: заголовок, підзаголовок, **кнопка CTA**), проявляй при завантаженні, а не через ScrollTrigger: якщо елемент нижче позначки `start: "top 85%"`, він лишиться невидимим, доки людина не прокрутить. Так у портфоліо «зникла» кнопка «Розпочати проєкт» на ноутбуках.

## Перевірка
`/site-qa` ловить текст, що лишився `opacity≈0`, і невидиму/нижчу за перший екран головну кнопку.
