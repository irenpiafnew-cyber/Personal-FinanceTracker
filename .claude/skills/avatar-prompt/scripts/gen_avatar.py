#!/usr/bin/env python3
"""Генерація зображень аватара через Runway gen4_image з референсами для узгодженості персонажа.

  plan (за замовчуванням) — перевірка й кошторис, НІЧОГО НЕ ВИТРАЧАЄ
  --yes                   — генерація, лише після згоди Ірини

  python3 .claude/skills/avatar-prompt/scripts/gen_avatar.py projects/avatars/<ім'я>/images.json [--yes]

images.json: {"references": [{"tag": "iryna", "image": "шлях.png"}],
              "shots": [{"id": "ava-1x1", "ratio": "1080:1080", "prompt": "@iryna ...", "seed": 1}]}
Спільні Runway-функції (запити, підготовка картинок) — у скілі ai-video-clip, не дублюються тут.
Поля й ціни звірено з docs.dev.runwayml.com/api.md і /guides/pricing.md (2026-11-30).
"""
import json, os, re, sys, time, urllib.parse, urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../ai-video-clip/scripts"))
from runway_clip import req, image_uri, USD_PER_CREDIT  # noqa: E402

MODEL = "gen4_image"
RATIOS = {"1024:1024", "1080:1080", "1168:880", "1360:768", "1440:1080", "1080:1440", "1808:768", "1920:1080",
          "1080:1920", "2112:912", "1280:720", "720:1280", "720:720", "960:720", "720:960", "1680:720"}


def credits(ratio):  # 5 кредитів за 720p, 8 за 1080p
    return 8 if min(map(int, ratio.split(":"))) >= 1080 or max(map(int, ratio.split(":"))) > 1280 else 5


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    spec_path, go = sys.argv[1], "--yes" in sys.argv
    spec, base = json.load(open(spec_path, encoding="utf-8")), os.path.dirname(spec_path)
    errors, refs = [], []
    for r in spec.get("references", [])[:4]:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{2,15}", r.get("tag", "")):
            errors.append(f"тег «{r.get('tag')}»: 3–16 символів, латиниця/цифри/_ і починається з літери")
        try:
            refs.append({"uri": image_uri(r["image"], base), "tag": r["tag"]})
        except Exception as e:  # noqa: BLE001
            errors.append(f"референс {r.get('image')}: {e}")
    if len(spec.get("references", [])) > 3:
        errors.append("максимум 3 референси")
    total = 0
    print(f"Модель: {MODEL} · референси: {', '.join('@' + r['tag'] for r in refs) or 'немає'}\n")
    print("| Кадр | Формат | Кредити | Prompt |\n|---|---|---|---|")
    for s in spec["shots"]:
        sid, ratio, p = s["id"], s.get("ratio", "1080:1080"), s.get("prompt", "").strip()
        if ratio not in RATIOS:
            errors.append(f"{sid}: формат {ratio} недоступний (є: 1080:1080, 1080:1920, 1080:1440 …)")
        if not p or len(p) > 1000:
            errors.append(f"{sid}: prompt порожній або довший за 1000 символів")
        if any("Ѐ" <= ch <= "ӿ" for ch in p):
            errors.append(f"{sid}: prompt кирилицею — пиши англійською")
        if refs and not any("@" + r["tag"] in p for r in refs):
            errors.append(f"{sid}: у промпті немає @тегу референсу — модель не знатиме, кого малювати")
        c = credits(ratio) if ratio in RATIOS else 0
        total += c
        print(f"| {sid} | {ratio} | {c} | {p[:60]}{'…' if len(p) > 60 else ''} |")
    bal = req("GET", "/v1/organization").get("creditBalance", 0)
    print(f"\nРазом: **{total} кредитів ≈ ${total * USD_PER_CREDIT:.2f}** · баланс: {bal} кредитів")
    for e in errors:
        print("❌", e)
    if errors:
        sys.exit(1)
    if bal < total:
        print(f"⚠️  Не вистачає {total - bal} кредитів. Поповнення: dev.runway.com → проєкт → Billing ($0.01 за кредит).")
        sys.exit(2 if go else 0)
    if not go:
        print("\nЦе лише план — нічого не витрачено. Для генерації: той самий запуск з --yes (після згоди Ірини).")
        return
    out = os.path.join(base, "gen"); os.makedirs(out, exist_ok=True)
    log_path = os.path.join(out, "log.json")
    log = json.load(open(log_path)) if os.path.exists(log_path) else []
    for s in spec["shots"]:
        body = {"model": MODEL, "promptText": s["prompt"], "ratio": s.get("ratio", "1080:1080")}
        if refs: body["referenceImages"] = refs
        if "seed" in s: body["seed"] = s["seed"]
        tid, delay = req("POST", "/v1/text_to_image", body)["id"], 3
        while True:
            time.sleep(delay); delay = min(delay * 1.5, 20)
            t = req("GET", f"/v1/tasks/{tid}")
            if t["status"] in ("SUCCEEDED", "FAILED", "CANCELLED"): break
        rec = {"id": s["id"], "task": tid, "prompt": s["prompt"], "seed": s.get("seed"), "status": t["status"],
               "credits": credits(body["ratio"]), "date": time.strftime("%Y-%m-%d")}
        if t["status"] == "SUCCEEDED":
            rec["url"] = t["output"][0]  # посилання тимчасове (~24 год) — записуємо ДО завантаження, щоб оплачене не загубилось
            log.append(rec); json.dump(log, open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2); log.pop()
            dst = os.path.join(out, f"{s['id']}.png")
            try:
                urllib.request.urlretrieve(rec["url"], dst); rec["file"] = dst; print(f"✅ {s['id']} → {dst}")
            except Exception as e:  # noqa: BLE001 — напр. хост результатів не дозволений мережею
                rec["download_error"] = str(e)[:200]
                print(f"⚠️ {s['id']}: згенеровано, але не завантажено ({urllib.parse.urlparse(rec['url']).hostname}): {e}")
        else:
            rec["failure"] = f"{t.get('failureCode')}: {t.get('failure')}"; print(f"❌ {s['id']}: {rec['failure']}")
        log.append(rec); json.dump(log, open(log_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
