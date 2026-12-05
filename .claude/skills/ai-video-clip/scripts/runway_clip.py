#!/usr/bin/env python3
"""AI-кліпи для роликів студії через Runway API.

Два режими:
  plan (за замовчуванням) — перевіряє список кадрів, рахує кредити й баланс. НІЧОГО НЕ ВИТРАЧАЄ.
  --yes                   — генерує. Лише після явної згоди Ірини на кошторис.

  python3 .claude/skills/ai-video-clip/scripts/runway_clip.py projects/videos/clips/<slug>/shots.json
  python3 .claude/skills/ai-video-clip/scripts/runway_clip.py projects/videos/clips/<slug>/shots.json --yes

shots.json: {"model": "veo3.1_fast", "shots": [{"id": "s1", "prompt": "...", "duration": 4,
             "image": "шлях/або/https-url (необов'язково)", "seed": 123}]}
Ключ: змінна RUNWAYML_API_SECRET. У хмарній сесії Claude Code його підставляє проксі.
Поля й ціни звірено з docs.dev.runwayml.com/api.md і /guides/pricing.md (2026-11-30).
"""
import base64, json, mimetypes, os, subprocess, sys, time, urllib.request, urllib.error

API, VERSION = "https://api.dev.runwayml.com", "2024-11-06"
# Обмеження кожної моделі — НЕ переносити між моделями (див. api.md)
MODELS = {
    "veo3.1_fast": {"ratio": "1080:1920", "durations": [8], "prompt_max": 1000,
                    "credits_per_s": 10, "extra": {"audio": False},
                    "note": "1080×1920 лише 8 с (обмеження Runway з 2026-12), без звуку (голос додаємо окремо); найдешевший нативний вертикальний Full HD"},
    "gen4.5":      {"ratio": "720:1280", "durations": list(range(2, 11)), "prompt_max": 1000,
                    "credits_per_s": 12, "extra": {},
                    "note": "720×1280, будь-яка тривалість 2–10 с; власна модель Runway, стабільний рух"},
}
USD_PER_CREDIT = 0.01
IMG_TYPES = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


