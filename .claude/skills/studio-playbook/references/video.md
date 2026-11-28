# Відео: генерація, субтитри, експорт

## Промпт для генерації кадру (Runway, Kling, Veo, Sora тощо) — англійською
`[subject + що робить], [camera move], [shot size], [lighting], [style / film look], [mood], [duration]`
Приклад: `young woman with round glasses typing on a laptop, slow push-in, medium close-up, soft window light from left, cinematic 35mm, warm and calm, 5s`
- Один рух камери на кліп (push-in / orbit / static). Два рухи = каша.
- Image-to-video стабільніший за text-to-video: спершу кадр (аватар-промпт), потім «оживлення».
- Паспорт персонажа з `projects/avatars/` — дослівно в кожен промпт.
- Кліп 4–6 с = одна зміна кадру в розкадровці.

## Інструменти
| Задача | Що беру |
|---|---|
| Говорячий аватар | HeyGen (вже налаштовано, див. `projects/avatars/iryna.md`) |
| B-roll з тексту/картинки | Runway (скіли `runway-api:runway-dev-models`) — якщо MCP недоступний, видаю готові промпти |
| Швидкий монтаж/шаблон | Canva `create-video` або CapCut |
| Анімований текст/лого | CSS/GSAP-сторінка → запис екрана |

## Субтитри
```bash
node .claude/skills/studio-playbook/scripts/storyboard-to-srt.mjs projects/videos/<файл>.md
```
Бере колонки «Час» (формат `0–2 с`) і «Голос», ділить на рядки ≤ 42 символів, ≤ 2 рядки, час — пропорційно довжині. `.srt` імпортується в CapCut / Premiere / YouTube.

## Експорт
| Параметр | Значення |
|---|---|
| Розмір | 1080×1920 (9:16) |
| FPS | 30 |
| Кодек | H.264, 10–16 Мбіт/с |
| Звук | AAC 48 кГц, голос −14 LUFS |
| Безпечна зона | текст у межах 10–80% висоти, не в правих 15% |
| Обкладинка | окремий кадр із 3–4 словами великим шрифтом |
