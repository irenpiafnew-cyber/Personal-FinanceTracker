#!/usr/bin/env python3
"""«Хропіння» — 30-секундний 3D-мультик 9:16 через fal.ai (Kling + ElevenLabs SFX).

Кожен етап має два режими:
  python3 hropinnia.py <етап>          — план і кошторис, НІЧОГО НЕ ВИТРАЧАЄ і не ходить у мережу
  python3 hropinnia.py <етап> --yes    — платний запуск (лише після підтвердження Ірини)

Етапи: refs → (вибір) → start → video → sfx → build (build безкоштовний, лише ffmpeg).
  python3 hropinnia.py start --babcia 2 --did 1 --cat 4 [--yes]   — номери обраних референсів

Ключ: змінна середовища FAL_KEY (ніколи не пишеться у файли й не виводиться).
Референси: карти героїв від Ірини (output/refs/*_sheet.png) → кропи *_1.png (повний зріст) і *_face.png.\nМоделі й ціни звірено з https://fal.ai/models/<id>/llms.txt (2026-12-06):
  fal-ai/kling-image/o3/image-to-image   $0.028 за зображення (1K/2K), до 10 референсів, aspect_ratio
  fal-ai/kling-image/o3/text-to-image    $0.028 за зображення
  fal-ai/kling-video/v3/pro/image-to-video  $0.112/с без звуку, duration "3".."15", start_image_url
  fal-ai/elevenlabs/sound-effects/v2     $0.002/с, duration_seconds 0.5–22
Черга: POST https://queue.fal.run/<model> → status_url / response_url (docs: inference-api/queue).
"""
import argparse, base64, json, mimetypes, os, shutil, subprocess, sys, time, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
QUEUE = "https://queue.fal.run"
M_I2I, M_T2I = "fal-ai/kling-image/o3/image-to-image", "fal-ai/kling-image/o3/text-to-image"
M_I2V, M_SFX = "fal-ai/kling-video/v3/pro/image-to-video", "fal-ai/elevenlabs/sound-effects/v2"
PRICE = {M_I2I: 0.028, M_T2I: 0.028, "i2v_per_s": 0.112, "sfx_per_s": 0.002}

CHARS = {
    "babcia": {"photo": "photos/babcia.jpg", "prompt": "3D animated character, Pixar-style clay look, stylish funny grandmother around 75, based on reference face: round soft face, green eyes, light freckles, full lips, long silver-blonde hair slicked back, signature black hexagonal oversized glasses with red-orange temples, affectionate teasing expression, sparkling eyes, dark brown blazer over leopard print blouse, full body, front view, neutral light background"},
    "did": {"photo": "photos/did.jpg", "prompt": "3D animated character, Pixar-style clay look, funny skinny grandfather around 78, based on reference face: narrow long face, very big protruding ears (exaggerated, cartoonish), warm kind playful smile, smiling eyes with laugh wrinkles, one corner of the mouth slightly raised, thin dark-blue rectangular metal glasses, grey moustache and goatee, high receding hairline with grey hair combed back, cream chunky knit sweater, brown corduroy trousers, red socks, slippers, full body, front view, neutral light background"},
    "cat": {"photo": None, "prompt": "3D animated fat fluffy ginger cat, Pixar-style, expressive judging eyes, full body, neutral light background"},
}
N_VARIANTS = 4
START_PROMPT = ("Pixar-style 3D, cozy bedroom at night, warm dim bedside lamp, vertical 9:16. Both are wearing pyjamas. "
                "Grandfather lies on his back in bed, deeply asleep: eyes firmly CLOSED, mouth WIDE OPEN, loudly snoring, head "
                "tilted back on the pillow, wearing striped blue pyjamas. Grandmother lies next to him in the same bed, her head on "
                "the pillow, tucked under the blanket up to her chest, wearing lilac pyjamas, eyes wide open looking up at the "
                "ceiling, only mildly annoyed: a resigned, used-to-it expression with one eyebrow raised and a slight sly smirk, as "
                "if she is quietly thinking up a clever plan. Fat ginger cat curled up asleep in a ball on the blanket at the very "
                "foot of the bed. The grandmother has exactly the face of @Image1, the grandfather has exactly the face of @Image2 "
                "(big ears, blue rectangular glasses, white goatee), the cat is exactly @Image3. No sweater, no apron, no frying pan.")
