"""«Посилка»: картка доньки + розкадровка (Kling O3 image-to-image з обличчями героїв «Хропіння»).

  FAL_KEY=... python3 posylka.py daughter [--yes]   # картка доньки, 2 варіанти
  FAL_KEY=... python3 posylka.py frames [--yes]     # 17 кадрів розкадровки (потрібна output/refs/daughter.png)
  python3 posylka.py board                          # дошки з таймкодами з готових кадрів
Без --yes лише план і ціна. Запити відправляються разом, ID одразу на диск (output/pending.json).
"""
import hashlib, json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hropinnia"))
import hropinnia as H  # noqa: E402

OUT = os.path.join(HERE, "output")
HREFS = os.path.join(HERE, "..", "hropinnia", "output", "refs")
BABCIA, DID, CAT = (os.path.join(HREFS, f) for f in ("babcia_face.png", "did_face.png", "cat_1.png"))
DAUGHTER = os.path.join(OUT, "refs", "daughter.png")

DAUGHTER_PROMPT = ("3D animated character, Pixar-style clay look, character sheet, full body front view, neutral light background. "
                   "A woman around 35, the adult daughter of the grandmother in @Image1: clearly the same family face — same round soft face, "
                   "green eyes, light freckles, full lips, and the same black hexagonal oversized glasses with red-orange temples — but young, "
                   "with long chestnut-brown hair in a loose ponytail, tired but kind eyes, beige trench coat over a cream knitted sweater, "
                   "dark jeans, ankle boots, carrying a shoulder bag. Warm, relatable, slightly tired city look.")

STYLE = ("Pixar-style 3D animated film still, vertical 9:16, expressive faces, cinematic warm lighting, no text, no letters, "
         "exaggerated cartoon comedy. ")
LOOK = {  # одяг задаємо словами: з фото беремо лише обличчя
    "babcia": "the grandmother has exactly the face of @Image{n}: grey hair in a low bun, black hexagonal glasses with red-orange temples, freckles, wearing a plain lilac house dress, a flowered apron and a knitted cardigan",
    "did": "the grandfather has exactly the face of @Image{n}: skinny, bald with wispy white hair, very big ears, blue rectangular glasses, white moustache and goatee, cream knitted sweater and brown trousers",
    "cat": "the cat is exactly @Image{n}: fat fluffy ginger cat",
    "daughter": "the young woman is exactly @Image{n}",
}
NAMES = {"babcia": "the grandmother", "did": "the grandfather", "cat": "the ginger cat", "daughter": "the young woman (the daughter)"}
CAST_A = ("babcia", "did", "cat")


def cast_prompt(cast):
    who = ", ".join(NAMES[c] for c in cast)
    looks = "; ".join(LOOK[c].format(n=k + 1) for k, c in enumerate(cast))
    return (f"ONLY these characters are in the frame: {who}. Nobody else, no other family members"
            f"{' except the clerk described' if False else ''}. {looks}. ")


HOME = "cozy old kitchen in the evening, warm lamp light, "
POST = "small busy post office with a counter and parcel scales, daylight, "
FLAT = "small modern rented apartment in a foreign city at night, rain on the big window, city lights outside, "

