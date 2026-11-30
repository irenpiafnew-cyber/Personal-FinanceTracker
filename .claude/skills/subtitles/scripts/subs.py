#!/usr/bin/env python3
"""Субтитри для коротких роликів студії: .srt (для платформ) + .ass (стилізовані) + вшивання у відео.

Джерело таймінгів (одне з двох):
  --script projects/videos/<файл>.md   таблиця розкадровки: колонки «Час» і «Голос»
  --srt    готовий.srt                  точні таймінги (Whisper, CapCut, YouTube) — лише перестилізувати

Приклади (з кореня репозиторію):
  python3 .claude/skills/subtitles/scripts/subs.py --script projects/videos/2026-11-28-znayomtes-ai-dvijnyk.md
  python3 .claude/skills/subtitles/scripts/subs.py --script <md> --video ролик.mp4 --fit
  python3 .claude/skills/subtitles/scripts/subs.py --srt auto.srt --keywords "AI,двійник" --video ролик.mp4

Виділення: лавандою — слова з колонки «Текст на екрані» того ж кадру + --keywords;
коралом — одне «вау-слово» (--wow) на весь ролик.
"""
import argparse, json, os, re, subprocess, sys

MAX_WORDS, MAX_CHARS, MIN_DUR = 4, 22, 0.6
# Кольори бренду в ASS-форматі (&HAABBGGRR)
WHITE, LAVENDER, CORAL, INK = "&H00FFFFFF", "&H00FF859D", "&H004E5AFF", "&H0028151A"

def fix_text(s):
    s = s.replace("ʼ", "’").replace("'", "’")          # у Manrope немає U+02BC
    s = re.sub(r"\*\*|__|`", "", s)
    s = re.sub(r"^[\s«\"“]+|[\s»\"”]+$", "", s.strip())
    return re.sub(r"\s+", " ", s)

def strip_emoji(s):
    return re.sub(r"[^\w\s’'-]", " ", s, flags=re.UNICODE)

def word_count(text):
    """Слова для темпу мовлення: тире, «…» та інша пунктуація окремими словами не рахуються."""
    return sum(1 for t in text.split() if re.search(r"\w", t))


def parse_time(cell):
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)\s*[–—-]\s*(\d+(?:[.,]\d+)?)", cell)
    return (float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))) if m else None

def rows_from_script(path):
    """Знаходить таблицю розкадровки і повертає [(start, end, voice, screen_text)]."""
    lines = open(path, encoding="utf-8").read().splitlines()
    rows, cols = [], None
    for ln in lines:
        if not ln.strip().startswith("|"):
            cols = None if rows else cols
            if rows: break
            continue
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        low = [c.lower() for c in cells]
        if any("час" == c or c.startswith("час") for c in low) and any("голос" in c for c in low):
            cols = {"t": next(i for i, c in enumerate(low) if c.startswith("час")),
                    "v": next(i for i, c in enumerate(low) if "голос" in c),
                    "s": next((i for i, c in enumerate(low) if "екран" in c), None)}
            continue
        if cols and not set(ln.replace("|", "").strip()) <= set("-: "):
            t = parse_time(cells[cols["t"]])
            if t and len(cells) > cols["v"]:
                scr = cells[cols["s"]] if cols["s"] is not None and len(cells) > cols["s"] else ""
                rows.append((t[0], t[1], fix_text(cells[cols["v"]]), fix_text(scr)))
    if not rows: sys.exit("❌ Не знайшла таблицю з колонками «Час» і «Голос» у " + path)
    return rows

# Слова, якими рядок субтитрів не закінчується — переносимо на наступний
WEAK = set("і й та а але в у з із зі на до від для по під над що як чи не ні ж же би б це цей ця те".split())

