/**
 * Джерело заявки: UTM-мітки з адреси сторінки + сайт, з якого людина прийшла.
 *
 * Без cookie і без localStorage — читаємо лише поточну адресу (сайт односторінковий,
 * тож мітки з посилання реклами лишаються в адресі до відправки форми).
 * Сервер однаково перевіряє й обрізає ці значення (api/lead.ts).
 */
export const UTM_KEYS = ["utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content"] as const;
export type Attribution = Partial<Record<(typeof UTM_KEYS)[number] | "referrer", string>>;

export function readAttribution(): Attribution {
  const out: Attribution = {};
  const params = new URLSearchParams(window.location.search);
  for (const k of UTM_KEYS) {
    const v = params.get(k)?.trim();
    if (v) out[k] = v.slice(0, 100);
  }
  // Лише домен сайту-джерела (без шляху й параметрів) і лише якщо це не наш сайт
  try {
    const host = document.referrer ? new URL(document.referrer).hostname : "";
    if (host && host !== window.location.hostname) out.referrer = host.slice(0, 100);
  } catch {
    /* некоректний referrer — пропускаємо */
  }
  return out;
}