# (секунда, підпис, сцена)
SHOTS = [
    (0.0, "Банка в дідовій шкарпетці", ("babcia",), HOME + "extreme close-up of the grandmother's hands pushing a jar of jam wrapped in a man's wool sock into a cardboard box"),
    (1.5, "Гора гостинців, коробка повна", CAST_A, HOME + "wide shot: the table piled high with jars of jam and pickles, frozen dumplings, knitted socks, tangerines and a fir branch; the grandmother packs a full cardboard box, the grandfather watches, the ginger cat on a chair"),
    (3.0, "«Ще одну банку!»", CAST_A, HOME + "the grandfather brings one more jar with a 'seriously?' face, the grandmother firmly squeezes it into the overfull box"),
    (4.5, "Фото їх двох зверху", CAST_A, HOME + "close-up: the grandmother gently places a small framed photo of herself and the grandfather on top of the parcel and strokes it with a finger, quiet tender sad smile"),
    (6.0, "Дід сідає на коробку", CAST_A, HOME + "the grandfather sits on the overfull box to close it, the lid springs up and bounces him in the air, comedic, the grandmother laughs"),
    (8.0, "Скотч — дід приклеївся, кіт пірнає", CAST_A, HOME + "the grandfather wraps the box with packing tape and accidentally tapes his own sleeve to it; the ginger cat sneaks into a gap of the box, only its tail visible; the grandmother rolls her eyes"),
    (10.0, "Коробка вища за них", ("babcia", "did"), POST + "the grandmother and the grandfather push a hand truck with a gigantic cardboard parcel twice as tall as them, almost touching the ceiling through the post office door, proud"),
    (11.5, "Працівниця пошти: окуляри сповзають", (), POST + "close-up of a young post office clerk (the only person in the frame) behind the counter slowly looking up at the gigantic parcel, her glasses sliding down her nose, shocked"),
    (13.0, "Ваги зашкалюють", ("babcia", "did"), POST + "the gigantic parcel on the post office scales, the needle spins past the maximum, the scales bend and creak; the grandmother and the grandfather stand proudly next to it, cartoon exaggeration"),
    (15.0, "Заначка з хустинки", ("babcia", "did"), POST + "the grandfather shakes an empty wallet helplessly while the grandmother proudly pulls a roll of banknotes out of a knotted handkerchief and slaps it on the counter"),
    (16.5, "Коробка їде, вони махають", ("babcia", "did"), POST + "the gigantic parcel rides away on a conveyor belt, the grandmother waves goodbye to it, the grandfather hugs her shoulders; the box wiggles slightly"),
    (18.0, "Донька сама в чужому місті", ("daughter",), FLAT + "the daughter comes home from work, wet from the rain, tired and alone, takeaway coffee and a laptop on the table"),
    (20.0, "Коробка під дверима", ("daughter",), FLAT + "the same gigantic cardboard parcel, almost touching the ceiling, stands in the middle of the small apartment, the daughter cuts the tape open with keys, surprised"),
    (22.0, "Тепле світло і банка в татовій шкарпетці", ("daughter",), FLAT + "warm golden glow pours out of the opened box onto her face; the young woman pulls out a jar of jam wrapped in a man's wool sock and laughs"),
    (24.0, "Фото батьків — сльози", ("daughter",), FLAT + "close-up: the daughter holds the small framed photo of her elderly parents, her smile trembling, eyes full of tears, presses the photo to her heart"),
    (26.0, "Мамині шкарпетки — чужа квартира стала домом", ("daughter",), FLAT + "the daughter in hand-knitted wool socks sits wrapped in a blanket on the floor next to the open box, hugging a jar, surrounded by tangerines and a fir branch, a candle glowing, cozy"),
    (28.0, "Кіт з вареником підморгує", ("daughter", "cat"), FLAT + "the fat ginger cat pops out of the parcel with a dumpling in its mouth and winks at the camera; the daughter laughs through tears"),
]


def submit_all(jobs, pend_f):
    """jobs: [(tag, args, dst[, model])] — відправити все, ID на диск, потім забрати результати."""
    pend = json.load(open(pend_f)) if os.path.exists(pend_f) else {}
    for tag, args, _, *m in jobs:
        if tag in pend:
            continue
        sub = H.http("POST", f"{H.QUEUE}/{m[0] if m else H.M_I2I}", args)
        pend[tag] = {k: sub[k] for k in ("request_id", "status_url", "response_url")}
        json.dump(pend, open(pend_f, "w"), indent=2)
        print(f"⏳ {tag} · {sub['request_id']}", flush=True)
    left = {j[0]: j[2] for j in jobs}
    while left:
        time.sleep(5)
        for tag in list(left):
            if H.http("GET", pend[tag]["status_url"]).get("status") != "COMPLETED":
                continue
            res = H.http("GET", pend[tag]["response_url"])
            dst = left.pop(tag)
            imgs = res.get("images") or []
            if not imgs:
                print(f"❌ {tag}: {res.get('detail') or res}")
            for k, im in enumerate(imgs):
                H.fetch(im["url"], dst if len(imgs) == 1 else dst.replace(".png", f"_{k + 1}.png"))


# Еталонні кадри локацій: від них генеруються всі кадри локації (той самий одяг, меблі, світло) і стартові кадри відео
MASTERS = {
    "kitchen": (CAST_A, HOME + "wide establishing shot of a cozy old Ukrainian village kitchen: wooden table by the window, shelves with jars, "
                "embroidered towel, warm lamp. The grandmother stands at the table packing an open cardboard box, the grandfather stands next "
                "to her holding a jar, the ginger cat sits on a chair watching. On the table: jars of jam and pickles, frozen dumplings, "
                "knitted wool socks, tangerines, a fir branch."),
    "post": (("babcia", "did"), POST + "wide shot of a small old-fashioned post office with a wooden counter and big parcel scales with a round dial. "
             "ABSURDLY GIGANTIC brown cardboard parcel wrapped in tape, like a wardrobe: it fills half of the room, FOUR times taller than the "
             "grandparents, squashed against the ceiling and bending the ceiling lamp. The tiny grandmother and the tiny grandfather push it on a "
             "small hand truck from behind, proud and smiling. Behind the counter: a YOUNG post office clerk, a girl about 22 with straight black hair "
             "in a ponytail, no glasses, blue uniform shirt — she does NOT look like the grandmother — stares up at the parcel with her mouth open. "
             "The only elderly woman in the frame is the grandmother. Cartoon exaggeration of scale."),
    "flat": (("daughter",), FLAT + "wide shot: small modern apartment, a table with a laptop and takeaway coffee, a big window with rain and city "
             "lights, a sofa with a grey blanket. The young woman stands in the middle of the room in her beige coat, tired, alone."),
}


def master_path(name, k=None):
    return os.path.join(OUT, "masters", f"{name}{'' if k is None else f'_{k}'}.png")