def chunk(text):
    words, out, cur = text.split(), [], []
    for w in words:
        if cur and (len(cur) >= MAX_WORDS or len(" ".join(cur + [w])) > MAX_CHARS):
            carry = []
            while len(cur) > 1 and cur[-1].lower().strip("…") in WEAK:
                carry.insert(0, cur.pop())
            out.append(cur); cur = carry
        cur.append(w)
        if re.search(r"[.!?…:]$", w) or (re.search(r"[,—–]$", w) and len(cur) >= 2):
            out.append(cur); cur = []
    if cur: out.append(cur)
    # не лишати «висячих» шматків з одного короткого слова (тире й лапки — не слова)
    real = lambda c: [t for t in c if re.search(r"\w", t)]
    fits = lambda c: len(" ".join(c)) <= MAX_CHARS + 4
    i = 0
    while i < len(out):
        c = out[i]
        if len(out) > 1 and len(real(c)) == 1 and len(real(c)[0].strip("«»\"'.,!?…")) <= 6:
            if i > 0 and fits(out[i - 1] + c): out[i - 1] += out.pop(i); continue          # приклеїти до попереднього
            if i + 1 < len(out) and fits(c + out[i + 1]):                                  # або до наступного
                out[i + 1] = c + out[i + 1]; out.pop(i); continue
            if i > 0 and len(real(out[i - 1])) >= 2:                                       # або забрати слово(а) в попереднього
                prev, moved = out[i - 1][:], []
                moved.insert(0, prev.pop())
                while len(prev) > 1 and prev[-1].lower() in WEAK: moved.insert(0, prev.pop())  # «і» не лишається в кінці
                if prev and fits(moved + c): out[i - 1], out[i] = prev, moved + c
        i += 1
    return [" ".join(c) for c in out]

def cues_from_rows(rows):
    cues = []
    for start, end, voice, scr in rows:
        if not voice: continue
        parts = chunk(voice)
        weights = [len(p) + 6 for p in parts]
        t, total = start, sum(weights)
        for p, w in zip(parts, weights):
            d = (end - start) * w / total
            cues.append({"start": t, "end": t + d, "text": p, "screen": scr}); t += d
    return cues

def ts_to_s(ts):
    h, m, s = ts.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

def cues_from_srt(path):
    cues = []
    for block in re.split(r"\n\s*\n", open(path, encoding="utf-8-sig").read().strip()):
        ls = block.strip().splitlines()
        tl = next((l for l in ls if "-->" in l), None)
        if not tl: continue
        a, b = [x.strip() for x in tl.split("-->")]
        text = fix_text(" ".join(ls[ls.index(tl) + 1:]))
        for i, p in enumerate(chunk(text)):  # довгі рядки ріжемо так само
            cues.append({"start": ts_to_s(a), "end": ts_to_s(b), "text": p, "screen": "", "_grp": (a, i)})
    # перерозподіл часу всередині порізаного блоку
    from itertools import groupby
    out = []
    for _, g in groupby(cues, key=lambda c: c["_grp"][0]):
        g = list(g); s, e = g[0]["start"], g[0]["end"]; tot = sum(len(c["text"]) + 6 for c in g); t = s
        for c in g:
            d = (e - s) * (len(c["text"]) + 6) / tot; c.update(start=t, end=t + d); c.pop("_grp"); t += d; out.append(c)
    return out

def stem(w):
    w = w.lower().strip("’'-")
    return w[:max(4, len(w) - 2)]

def parts(word):
    core = re.sub(r"[^\w’'-]", "", word, flags=re.UNICODE).lower()
    return [p for p in re.split(r"[-’']", core) if p]

def style_text(text, kws, wow, wow_state):
    """kws — основи ключових слів (≥ 4 літер). Слово виділяється, якщо будь-яка його частина
    (AI-двійник → ai, двійник) починається з основи. Вау-слово — коралом, один раз на ролик."""
    wow_s = stem(wow) if wow else None
    out = []
    for w in text.split():
        ps = parts(w)
        if wow_s and not wow_state["used"] and any(p.startswith(wow_s) for p in ps):
            out.append(f"{{\\c{CORAL}}}{w}{{\\c{WHITE}}}"); wow_state["used"] = True
        elif any(p.startswith(k) for p in ps for k in kws):
            out.append(f"{{\\c{LAVENDER}}}{w}{{\\c{WHITE}}}")
        else:
            out.append(w)
    return " ".join(out)

def fmt_srt(t): h, r = divmod(t, 3600); m, s = divmod(r, 60); return f"{int(h):02}:{int(m):02}:{int(s):02},{int(round((s % 1) * 1000)) % 1000:03}"
def fmt_ass(t): h, r = divmod(t, 3600); m, s = divmod(r, 60); return f"{int(h)}:{int(m):02}:{s:05.2f}"

def probe(video):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration", "-of", "json", video], capture_output=True, text=True)
    j = json.loads(out.stdout); st = j["streams"][0]
    return st["width"], st["height"], float(j["format"]["duration"])