EDIT_PROMPT = ("Edit @Image1, keep everything else exactly the same: same bedroom, lamp, lighting, camera angle, composition, "
               "the grandmother's face, glasses and her expression (eyes wide open, one eyebrow raised, slight sly smirk). Changes only: "
               "1) the grandfather (face as in @Image3: big ears, blue rectangular glasses, white goatee) is deeply asleep: eyes firmly "
               "closed, mouth wide open, snoring, head tilted back on the pillow; he wears striped blue pyjamas instead of the sweater. "
               "2) the grandmother (face as in @Image2) wears lilac pyjamas instead of the blouse and apron. "
               "3) the ginger cat is curled up in a ball, asleep, at the very foot of the bed. Two separate people. Vertical 9:16.")
PREFIX = ("Pixar-style 3D animated comedy, vertical 9:16, cozy bedroom at night, warm dim lamp light, consistent characters: "
          "skinny bald grandfather with wispy white hair, very big ears, blue rectangular glasses, white moustache and goatee; "
          "freckled grandmother with grey hair in a low bun and black hexagonal glasses with red-orange temples; fluffy fat ginger cat. "
          "Slapstick timing, expressive faces, no text, no subtitles. ")
PARTS = [
    ("part1", "Grandfather, eyes closed and fast asleep, snoring extremely loudly with his mouth wide open, curtains shaking, glass of water bouncing on the nightstand. Then close-up of grandmother lying awake, round wide-open eyes behind her glasses, mouth closed, only mildly annoyed and used to it, a sly thoughtful look as if planning something; the ginger cat covers its ears with its paws."),
    ("part2", "Static locked-off camera, medium-wide shot of the bed, no zoom and no pan: the grandfather stays clearly visible in the center of the frame the whole time, eyes closed, fast asleep, snoring with his mouth wide open. The ginger cat wakes up and covers its ears with its paws. Grandmother sighs, gets a sly idea, takes the glass from the nightstand and carefully pours a little water from the glass into grandfather's open mouth, he goes silent, she exhales with relief, lies back down, closes her eyes and smiles peacefully."),
    ("part3", "The grandfather stays in the center of the frame and in clear view. Suddenly grandfather makes a huge loud gargling snore, cheeks puffing, water bubbling. Grandmother jumps out of bed in shock and runs out of the room, the ginger cat runs after her carrying a pillow in its mouth. The camera never leaves the grandfather and never shows an empty bed: as they leave, slowly push in on the grandfather, who never wakes up. Final 3 seconds: close-up of the grandfather still fast asleep, eyes closed, smacking his lips happily with a blissful smile."),
]
PART_SECONDS = {"part1": 10, "part2": 12, "part3": 10}
# Звідки стартує частина: за замовчуванням з останнього кадру попередньої.
# part2 v2 стартує з кадру part1 на 7.8 с (видно всіх трьох), тому part1 у монтажі обрізаємо там само.
PART_FROM = {"part2": ("part1", 7.8)}
# (id, початок на таймлайні в с, тривалість, гучність, опис)
SFX = [
    ("snore_build", 0.0, 10.0, 1.0, "loud cartoon snoring, getting louder and louder, comedic"),
    ("water_pour", 10.5, 4.0, 0.9, "small amount of water pouring from a glass, close up"),
    ("relieved_sigh", 15.0, 2.0, 0.9, "relieved exhale sigh of an elderly woman, cartoon"),
    ("crickets", 13.0, 7.0, 0.45, "quiet night crickets chirping outside a window"),
    ("gargle_snore", 20.0, 5.0, 1.0, "loud comedic gargling snore with water bubbling, cartoon"),
    ("run_door", 25.0, 3.0, 0.9, "fast running footsteps on wooden floor then a door slamming, cartoon"),
    ("lip_smack", 28.0, 2.0, 0.9, "happy sleepy lip smacking, cartoon"),
    # доповнення після розмітки 16–19 с: у кота й бабці свій голос, виразні кроки
    ("cat_yowl", 16.85, 1.0, 1.0, "startled cartoon cat screech, short frightened yowl"),
    ("grandma_gasp", 18.05, 0.8, 1.0, "elderly woman shocked short gasp, cartoon"),
    ("running_steps", 19.0, 2.0, 1.0, "fast comedic running footsteps in slippers on wooden floor, cartoon"),
]

