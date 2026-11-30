#!/usr/bin/env python3
"""Озвучка сценарію ролика голосом (Runway → ElevenLabs eleven_v4), покадрово, під таймінги розкадровки.

Режими:
  plan (за замовчуванням)  — темп кожного кадру, потрібна швидкість голосу, кошторис, баланс. НІЧОГО НЕ ВИТРАЧАЄ.
  --dry                    — повний конвеєр на «фальшивому» голосі (тон ffmpeg): склейка, гучність, voice.srt. Безкоштовно.
  --samples Maya,Lisa      — коротка проба кількох голосів (≈1 кредит кожен), після згоди: разом з --yes.
  --yes                    — справжня озвучка, лише після згоди Ірини.

  python3 .claude/skills/voiceover/scripts/tts.py projects/videos/<файл>.md [--voice Maya] [--dry | --yes]
Результат: projects/videos/voice/<slug>/ — row-N.mp3, voice.mp3 (уся доріжка, −14 LUFS), voice.srt (реальні таймінги), log.json
Поля й ціни звірено з docs.dev.runwayml.com/api.md і /guides/pricing.md (2026-11-30).
"""
import json, math, os, subprocess, sys, time, urllib.request

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "../../subtitles/scripts"))      # розбір сценарію — одне місце
sys.path.insert(0, os.path.join(HERE, "../../ai-video-clip/scripts"))  # запити до Runway — одне місце
from subs import rows_from_script, fmt_srt, word_count  # noqa: E402
from runway_clip import req, USD_PER_CREDIT  # noqa: E402

MODEL, LANG = "eleven_v4", "uk"
CREDITS_PER_1000 = 5           # з 12.10.2026; мінімум 1 кредит за запит
WPS_AT_1X = 2.6                # орієнтовний темп українського TTS на швидкості 1.0 (слів/с)
SPEED_MIN, SPEED_MAX = 0.7, 1.2


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


def plan_rows(rows):
    plan = []
    for i, (st, en, voice, _) in enumerate(rows, 1):
        if not voice: continue
        words, slot = word_count(voice), en - st
        need = words / WPS_AT_1X / slot            # яку швидкість треба, щоб вкластися
        speed = round(min(max(need, 0.9), SPEED_MAX), 2)
        cost = max(1, math.ceil(len(voice) * CREDITS_PER_1000 / 1000))
        plan.append({"n": i, "start": st, "end": en, "text": voice, "words": words, "speed": speed,
                     "fits": need <= SPEED_MAX, "need": round(need, 2), "credits": cost})
    return plan


def tts(text, voice, speed, prev_text, next_text, seed, dst):
    body = {"model": MODEL, "promptText": text, "voice": {"type": "runway-preset", "presetId": voice},
            "languageCode": LANG, "speed": speed, "stability": 0.5, "similarityBoost": 0.75, "seed": seed}
    if prev_text: body["previousText"] = prev_text   # інтонація продовжує попередній кадр
    if next_text: body["nextText"] = next_text
    task, delay = req("POST", "/v1/text_to_speech", body), 2
    while True:
        time.sleep(delay); delay = min(delay * 1.5, 15)
        t = req("GET", f"/v1/tasks/{task['id']}")
        if t["status"] in ("SUCCEEDED", "FAILED", "CANCELLED"): break
    if t["status"] != "SUCCEEDED":
        raise RuntimeError(f"{t.get('failureCode')}: {t.get('failure')} — не перезапускаю автоматично")
    urllib.request.urlretrieve(t["output"][0], dst)   # посилання тимчасові — зберігаємо одразу
    return task["id"]


def fake_tts(text, speed, dst):
    """Тон замість голосу тієї ж орієнтовної тривалості — перевірка склейки без витрат."""
    d = word_count(text) / WPS_AT_1X / speed
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=330:duration={d:.2f}",
                    "-af", "volume=0.3", "-ar", "44100", "-ac", "1", dst], check=True)


