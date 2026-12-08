# AI-відео «3D-обліт» на сайті

Джерело кліпу — рецепт `.claude/skills/ai-video-clip/references/3d-orbit-wow.md`. Для сайту генеруй **16:9** (десктоп) і **9:16** (телефон) або один 1:1, який обріжеш через `object-fit: cover`.

## Варіант А: фонове відео в hero (простий)
```html
<section class="hero">
  <video class="hero__video" autoplay muted loop playsinline preload="metadata"
         poster="hero-poster.webp" aria-hidden="true">
    <source src="hero-9x16.mp4" media="(max-width: 700px)" type="video/mp4">
    <source src="hero-16x9.mp4" type="video/mp4">
  </video>
  <h1 class="hero__title">…</h1>
</section>
```
```css
.hero { position: relative; min-height: 100svh; overflow: hidden; background: #000; }
.hero__video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
@media (prefers-reduced-motion: reduce) { .hero__video { display: none; } .hero { background: url(hero-poster.webp) center/cover; } }
```
- Темний фон кліпу й `background: #000` секції зливаються, і краї відео не видно.
- Відео для вебу: `ffmpeg -i in.mp4 -an -vf scale=1280:-2 -c:v libx264 -crf 26 -movflags +faststart hero-16x9.mp4` (≤ 3–4 МБ), постер — перший кадр у WebP.

## Варіант Б: обліт керується скролом (вау)
Користувач гортає, і камера облітає об'єкт: прокрутка = час відео.
```js
gsap.registerPlugin(ScrollTrigger);
const v = document.querySelector('.orbit__video');
v.addEventListener('loadedmetadata', () => {
  gsap.to(v, { currentTime: v.duration, ease: 'none',
    scrollTrigger: { trigger: '.orbit', start: 'top top', end: '+=200%', pin: true, scrub: true } });
});
```
- Щоб прокрутка була плавною, кожен кадр має бути ключовим: `ffmpeg -i in.mp4 -an -vf scale=1280:-2 -c:v libx264 -g 1 -crf 28 -movflags +faststart orbit.mp4`.
- З `prefers-reduced-motion` — статичний постер замість pin і scrub.

## Варіант В: справжнє 3D (Three.js)
Лише коли об'єкт треба крутити мишкою: модель `.glb` + `OrbitControls`. Дорожче в роботі, тож спершу пропонуй А або Б.