# Монтаж — список сцен (розмічено покадрово): (частина, з секунди, до секунди, кроп або None).
# Кроп = крупний план, вирізаний із кадру 1080x1916 (врізка).
CLOSE_DID = "crop=675:1200:0:200"      # дід, лівий бік кадру part1
CLOSE_BABCIA = "crop=675:1200:405:120"  # бабця, правий бік кадру part2
EDL = [
    ("part1", 3.9, 6.2, CLOSE_DID),     # хук: з першого кадру дід хропе з відкритим ротом на весь екран
    ("part1", 6.2, 7.8, None),          # загальний план: всі троє
    ("part2", 0.0, 2.9, None),          # дід хропе в центрі, кіт ворушиться
    ("part2", 2.9, 4.2, CLOSE_BABCIA),  # ідея! (тут дід розплющує очі — ховаємо врізкою)
    ("part2", 6.0, 9.3, None),          # бабця наливає воду в рот
    ("part2", 10.3, 12.0, None),        # тиша, бабця лягає й усміхається (9.3–10.3 дід з розплющеними очима — вирізано)
    ("part3", 0.0, 1.0, None),          # тиша, всі сплять
    ("part3", 1.0, 2.6, "crop=675:1200:0:150"),  # крупно: дід надуває щоки й булькає, бабця прокидається
    ("part3", 2.6, 10.0, None),         # бабця й кіт тікають, наїзд на діда, бульбашки, щаслива усмішка
]
# Звуки на дії. Таймлайн після обрізки: part1 0–6.44 · part2 6.44–16.48 · part3 16.48–26.52
# (файл, на якій секунді ролика, з якої секунди файлу, скільки звучить, гучність)
MIX = [  # (звук, секунда фіналу, звідки у файлі, тривалість, гучність) — під EDL, розмічено покадрово
    # хропіння — окремі хропки рівно на відкритий рот (розмічено по 0.2 с): 0.3–1.9, 2.7–4.5, 5.0–5.6
    ("snore_build", 0.3, 0.4, 1.6, 1.0),     # хропок 1 (крупний план)
    ("snore_build", 1.95, 2.4, 0.75, 0.6),   # вдих, поки рот закривається
    ("snore_build", 2.7, 3.5, 1.8, 1.0),     # хропок 2 (загальний план, рот широко)
    ("snore_build", 5.0, 7.5, 0.65, 1.0),    # хропок 3, далі тиша: дід усміхається, у бабці ідея
    ("water_pour", 9, 0.0, 2.4, 0.9),      # бабця ллє воду в рот → хропіння стихає
    ("crickets", 11, 0.0, 3.2, 0.4),       # тиша
    ("relieved_sigh", 11.5, 0.0, 1.5, 1.0),  # бабця лягає з полегшенням
    ("gargle_snore", 14.35, 0.0, 2.0, 1.0),  # крупно: щоки надулись — БУЛЬК
    ("grandma_gasp", 15.1, 0.0, 0.8, 1.0),   # бабця розплющує очі в шоці
    ("running_steps", 16.1, 0.0, 2.0, 0.9),  # бабця вистрибує й тікає
    ("cat_yowl", 17, 0.0, 1.0, 0.8),       # кіт підстрибує й мчить слідом
    ("run_door", 18.7, 1.45, 0.6, 0.9),      # грюкнули двері
    ("crickets", 19, 0.0, 4.1, 0.3),
    ("gargle_snore", 19.6, 1.0, 1.5, 0.4),   # тихі бульбашки в роті
    ("lip_smack", 21.4, 0.0, 1.7, 1.0),      # щаслива усмішка й плямкання
]



def key():
    k = os.environ.get("FAL_KEY")
    if not k:
        sys.exit("❌ Немає змінної FAL_KEY. Задай її в налаштуваннях середовища і запусти етап знову.")
    return k