def assemble(items, total, out_dir, tag):
    """Кожен кадр — на свій час старту; загальна гучність під соцмережі (−14 LUFS, пік −1.5 dB)."""
    cmd, parts = ["ffmpeg", "-y", "-loglevel", "error"], []
    for k, it in enumerate(items):
        cmd += ["-i", it["file"]]; parts.append(f"[{k}:a]adelay={int(it['start'] * 1000)}:all=1[a{k}]")
    mix = "".join(f"[a{k}]" for k in range(len(items)))
    fc = ";".join(parts) + f";{mix}amix=inputs={len(items)}:normalize=0,apad,atrim=0:{total},loudnorm=I=-14:TP=-1.5:LRA=11[out]"
    dst = os.path.join(out_dir, f"voice{tag}.mp3")
    subprocess.run(cmd + ["-filter_complex", fc, "-map", "[out]", "-ar", "44100", "-b:a", "192k", dst], check=True)
    with open(os.path.join(out_dir, f"voice{tag}.srt"), "w", encoding="utf-8") as f:   # реальні таймінги для subtitles
        for k, it in enumerate(items, 1):
            f.write(f"{k}\n{fmt_srt(it['start'])} --> {fmt_srt(it['start'] + it['dur'])}\n{it['text']}\n\n")
    return dst


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    script, voice = sys.argv[1], arg("--voice", "Maya")
    rows = rows_from_script(script)
    plan, total = plan_rows(rows), max(r[1] for r in rows)
    slug = os.path.splitext(os.path.basename(script))[0]
    out_dir = arg("--out", os.path.join("projects/videos/voice", slug)); os.makedirs(out_dir, exist_ok=True)

    if "--samples" in sys.argv:   # проба голосів
        voices = arg("--samples").split(",")
        cost = len(voices)
        print(f"Проба {len(voices)} голосів: ≈{cost} кредитів (${cost * USD_PER_CREDIT:.2f})")
        if "--yes" not in sys.argv: print("Лише план. Для запуску додай --yes (після згоди Ірини)."); return
        sample = plan[0]["text"] if plan else "Привіт! Це проба голосу для студії."
        for v in voices:
            dst = os.path.join(out_dir, f"sample-{v}.mp3"); tts(sample, v.strip(), 1.0, None, None, 1, dst); print("✅", dst)
        return

    print(f"Голос: {voice} · модель {MODEL} · мова {LANG}\n")
    print("| Кадр | Час | Слів | Потрібна швидкість | Ставимо | Кредити | Текст |\n|---|---|---|---|---|---|---|")
    for p in plan:
        flag = "" if p["fits"] else " ⚠️"
        print(f"| {p['n']} | {p['start']:g}–{p['end']:g} с | {p['words']} | ×{p['need']}{flag} | ×{p['speed']} | {p['credits']} | {p['text'][:50]}{'…' if len(p['text']) > 50 else ''} |")
    cost = sum(p["credits"] for p in plan)
    tight = [p for p in plan if not p["fits"]]
    for p in tight:
        print(f"⚠️  кадр {p['start']:g}–{p['end']:g} с: навіть на ×{SPEED_MAX} голос не вміститься (треба ×{p['need']}) — скороти текст або подовж кадр")

    if "--dry" in sys.argv:
        items = []
        for p in plan:
            f = os.path.join(out_dir, f"row-{p['n']}.dry.wav"); fake_tts(p["text"], p["speed"], f)
            items.append({**p, "file": f, "dur": duration(f)})
        dst = assemble(items, total, out_dir, ".dry")
        over = [it for it in items if it["start"] + it["dur"] > it["end"] + 0.15]
        print(f"\n🧪 Сухий прогін (тон замість голосу): {dst} · {duration(dst):.1f} с з {total:g} с")
        for it in over:
            extra = it['start'] + it['dur'] - it['end']
            print(f"⚠️  кадр {it['n']} " + (f"ОБРІЖЕТЬСЯ в кінці ролика на {extra:.1f} с" if it['end'] >= total else f"заходить на наступний на {extra:.1f} с"))
        return

    bal = req("GET", "/v1/organization").get("creditBalance", 0)
    print(f"\nРазом: **{cost} кредитів ≈ ${cost * USD_PER_CREDIT:.2f}** за {len(plan)} кадрів · баланс: {bal}")
    if bal < cost:
        print(f"⚠️  Не вистачає {cost - bal} кредитів. Поповнення: dev.runway.com → проєкт → Billing ($0.01 за кредит).")
        sys.exit(2 if "--yes" in sys.argv else 0)
    if "--yes" not in sys.argv:
        print("\nЦе лише план — нічого не витрачено. Спершу --dry (безкоштовно), потім --yes після згоди Ірини."); return

    items, log = [], []
    for k, p in enumerate(plan):
        f = os.path.join(out_dir, f"row-{p['n']}.mp3")
        prev_t = plan[k - 1]["text"] if k else None
        next_t = plan[k + 1]["text"] if k + 1 < len(plan) else None
        tid = tts(p["text"], voice, p["speed"], prev_t, next_t, 1000 + p["n"], f)
        d = duration(f); items.append({**p, "file": f, "dur": d})
        log.append({"row": p["n"], "task": tid, "voice": voice, "speed": p["speed"], "seconds": round(d, 2), "credits": p["credits"]})
        print(f"✅ кадр {p['n']}: {d:.1f} с з {p['end'] - p['start']:g} с{' ⚠️ задовго' if d > p['end'] - p['start'] + 0.15 else ''}")
    json.dump(log, open(os.path.join(out_dir, "log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\n🎙 {assemble(items, total, out_dir, '')} · субтитри з реальних таймінгів: "
          f"python3 .claude/skills/subtitles/scripts/subs.py --srt {out_dir}/voice.srt --keywords … --wow …")


if __name__ == "__main__":
    main()
