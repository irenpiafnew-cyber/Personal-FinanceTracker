---
name: deploy-site
description: Публікує сайт студії з папки projects/sites/<slug> на Vercel — передпольотна перевірка, деплой з GitHub-гілки, перевірка живого посилання і доступу, запис у DEPLOY.md. Використовуй, коли просять «задеплой», «опублікуй сайт», «дай посилання», «виклади в інтернет», «онови сайт на Vercel».
---

# Публікація сайту на Vercel

## Вхід (припусти, якщо не сказано)
- Сайт: `projects/sites/<slug>/`; не сказано — останній змінений.
- Тип: **preview** (тестове посилання). Production / свій домен — лише на явне прохання Ірини.
- Команда Vercel: перша з `list_teams`; її `teamId` передавай у всі виклики.

## Кроки
1. **Передпольотна перевірка**
   - Є `qa/report.md` від `site-qa`, і він не старший за останню зміну `index.html`; немає → запусти `site-qa`.
   - Є 🔴 → попередь Ірину. Preview можна, production — лише після виправлення.
   - У папці сайту є `.vercelignore` (шаблон: `templates/vercelignore`) — інакше в інтернет підуть `qa/` і нотатки.
2. **Закоміть і запуш** зміни сайту — Vercel бере код з GitHub, а не з цього контейнера. Запам'ятай SHA: `git rev-parse HEAD`.
3. **Деплой** — Vercel-інструмент `create_deployment`, `skipAutoDetectionConfirmation: "1"`:
   ```json
   { "name": "<slug>",
     "gitSource": { "type": "github", "org": "<власник>", "repo": "<репо>", "ref": "<гілка>", "sha": "<SHA>" },
     "projectSettings": { "framework": null, "rootDirectory": "projects/sites/<slug>",
                          "buildCommand": null, "outputDirectory": null, "installCommand": null } }
   ```
   Перший деплой нового проєкту Vercel сам робить production свого `*.vercel.app` — це нормально, домену Ірини він не чіпає.
4. **Дочекайся READY** — `get_deployment` з `id`. `ERROR` → `list_deployment_events` (логи збірки), виправ, повтори.
5. **Перевір живий сайт** — `web_fetch_vercel_url`:
   - `/` → 200, у HTML правильний `<title>`;
   - `/qa/report.md` → 404 (службове сховано).
   Контейнер не має прямого доступу до `*.vercel.app` — `curl` тут не працює, це нормально.
6. **Перевір, хто бачить сайт** — `get_project` → `ssoProtection`. За замовчуванням Vercel ховає **всі** `*.vercel.app` за входом у Vercel: Ірина бачить, клієнти — ні. Варіанти для Ірини:
   | Варіант | Як | Коли |
   |---|---|---|
   | Посилання на 23 год | `get_access_to_vercel_url` | показати клієнту чернетку |
   | Відкрити всім | `update_project` → вимкнути Vercel Authentication | портфоліо, яке має бачити світ |
   | Свій домен | `add_project_domain` (захист не діє на свої домени) | фінальний запуск |
   Змінюй захист **лише після згоди Ірини** — це публічна дія.
7. **Запиши** `projects/sites/<slug>/DEPLOY.md` за шаблоном `templates/DEPLOY.md` і закоміть.

## Формат виходу (у чаті)
Посилання · статус · хто бачить сайт · що лишилось з QA · питання про доступ (якщо сайт закритий).

## Чекліст якості
- [ ] QA-звіт свіжий; 🔴 названі Ірині до деплою
- [ ] `.vercelignore` на місці, `/qa/report.md` → 404
- [ ] Деплой з того SHA, що запушений (не з незакоміченого коду)
- [ ] Статус READY і `/` → 200 з правильним `<title>`
- [ ] Ірина знає, чи бачать сайт інші люди
- [ ] Production і зміни захисту — лише з явної згоди
- [ ] `DEPLOY.md` оновлено

## Зв'язки
- **До:** `premium-website` → `site-qa`.
- **Після:** кейс у портфоліо (`case-study`, у розробці); аналітика — Vercel Web Analytics.
- **Без доступу Vercel до GitHub-репо** (помилка про git): передай файли напряму — `create_deployment` з `files` (`utf-8` для тексту, `base64` для картинок). Лише для невеликих сайтів.
- **Без Vercel-конектора:** Ірина запускає `npx vercel deploy projects/sites/<slug>` на своєму комп'ютері.