def http(method, url, body=None):
    r = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                               headers={"Authorization": f"Key {key()}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=120) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"❌ fal {e.code} на {url.split('?')[0]}: {e.read().decode()[:500]}")


def data_uri(path, max_side=1920):
    """Картинка як data URI. Великі PNG (Kling дає ~7 МБ) стискаємо в JPEG ≤ max_side, щоб запит не був десятки МБ."""
    if os.path.getsize(path) > 1_500_000:
        small = os.path.join(OUT, "tmp", os.path.splitext(os.path.basename(path))[0] + "_send.jpg")
        os.makedirs(os.path.dirname(small), exist_ok=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf",
                        f"scale='min({max_side},iw)':'min({max_side},ih)':force_original_aspect_ratio=decrease",
                        "-q:v", "3", small], check=True)
        path = small
    mime = mimetypes.guess_type(path)[0] or "image/png"
    return f"data:{mime};base64," + base64.b64encode(open(path, "rb").read()).decode()


def log(rec):
    p = os.path.join(OUT, "log.json")
    data = json.load(open(p)) if os.path.exists(p) else []
    data.append(rec)
    json.dump(data, open(p, "w"), ensure_ascii=False, indent=2)


def run(model, args, tag):
    """Черга fal: submit → опитування status_url → response_url. Запис у журнал ДО завантаження файлів."""
    sub = http("POST", f"{QUEUE}/{model}", args)
    rid, delay = sub["request_id"], 3
    print(f"⏳ {tag}: {model} · request {rid}", flush=True)
    # одразу на диск: якщо процес обірветься, оплачений результат можна забрати за цими адресами
    pend = os.path.join(OUT, "pending.json")
    allp = json.load(open(pend)) if os.path.exists(pend) else {}
    allp[tag] = {"request_id": rid, "status_url": sub["status_url"], "response_url": sub["response_url"], "date": time.strftime("%Y-%m-%d %H:%M")}
    json.dump(allp, open(pend, "w"), ensure_ascii=False, indent=2)
    while True:
        time.sleep(delay); delay = min(delay * 1.5, 20)
        st = http("GET", sub["status_url"])
        if st.get("status") == "COMPLETED":
            break
    res = http("GET", sub["response_url"])
    log({"tag": tag, "model": model, "request_id": rid, "date": time.strftime("%Y-%m-%d %H:%M"),
         "result": res if "error" in res or "detail" in res else {k: v for k, v in res.items() if k in ("images", "video", "audio", "seed")}})
    if res.get("detail") or res.get("error"):
        sys.exit(f"❌ {tag}: {res.get('detail') or res.get('error')} — НЕ перезапускаю автоматично")
    return res