def req(method, path, body=None):
    key = os.environ.get("RUNWAYML_API_SECRET", "injected-by-proxy")
    r = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None,
                               headers={"Authorization": f"Bearer {key}", "X-Runway-Version": VERSION,
                                        "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=60) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"❌ Runway {e.code} на {path}: {e.read().decode()[:600]}")


def fit_to_ratio(path, ratio, work):
    """Готує перший кадр потрібної форми: картинка по центру на її ж розмитому фоні (без обрізання обличчя)."""
    rw, rh = map(int, ratio.split(":"))
    W, H = (1080, 1920) if rh > rw else (1920, 1080)
    out = os.path.join(work, os.path.splitext(os.path.basename(path))[0] + f".{rw}x{rh}.png")
    vf = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=40:2,eq=brightness=-0.04[bg];"
          f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-filter_complex", vf, "-frames:v", "1", out], check=True)
    return out


def image_uri(src, base_dir, ratio=None):
    work = os.path.join(base_dir, "frames"); os.makedirs(work, exist_ok=True)  # проміжні кадри — поруч із кліпами
    if src.startswith("https://"):
        return src
    path = src if os.path.isabs(src) else os.path.join(base_dir, src)
    if not os.path.exists(path):
        path = src  # шлях від кореня репозиторію
    ext = os.path.splitext(path)[1].lower()
    if ext == ".svg":  # Runway не приймає SVG — растеризуємо
        png = os.path.join(work, os.path.splitext(os.path.basename(path))[0] + ".png")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-width", "1080", "-height", "1080", "-i", path, png], check=True)
        path, ext = png, ".png"
    if ext not in IMG_TYPES:
        raise ValueError(f"формат {ext} не підтримується — потрібен PNG, JPG або WebP")
    wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                         "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip().split(",")
    if ratio and len(wh) == 2:
        rw, rh = map(int, ratio.split(":"))
        if abs(int(wh[0]) / int(wh[1]) - rw / rh) > 0.05:
            path = fit_to_ratio(path, ratio, work)
            print(f"🖼  {os.path.basename(src)}: підготовлено перший кадр {rw}:{rh} → {path}")
    data = open(path, "rb").read()
    if len(data) > 3.3 * 1024 * 1024:
        raise ValueError(f"{path}: {len(data)/1e6:.1f} МБ — для data URI максимум 3.3 МБ, стисни або дай https-посилання")
    return f"data:{IMG_TYPES[ext]};base64," + base64.b64encode(data).decode()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    spec_path, go = sys.argv[1], "--yes" in sys.argv
    spec = json.load(open(spec_path, encoding="utf-8"))
    model = spec.get("model", "veo3.1_fast")
    if model not in MODELS:
        sys.exit(f"❌ Модель {model} не налаштована. Доступні: {', '.join(MODELS)}. Нову — додай у MODELS, звіривши поля з api.md.")
    m, base_dir = MODELS[model], os.path.dirname(spec_path)
    out_dir = spec.get("out", base_dir)
    errors, plan, total = [], [], 0
    for i, s in enumerate(spec["shots"], 1):
        sid = s.get("id", f"s{i}")
        d, p = s.get("duration"), (s.get("prompt") or "").strip()
        if d not in m["durations"]:
            errors.append(f"{sid}: тривалість {d} с недоступна для {model} (можна: {m['durations']})")
        if not p:
            errors.append(f"{sid}: порожній prompt")
        elif len(p.encode("utf-16-le")) // 2 > m["prompt_max"]:
            errors.append(f"{sid}: prompt довший за {m['prompt_max']} символів")
        if any("Ѐ" <= ch <= "ӿ" for ch in p):
            errors.append(f"{sid}: prompt кирилицею — пиши англійською, моделі краще розуміють")
        uri = None
        if s.get("image"):
            try:
                uri = image_uri(s["image"], base_dir, m["ratio"])
            except Exception as e:  # noqa: BLE001
                errors.append(f"{sid}: {e}")
        cost = m["credits_per_s"] * (d or 0)
        total += cost
        plan.append((sid, d, cost, bool(s.get("image")), p, uri, s.get("seed")))

    print(f"Модель: {model} — {m['note']}\n")
    print("| Кадр | Тип | Тривалість | Кредити | Prompt |\n|---|---|---|---|---|")
    for sid, d, cost, img, p, *_ in plan:
        print(f"| {sid} | {'фото→відео' if img else 'текст→відео'} | {d} с | {cost} | {p[:60]}{'…' if len(p) > 60 else ''} |")
    org = req("GET", "/v1/organization")
    bal = org.get("creditBalance", 0)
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

    os.makedirs(out_dir, exist_ok=True)
    manifest_path = os.path.join(out_dir, "clips.json")
    manifest = json.load(open(manifest_path)) if os.path.exists(manifest_path) else []
    for sid, d, cost, img, p, uri, seed in plan:
        body = {"model": model, "promptText": p, "ratio": m["ratio"], "duration": d, **m["extra"]}
        if seed is not None:
            body["seed"] = seed
        endpoint = "/v1/image_to_video" if uri else "/v1/text_to_video"
        if uri:
            body["promptImage"] = [{"uri": uri, "position": "first"}]
        task = req("POST", endpoint, body)
        tid, delay = task["id"], 5
        print(f"⏳ {sid}: задача {tid}")
        while True:  # опитування з backoff; THROTTLED — не помилка, а черга
            time.sleep(delay); delay = min(delay * 1.5, 30)
            t = req("GET", f"/v1/tasks/{tid}")
            if t["status"] in ("SUCCEEDED", "FAILED", "CANCELLED"):
                break
        rec = {"id": sid, "task": tid, "model": model, "prompt": p, "duration": d, "credits": cost,
               "status": t["status"], "date": time.strftime("%Y-%m-%d")}
        if t["status"] == "SUCCEEDED":
            rec["url"] = t["output"][0]  # посилання тимчасове — записуємо ДО завантаження
            json.dump(manifest + [rec], open(manifest_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
            dst = os.path.join(out_dir, f"{sid}.mp4")
            try:
                urllib.request.urlretrieve(rec["url"], dst); rec["file"] = dst; print(f"✅ {sid} → {dst}")
            except Exception as e:  # noqa: BLE001
                rec["download_error"] = str(e)[:200]
                print(f"⚠️ {sid}: згенеровано, але не завантажено ({rec['url'].split('/')[2]}): {e}")
        else:
            rec["failure"] = f"{t.get('failureCode')}: {t.get('failure')}"
            print(f"❌ {sid}: {rec['failure']} — НЕ перезапускаю автоматично, спершу розберись з причиною")
        manifest.append(rec)
        json.dump(manifest, open(manifest_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\nЖурнал генерацій: {manifest_path}")


if __name__ == "__main__":
    main()
