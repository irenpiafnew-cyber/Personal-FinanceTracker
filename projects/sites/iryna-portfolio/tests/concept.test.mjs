// Тести AI-фічі без справжнього ключа: клієнт Claude підставний, гроші не витрачаються.
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import Anthropic from "@anthropic-ai/sdk";
import { createHandler, MODEL, _resetRateLimit } from "../api/_concept.js";

process.env.ANTHROPIC_TEST_MODE = "1";
const SAMPLE = {
  headline: "Тиша, що продає", mood: ["спокійний", "дорогий", "теплий"],
  palette: [{ role: "фон", hex: "#F4EFE8" }, { role: "текст", hex: "#2B2622" }, { role: "акцент", hex: "#8A6F5A" }],
  fonts: "Cormorant Garamond + Manrope", sections: ["Hero", "Практики", "Розклад", "Відгуки", "Запис"],
  wow: "Фон повільно «дихає» в ритмі вдиху й видиху.", next_step: "Підберу 3 референси й покажу палітру наживо.",
};
const fakeClient = (reply) => {
  const calls = [];
  return { calls, beta: { messages: { create: async (p) => { calls.push(p); if (reply instanceof Error) throw reply; return reply; } } } };
};
const ok = (obj = SAMPLE) => ({ stop_reason: "end_turn", content: [{ type: "text", text: JSON.stringify(obj) }] });
const post = (body, ip = "1.1.1.1") => new Request("http://x/api/concept", {
  method: "POST", headers: { "content-type": "application/json", "x-forwarded-for": ip },
  body: typeof body === "string" ? body : JSON.stringify(body),
});
const IDEA = { name: "Оля", type: "Сайт", idea: "Лендінг для студії йоги, спокійний і дорогий" };
beforeEach(() => _resetRateLimit());

test("успіх: повертає концепцію і правильно налаштовує запит", async () => {
  const c = fakeClient(ok());
  const r = await createHandler(() => c)(post(IDEA));
  assert.equal(r.status, 200);
  assert.equal((await r.json()).concept.headline, SAMPLE.headline);
  const p = c.calls[0];
  assert.equal(p.model, MODEL);
  assert.equal(p.fallbacks, "default");
  assert.deepEqual(p.betas, ["server-side-fallback-2026-07-01"]);
  assert.equal(p.output_config.effort, "low");
  assert.equal(p.output_config.format.type, "json_schema");
  assert.match(p.messages[0].content, /<idea>Лендінг для студії йоги/);
});

test("валідація вводу: порожня, задовга ідея і зламаний JSON — 400 без виклику Claude", async () => {
  const c = fakeClient(ok());
  const h = createHandler(() => c);
  assert.equal((await h(post({ ...IDEA, idea: "хм" }))).status, 400);
  assert.equal((await h(post({ ...IDEA, idea: "а".repeat(601) }))).status, 400);
  assert.equal((await h(post("{не json"))).status, 400);
  assert.equal(c.calls.length, 0);
});

test("невідомий тип підміняється на «Сайт», ім'я обрізається", async () => {
  const c = fakeClient(ok());
  await createHandler(() => c)(post({ ...IDEA, type: "<script>", name: "Я".repeat(200) }));
  assert.match(c.calls[0].messages[0].content, /Формат: Сайт/);
  assert.ok(c.calls[0].messages[0].content.split("\n")[1].length <= 6 + 60);
});

test("ліміт: 6-й запит з однієї IP за 10 хв — 429", async () => {
  const h = createHandler(() => fakeClient(ok()));
  for (let i = 0; i < 5; i++) assert.equal((await h(post(IDEA, "9.9.9.9"))).status, 200);
  assert.equal((await h(post(IDEA, "9.9.9.9"))).status, 429);
  assert.equal((await h(post(IDEA, "8.8.8.8"))).status, 200);
});

test("відмова моделі (refusal) — 422 з людяним текстом", async () => {
  const r = await createHandler(() => fakeClient({ stop_reason: "refusal", content: [] }))(post(IDEA));
  assert.equal(r.status, 422);
  assert.match((await r.json()).error, /48 годин/);
});

test("зламана відповідь моделі — 502, а не падіння", async () => {
  const bad = await createHandler(() => fakeClient({ stop_reason: "end_turn", content: [{ type: "text", text: "не json" }] }))(post(IDEA));
  assert.equal(bad.status, 502);
  const wrongHex = await createHandler(() => fakeClient(ok({ ...SAMPLE, palette: [{ role: "фон", hex: "лаванда" }, { role: "текст", hex: "#000" }] })))(post(IDEA));
  assert.equal(wrongHex.status, 502);
});

test("rate limit від Anthropic — 429", async () => {
  const err = new Anthropic.RateLimitError(429, { type: "error" }, "rate limited", new Headers());
  assert.equal((await createHandler(() => fakeClient(err))(post(IDEA))).status, 429);
});

test("без ключа — 503 з поясненням, Claude не викликається", async () => {
  delete process.env.ANTHROPIC_TEST_MODE;
  const saved = process.env.ANTHROPIC_API_KEY; delete process.env.ANTHROPIC_API_KEY;
  const c = fakeClient(ok());
  const r = await createHandler(() => c)(post(IDEA));
  assert.equal(r.status, 503); assert.equal(c.calls.length, 0);
  process.env.ANTHROPIC_TEST_MODE = "1"; if (saved) process.env.ANTHROPIC_API_KEY = saved;
});