def fetch(url, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    urllib.request.urlretrieve(url, dst)
    print(f"✅ {os.path.relpath(dst, HERE)}")
    return dst


def plan(rows, go):
    total = sum(r[2] for r in rows)
    print("| Що | Модель | $ |\n|---|---|---|")
    for what, model, usd in rows:
        print(f"| {what} | `{model}` | {usd:.3f} |")
    print(f"\nГенерацій: **{len(rows)}** · разом ≈ **${total:.2f}**")
    if not go:
        print("Це лише план — нічого не витрачено. Платний запуск: той самий виклик з --yes (після підтвердження).")
    return go


def stage_refs(a):
    rows, missing = [], []
    for name, c in CHARS.items():
        model = M_I2I if c["photo"] else M_T2I
        if c["photo"] and not os.path.exists(os.path.join(HERE, c["photo"])):
            missing.append(c["photo"])
        rows += [(f"{name} — варіант {i + 1}", model, PRICE[model]) for i in range(N_VARIANTS)]
    for m in missing:
        print(f"❌ немає фото-референсу {m}")
    if not plan(rows, a.yes) or missing:
        sys.exit(1 if missing and a.yes else 0)
    for name, c in CHARS.items():
        if c["photo"]:
            args = {"prompt": "Based on the face in @Image1. " + c["prompt"], "image_urls": [data_uri(os.path.join(HERE, c["photo"]))],
                    "num_images": N_VARIANTS, "aspect_ratio": "3:4", "resolution": "2K", "output_format": "png"}
            res = run(M_I2I, args, f"refs/{name}")
        else:
            res = run(M_T2I, {"prompt": c["prompt"], "num_images": N_VARIANTS, "aspect_ratio": "3:4",
                              "resolution": "2K", "output_format": "png"}, f"refs/{name}")
        for i, img in enumerate(res["images"][:N_VARIANTS]):
            fetch(img["url"], os.path.join(OUT, "refs", f"{name}_{i + 1}.png"))
    print("\n🛑 Зупинка: обери по одному варіанту кожного героя (output/refs/), далі — етап start з --babcia N --did N --cat N.")


def stage_start(a):
    picks = {"babcia": a.babcia, "did": a.did, "cat": a.cat}
    refs = {n: os.path.join(OUT, "refs", f"{n}_{v}.png") for n, v in picks.items() if v}
    faces = {n: os.path.join(OUT, "refs", f"{n}_face.png") for n in ("babcia", "did")}
    bad = [n for n in CHARS if n not in refs or not os.path.exists(refs[n])]
    for n in bad:
        print(f"❌ не обрано або немає файлу референсу для «{n}» (--{n} N, файл output/refs/{n}_N.png)")
    if not plan([("стартовий кадр 9:16: обличчя бабці й діда + кіт", M_I2I, PRICE[M_I2I])], a.yes) or bad:
        sys.exit(1 if bad and a.yes else 0)
    if a.edit_from:  # правка вдалого кадру замість генерації з нуля
        base = os.path.join(OUT, a.edit_from)
        res = run(M_I2I, {"prompt": EDIT_PROMPT, "image_urls": [data_uri(base), data_uri(faces["babcia"]), data_uri(faces["did"])],
                          "num_images": 1, "aspect_ratio": "9:16", "resolution": "2K", "output_format": "png"}, f"start/edit:{a.edit_from}")
        fetch(res["images"][0]["url"], os.path.join(OUT, "start_frame.png"))
        return
    res = run(M_I2I, {"prompt": START_PROMPT, "image_urls": [data_uri(p) for p in (faces["babcia"], faces["did"], refs["cat"])],  # лише обличчя людей: одяг не з карток
                      "num_images": 1, "aspect_ratio": "9:16", "resolution": "2K", "output_format": "png"}, "start")
    fetch(res["images"][0]["url"], os.path.join(OUT, "start_frame.png"))


def last_frame(video, dst):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.15", "-i", video, "-update", "1", "-q:v", "2", dst], check=True)
    return dst


def stage_video(a):
    start = os.path.join(OUT, "start_frame.png")
    todo = [pid for pid, _ in PARTS if not os.path.exists(os.path.join(OUT, "parts", f"{pid}.mp4"))]
    rows = [(f"{pid}: {PART_SECONDS[pid]} с, без вбудованого звуку", M_I2V, PART_SECONDS[pid] * PRICE["i2v_per_s"]) for pid in todo]
    if not os.path.exists(start):
        print("❌ немає output/start_frame.png — спершу етап start")
    if not plan(rows, a.yes) or not os.path.exists(start):
        sys.exit(1 if a.yes and not os.path.exists(start) else 0)
    frame = start
    for pid, text in PARTS:
        dst = os.path.join(OUT, "parts", f"{pid}.mp4")
        if pid in PART_FROM:
            src_pid, t = PART_FROM[pid]
            frame = os.path.join(OUT, "parts", f"{pid}_start.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", os.path.join(OUT, "parts", f"{src_pid}.mp4"),
                            "-frames:v", "1", "-q:v", "2", frame], check=True)
        if os.path.exists(dst):
            print(f"↪︎ {pid} уже є — пропускаю (видали файл, щоб перегенерувати)")
        else:
            res = run(M_I2V, {"prompt": PREFIX + text, "start_image_url": data_uri(frame), "duration": str(PART_SECONDS[pid]),
                              "generate_audio": False}, f"video/{pid}")
            fetch(res["video"]["url"], dst)
        frame = last_frame(dst, os.path.join(OUT, "parts", f"{pid}_last.jpg"))