def main():
    ap = argparse.ArgumentParser()
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--script"); src.add_argument("--srt")
    ap.add_argument("--video"); ap.add_argument("--out")
    ap.add_argument("--keywords", default=""); ap.add_argument("--wow", default="")
    ap.add_argument("--fit", action="store_true", help="розтягнути таймінги сценарію під довжину відео")
    ap.add_argument("--offset", type=float, default=0.0)
    ap.add_argument("--fonts", default="projects/brand/fonts")
    ap.add_argument("--no-anim", action="store_true")
    a = ap.parse_args()

    base = os.path.splitext(os.path.basename(a.script or a.srt))[0]
    out = a.out or os.path.join("projects/videos/subs", base); os.makedirs(out, exist_ok=True)
    rows = rows_from_script(a.script) if a.script else []
    cues = cues_from_rows(rows) if a.script else cues_from_srt(a.srt)
    W, H = 1080, 1920
    problems = []
    for st, en, voice, _ in rows:  # темп мовлення: комфортно 2.5–3 слова/с
        wps = word_count(voice) / max(en - st, 0.1)
        if wps > 3.3: problems.append(f"кадр {st:g}–{en:g} с: {wps:.1f} слова/с — задовгий текст, скороти або подовж кадр")
    if a.video:
        W, H, dur = probe(a.video)
        last = max(c["end"] for c in cues)
        if a.fit and a.script:
            k = dur / last
            for c in cues: c["start"] *= k; c["end"] *= k
            print(f"↔️  Таймінги розтягнуто ×{k:.2f} під відео {dur:.1f} с")
        elif abs(last - dur) > 1:
            problems.append(f"сценарій триває {last:.1f} с, відео — {dur:.1f} с (додай --fit або виправ таблицю)")
    for c in cues: c["start"] += a.offset; c["end"] += a.offset
    for c in cues:
        if c["end"] - c["start"] < MIN_DUR: problems.append(f"«{c['text']}» на екрані лише {c['end']-c['start']:.2f} с")
        if len(c["text"]) > MAX_CHARS + 6: problems.append(f"«{c['text']}» задовгий ({len(c['text'])} символів)")

    # .srt — чистий текст для завантаження на платформу
    with open(os.path.join(out, base + ".srt"), "w", encoding="utf-8") as f:
        for i, c in enumerate(cues, 1): f.write(f"{i}\n{fmt_srt(c['start'])} --> {fmt_srt(c['end'])}\n{c['text']}\n\n")

    # .ass — стиль бренду. Розміри відносно висоти кадру, текст вище нижніх 20% (інтерфейс платформи)
    fs, mv, mlr = round(H * 0.044), round(H * 0.29), round(W * 0.15)
    kw_global = [stem(k) for k in a.keywords.split(",") if len(k.strip()) >= 2]
    wow_state = {"used": False}
    anim = "" if a.no_anim else "{\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)}"
    ev = []
    for c in cues:
        kws = kw_global + [stem(p) for w in strip_emoji(c["screen"]).split() for p in parts(w) if len(p) >= 4]
        ev.append(f"Dialogue: 0,{fmt_ass(c['start'])},{fmt_ass(c['end'])},Brand,,0,0,0,,{anim}{style_text(c['text'], kws, a.wow, wow_state)}")
    ass = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Brand,Manrope ExtraBold,{fs},{WHITE},{WHITE},{INK},&H64000000,0,0,0,0,100,100,2,0,1,{max(3, fs // 17)},3,2,{mlr},{mlr},{mv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n"
    ass_path = os.path.join(out, base + ".ass")
    open(ass_path, "w", encoding="utf-8").write(ass)
    print(f"✅ {len(cues)} субтитрів → {out}/{base}.srt, {base}.ass")
    if a.wow and not wow_state["used"]: problems.append(f"вау-слово «{a.wow}» не знайдено в тексті")
    # Символи, яких немає в шрифті бренду, стануть квадратиками у відео (так колись з «ʼ»)
    font = os.path.join(a.fonts, "Manrope_800ExtraBold.ttf")
    try:
        from fontTools.ttLib import TTFont
        cmap = TTFont(font).getBestCmap()
        miss = sorted({ch for c in cues for ch in c["text"] if not ch.isspace() and ord(ch) not in cmap})
        if miss: problems.append("символів немає в шрифті (будуть квадратики): " + " ".join(miss))
    except ImportError:
        print("ℹ️  перевірку гліфів пропущено: pip install fonttools")
    except OSError:
        print(f"ℹ️  шрифт {font} не знайдено — перевірку гліфів пропущено")

    if a.video:
        dst = os.path.join(out, base + "-subs.mp4")
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", a.video, "-vf", f"ass={ass_path}:fontsdir={a.fonts}",
               "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode: sys.exit("❌ ffmpeg: " + r.stderr[-800:])
        print(f"✅ Відео з субтитрами → {dst}")
    for p in problems: print("⚠️ ", p)
    sys.exit(1 if any("триває" in p for p in problems) else 0)

if __name__ == "__main__":
    main()
