# Рекламна кампанія Ravita: план

> Тексти оголошень — польською (для клієнтів у Польщі), пояснення — українською.
> **Жодних вигаданих фактів:** без «najlepsi w mieście», без років досвіду, рейтингів і цін, доки Ravita їх не підтвердить.

## 0. Спершу запуск сайту, потім реклама

Реклама має вести на **робочий** сайт. Зараз це демо: форма нічого не надсилає, телефону немає, ціни — приклад.
Платити за кліки на демо — означає купувати відвідувачів, які не зможуть замовити.

**Перед стартом реклами:**
- [ ] увімкнені заявки на e-mail (Resend + `VITE_LEADS_ENABLED=true`)
- [ ] справжній телефон у кнопці «Zadzwoń»
- [ ] підтверджені Ravita ціни та знижки **або** приклад прихований (запобіжник робить це сам)
- [ ] власний домен (напр. `ravita.pl`), прибрані «Demo» і `noindex`
- [ ] повна політика приватності RODO і дані фірми у футері
- [ ] **Профіль у Google (Google Business Profile)** — безкоштовний і для локальних послуг часто дає більше, ніж платна реклама

## 1. Канали

| Канал | Навіщо | Коли |
|---|---|---|
| **Google Business Profile** | показ у Картах і в пошуку «sprzątanie Racibórz»; відгуки — лише реальні | одразу після запуску, безкоштовно |
| **Google Ads — пошук** | людина вже шукає послугу → найтепліші заявки | основний платний канал |
| **Facebook / Instagram (Meta)** | показ людям поблизу, які ще не шукають; відео «брудне → чисте вікно» | другий етап, після першої статистики з Google |

## 2. Таргетинг

- **Географія:** Racibórz + радіус, у якому Ravita реально працює (**уточнити в Ravita**).
- **Мова:** польська.
- **Час показу:** спершу без обмежень; після 2–3 тижнів прибрати години, коли кліки не дають заявок.

## 3. Google Ads: ключові фрази (пошук)

Групи оголошень = послуги, кожна веде на сайт із UTM-міткою (див. п. 7).

| Група | Фрази (тип «фраза» / «точна») |
|---|---|
| Mycie okien | mycie okien racibórz · mycie okien cena · firma mycie okien |
| Domy i mieszkania | sprzątanie mieszkań racibórz · sprzątanie domu racibórz · firma sprzątająca racibórz |
| Biura | sprzątanie biur racibórz · sprzątanie biura cena |
| Generalne | sprzątanie generalne racibórz · sprzątanie po remoncie racibórz *(лише якщо Ravita це робить)* |

**Мінус-слова** (щоб не платити за непотрібні кліки): `praca`, `oferty pracy`, `zatrudnię`, `jak umyć`, `płyn`, `sklep`, `chemia`, `domowe sposoby`.

## 4. Google Ads: тексти оголошень

Адаптивне пошукове оголошення: до 15 заголовків (≤ 30 знаків) і 4 описи (≤ 90 знаків). Довжину перевірено.

**Заголовки:**
- Sprzątanie w Raciborzu
- Mycie okien Racibórz
- Sprzątanie domów i mieszkań
- Sprzątanie biur i lokali
- Sprzątanie generalne
- Okna bez smug
- Ravita Clean Service
- Racibórz i okolice
- Zapytaj o wycenę online
- Krótki formularz wyceny
- Termin, który Ci pasuje
- Zadzwoń lub napisz
- Więcej czasu dla siebie
- Czystość bez Twojego wysiłku
- Im częściej, tym taniej — **лише якщо Ravita підтвердить знижки**

**Описи:**
- Sprzątanie domów, mieszkań, biur i mycie okien w Raciborzu i okolicy.
- Podaj liczbę okien lub metraż, a oddzwonimy z wyceną. Bez zobowiązań.
- Wybierz termin, który Ci pasuje. Potwierdzimy go telefonicznie.
- Regularne sprzątanie? Im częściej, tym taniej. Zapytaj o rabat. — **лише після підтвердження знижок**

**Розширення:** дзвінок (справжній номер), уточнення «Mycie okien · Domy · Biura · Generalne», місцезнаходження з Google Business Profile.

## 5. Facebook / Instagram

**Формат:** вертикальне відео 9:16, 10–15 с (можна зняти з інтерактивного вікна на сайті або справжнє миття вікна в Ravita).

**Сценарій:** брудне скло → рукавичка з губкою протирає → чисте скло з сонцем → логотип `ravita.` + «Racibórz».

**Тексти:**
- *Основний текст:* «Brudne okna? Zostaw to nam. Sprzątanie domów, mieszkań, biur i mycie okien w Raciborzu i okolicy. Podaj liczbę okien — oddzwonimy z wyceną.»
- *Заголовок:* «Zapytaj o wycenę»
- *Кнопка:* «Dowiedz się więcej» → сайт, одразу на форму (`#formularz`)

**Аудиторія:** люди в радіусі роботи Ravita; без детального таргетингу на старті — нехай алгоритм Meta шукає сам.

## 6. Бюджет і тест

Суму визначає Ravita. План — **тестовий етап 2–4 тижні** з невеликим щоденним бюджетом лише на Google Ads (пошук).

Що дивимось після тесту:
- **скільки коштує одна заявка** (витрати ÷ заявки + дзвінки);
- які фрази дають заявки, а які лише кліки (неефективні — вимкнути);
- лише після цього додавати Meta та збільшувати бюджет.

## 7. Як рахувати заявки

**UTM-мітки** в посиланнях реклами, напр.:
`https://ravita.pl/?utm_source=google&utm_medium=cpc&utm_campaign=mycie-okien#formularz`

**Вже зроблено:** UTM-джерело приходить у листі із заявкою — рядок «Źródło», напр. `google / cpc / mycie-okien`
(+ ключова фраза `utm_term` і домен сайту-джерела). Без cookie, тож банер згоди для цього не потрібен.

**Ще не зроблено:** підрахунок натискань «Zadzwoń» як конверсій.

⚠ Google tag / Meta Pixel ставлять cookie → потрібен **банер згоди (RODO)**. Без нього підрахунок можна вести «безкукісно»: за UTM у заявках.

## 8. Сезонність (плануємо акценти)

- **Весна, перед Великоднем:** «porządki przedświąteczne», миття вікон.
- **Осінь:** миття вікон перед зимою.
- **Грудень:** прибирання перед святами.
- **Цілий рік:** регулярне прибирання зі знижкою за частоту (після підтвердження цін).

## 9. Що потрібно від Ravita

- радіус / міста, де працюють
- телефон для оголошень і кнопки «Zadzwoń»
- підтверджені ціни та знижки (або рішення «без цін у рекламі»)
- місячний бюджет на тест
- доступ: Google Ads, Meta Business Suite, Google Business Profile (власник — Ravita, MolfarWeb — менеджер)
- справжні фото / відео робіт (для Meta та профілю в Google)