def stage_sfx(a):
    rows = [(f"{sid} · {dur:g} с · з {t0:g} с", M_SFX, dur * PRICE["sfx_per_s"]) for sid, t0, dur, _, _ in SFX]
    if not plan(rows, a.yes):
        return
    for sid, _, dur, _, text in SFX:
        dst = os.path.join(OUT, "sfx", f"{sid}.mp3")
        if os.path.exists(dst):
            print(f"↪︎ {sid} уже є"); continue
        res = run(M_SFX, {"text": text, "duration_seconds": dur, "prompt_influence": 0.5, "output_format": "mp3_44100_192"}, f"sfx/{sid}")
        fetch(res["audio"]["url"], dst)


def stage_build(a):
    parts = [(pid, os.path.join(OUT, "parts", f"{pid}.mp4")) for pid, _ in PARTS]
    need = [p for _, p in parts] + sorted({os.path.join(OUT, "sfx", f"{m[0]}.mp3") for m in MIX})
    miss = [p for p in need if not os.path.exists(p)]
    if miss:
        sys.exit("❌ бракує файлів:\n  " + "\n  ".join(os.path.relpath(m, HERE) for m in miss))
    ins, fc, total = [], "", 0.0
    idx = {pid: n for n, (pid, _) in enumerate(parts)}
    for _, p in parts:
        ins += ["-i", p]
    use = {}
    for pid, *_ in EDL:
        use[pid] = use.get(pid, 0) + 1
    for pid, n in use.items():
        fc += f"[{idx[pid]}:v]fps=30,split={n}" + "".join(f"[{pid}_{c}]" for c in range(n)) + ";"
    cnt = {}
    for e, (pid, t0, t1, crop) in enumerate(EDL):
        c = cnt.get(pid, 0); cnt[pid] = c + 1
        cr = f"{crop}," if crop else ""
        fc += (f"[{pid}_{c}]trim=start={t0}:end={t1},setpts=PTS-STARTPTS,{cr}"
               f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1[e{e}];")
        total += t1 - t0
    fc += "".join(f"[e{e}]" for e in range(len(EDL))) + f"concat=n={len(EDL)}:v=1:a=0[v];"
    for j, (sid, at, src, dur, vol) in enumerate(MIX):
        k = len(parts) + j
        ins += ["-i", os.path.join(OUT, "sfx", f"{sid}.mp3")]
        fd = min(0.3, dur / 3)
        fc += (f"[{k}:a]aresample=48000,atrim={src}:{src + dur},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,"
               f"afade=t=out:st={dur - fd}:d={fd},volume={vol},adelay={int(at * 1000)}:all=1[a{j}];")
    fc += "".join(f"[a{j}]" for j in range(len(MIX))) + f"amix=inputs={len(MIX)}:normalize=0:duration=longest,aresample=48000:async=1:first_pts=0,"  # доріжка з 0 с, навіть якщо перший звук пізніше
    fc += f"apad,atrim=0:{total:.3f},afade=t=out:st={total - 0.6:.3f}:d=0.6,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
    dst = os.path.join(OUT, "hropinnia_final.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", dst], check=True)
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_name,width,height",
                                    "-of", "json", dst], capture_output=True, text=True).stdout)
    dur = float(pr["format"]["duration"])
    print(f"✅ {os.path.relpath(dst, HERE)} · {dur:.2f} с (очікувано {total:.2f}) · " + ", ".join(
        f"{s['codec_name']}" + (f" {s['width']}x{s['height']}" if 'width' in s else "") for s in pr["streams"]))
    print("\nУсі файли в output/:")
    for root, _, files in sorted(os.walk(OUT)):
        for f in sorted(files):
            if "/tmp" not in root:
                print("  " + os.path.relpath(os.path.join(root, f), HERE))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["refs", "start", "video", "sfx", "build"])
    ap.add_argument("--yes", action="store_true", help="платний запуск (після підтвердження)")
    for n in CHARS:
        ap.add_argument(f"--{n}", type=int, choices=range(1, N_VARIANTS + 1), help=f"обраний варіант «{n}»")
    ap.add_argument("--edit-from", help="етап start: відредагувати готовий кадр з output/ (напр. start_frame_v2.png)")
    a = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if not shutil.which("ffmpeg"):
        sys.exit("❌ потрібен ffmpeg")
    {"refs": stage_refs, "start": stage_start, "video": stage_video, "sfx": stage_sfx, "build": stage_build}[a.stage](a)


if __name__ == "__main__":
    main()