def masters(go):
    todo = [n for n in MASTERS if not os.path.exists(master_path(n, 1))]
    if not H.plan([(f"еталон «{n}» — 2 варіанти", H.M_I2I, 2 * H.PRICE[H.M_I2I]) for n in todo], go) or not todo:
        return
    os.makedirs(os.path.join(OUT, "masters"), exist_ok=True)
    files = {"babcia": BABCIA, "did": DID, "cat": CAT, "daughter": DAUGHTER}
    jobs = []
    for n in todo:
        cast, scene = MASTERS[n]
        tag = f"master_{n}_" + hashlib.md5(scene.encode()).hexdigest()[:6]  # новий промпт = новий запит, не старий результат
        jobs.append((tag, {"prompt": STYLE + cast_prompt(cast) + scene, "image_urls": [H.data_uri(files[c]) for c in cast],
                                     "num_images": 2, "aspect_ratio": "9:16", "resolution": "2K", "output_format": "png"},
                     master_path(n)))
    submit_all(jobs, os.path.join(OUT, "pending.json"))


def frame_path(i):
    return os.path.join(OUT, "storyboard", f"{i + 1:02d}_{SHOTS[i][0]:04.1f}.png")


def daughter(go):
    dst = os.path.join(OUT, "refs", "daughter_v.png")
    if not H.plan([("картка доньки — 2 варіанти", H.M_I2I, 2 * H.PRICE[H.M_I2I])], go):
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    submit_all([("daughter", {"prompt": DAUGHTER_PROMPT, "image_urls": [H.data_uri(BABCIA)], "num_images": 2,
                              "aspect_ratio": "3:4", "resolution": "1K", "output_format": "png"}, dst)], os.path.join(OUT, "pending.json"))


def frames(go):
    todo = [i for i in range(len(SHOTS)) if not os.path.exists(frame_path(i))]
    if not os.path.exists(DAUGHTER):
        sys.exit("❌ немає output/refs/daughter.png — спершу обери картку доньки")
    if not H.plan([(f"{SHOTS[i][0]:g} с · {SHOTS[i][1]}", H.M_I2I if SHOTS[i][2] else H.M_T2I, H.PRICE[H.M_I2I]) for i in todo], go) or not todo:
        return
    os.makedirs(os.path.join(OUT, "storyboard"), exist_ok=True)
    files = {"babcia": BABCIA, "did": DID, "cat": CAT, "daughter": DAUGHTER}
    uri = {k: H.data_uri(v) for k, v in files.items()}
    jobs = []
    for i in todo:
        t, cap, cast, scene = SHOTS[i]
        args = {"prompt": STYLE + (cast_prompt(cast) if cast else "") + scene, "num_images": 1, "aspect_ratio": "9:16",
                "resolution": "1K", "output_format": "png"}
        if cast:
            args["image_urls"] = [uri[c] for c in cast]
        model = H.M_I2I if cast else H.M_T2I
        jobs.append((f"v2_frame{i + 1:02d}", args, frame_path(i), model))
    submit_all(jobs, os.path.join(OUT, "pending.json"))


def board():
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    tiles = []
    for i, (t, cap, *_) in enumerate(SHOTS):
        if not os.path.exists(frame_path(i)):
            continue
        end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else 30.0
        dst = os.path.join(OUT, "tmp", f"t{i:02d}.jpg"); os.makedirs(os.path.dirname(dst), exist_ok=True)
        cap = cap.replace(":", "\\:").replace("'", "’")
        vf = (f"scale=432:768,pad=432:880:0:0:color=0x1d1a17,"
              f"drawtext=fontfile={font}:text='{t:g}–{end:g} с':x=12:y=12:fontsize=26:fontcolor=white:box=1:boxcolor=0xE4572E@0.9:boxborderw=8,"
              f"drawtext=fontfile={font}:text='{cap}':x=12:y=790:fontsize=17:fontcolor=white")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", frame_path(i), "-vf", vf, "-q:v", "3", dst], check=True)
        tiles.append(dst)
    groups = [tiles[:6], tiles[6:11], tiles[11:]]  # А пакування, Б пошта, В донька
    for n, chunk in enumerate(groups, 1):
        if not chunk:
            continue
        ins = sum((["-i", p] for p in chunk), [])
        k = len(chunk); cols = min(k, 6)
        layout = "|".join(f"{(j % cols) * 432}_{(j // cols) * 880}" for j in range(k))
        dst = os.path.join(OUT, f"storyboard_{'ABV'[n - 1]}.jpg")
        fc = f"xstack=inputs={k}:layout={layout}:fill=0x1d1a17" if k > 1 else "null"
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-q:v", "3", dst], check=True)
        print(f"🖼  {os.path.relpath(dst, HERE)}")


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) > 1 else ""
    go = "--yes" in sys.argv
    if stage == "board":
        board()
    elif stage in ("daughter", "frames", "masters"):
        H.key()
        {"daughter": daughter, "frames": frames, "masters": masters}[stage](go)
        if stage == "frames" and go:
            board()
    else:
        print(__doc__)
