"""«Посилка»: картка доньки + розкадровка (Kling O3 image-to-image з обличчями героїв «Хропіння»).

  FAL_KEY=... python3 posylka.py daughter [--yes]   # картка доньки, 2 варіанти
  FAL_KEY=... python3 posylka.py frames [--yes]     # 17 кадрів розкадровки (потрібна output/refs/daughter.png)
  python3 posylka.py board                          # дошки з таймкодами з готових кадрів
Без --yes лише план і ціна. Запити відправляються разом, ID одразу на диск (output/pending.json).
"""
import json, os, subprocess, sys, time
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

STYLE = ("Pixar-style 3D animated film still, vertical 9:16, expressive faces, cinematic warm lighting, no text, no letters. "
         "Grandmother has exactly the face of @Image1: grey hair in a low bun, black hexagonal glasses with red-orange temples, freckles, "
         "lilac house dress with an apron and a cardigan. Grandfather has exactly the face of @Image2: skinny, bald with wispy white hair, "
         "very big ears, blue rectangular glasses, white moustache and goatee, cream knitted sweater and brown trousers. "
         "The cat is exactly @Image3: fat fluffy ginger cat. The daughter is exactly @Image4. ")
HOME = "cozy old kitchen in the evening, warm lamp light, "
POST = "small busy post office with a counter and parcel scales, daylight, "
FLAT = "small modern rented apartment in a foreign city at night, rain on the big window, city lights outside, "

# (секунда, підпис, сцена)
SHOTS = [
    (0.0, "Банка в дідовій шкарпетці", HOME + "extreme close-up of the grandmother's hands pushing a jar of jam wrapped in a man's wool sock into a cardboard box"),
    (1.5, "Гора гостинців, коробка повна", HOME + "wide shot: the table piled high with jars of jam and pickles, frozen dumplings, knitted socks, tangerines and a fir branch; the grandmother packs a full cardboard box, the grandfather watches, the ginger cat on a chair"),
    (3.0, "«Ще одну банку!»", HOME + "the grandfather brings one more jar with a 'seriously?' face, the grandmother firmly squeezes it into the overfull box"),
    (4.5, "Фото їх двох зверху", HOME + "close-up: the grandmother gently places a small framed photo of herself and the grandfather on top of the parcel and strokes it with a finger, quiet tender sad smile"),
    (6.0, "Дід сідає на коробку", HOME + "the grandfather sits on the overfull box to close it, the lid springs up and bounces him in the air, comedic, the grandmother laughs"),
    (8.0, "Скотч — дід приклеївся, кіт пірнає", HOME + "the grandfather wraps the box with packing tape and accidentally tapes his own sleeve to it; the ginger cat sneaks into a gap of the box, only its tail visible; the grandmother rolls her eyes"),
    (10.0, "Коробка вища за них", POST + "the grandmother and the grandfather push a hand truck with a gigantic cardboard parcel taller than them through the post office door, proud"),
    (11.5, "Працівниця пошти: окуляри сповзають", POST + "close-up of a young post office clerk behind the counter slowly looking up at the gigantic parcel, her glasses sliding down her nose, shocked"),
    (13.0, "Ваги зашкалюють", POST + "the gigantic parcel on the post office scales, the needle spins past the maximum, the scales bend and creak, cartoon exaggeration"),
    (15.0, "Заначка з хустинки", POST + "the grandfather shakes an empty wallet helplessly while the grandmother proudly pulls a roll of banknotes out of a knotted handkerchief and slaps it on the counter"),
    (16.5, "Коробка їде, вони махають", POST + "the gigantic parcel rides away on a conveyor belt, the grandmother waves goodbye to it, the grandfather hugs her shoulders; the box wiggles slightly"),
    (18.0, "Донька сама в чужому місті", FLAT + "the daughter comes home from work, wet from the rain, tired and alone, takeaway coffee and a laptop on the table"),
    (20.0, "Коробка під дверима", FLAT + "the gigantic cardboard parcel stands in the middle of the small apartment, the daughter cuts the tape open with keys, surprised"),
    (22.0, "Тепле світло і банка в татовій шкарпетці", FLAT + "warm golden glow pours out of the opened box onto the daughter's face; she pulls out a jar of jam wrapped in a man's wool sock and laughs"),
    (24.0, "Фото батьків — сльози", FLAT + "close-up: the daughter holds the small framed photo of her elderly parents, her smile trembling, eyes full of tears, presses the photo to her heart"),
    (26.0, "Мамині шкарпетки — чужа квартира стала домом", FLAT + "the daughter in hand-knitted wool socks sits wrapped in a blanket on the floor next to the open box, hugging a jar, surrounded by tangerines and a fir branch, a candle glowing, cozy"),
    (28.0, "Кіт з вареником підморгує", FLAT + "the fat ginger cat pops out of the parcel with a dumpling in its mouth and winks at the camera; the daughter laughs through tears"),
]


def submit_all(jobs, pend_f):
    """jobs: [(tag, args, dst)] — відправити все, ID на диск, потім забрати результати."""
    pend = json.load(open(pend_f)) if os.path.exists(pend_f) else {}
    for tag, args, _ in jobs:
        if tag in pend:
            continue
        sub = H.http("POST", f"{H.QUEUE}/{H.M_I2I}", args)
        pend[tag] = {k: sub[k] for k in ("request_id", "status_url", "response_url")}
        json.dump(pend, open(pend_f, "w"), indent=2)
        print(f"⏳ {tag} · {sub['request_id']}", flush=True)
    left = {tag: dst for tag, _, dst in jobs}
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
    if not H.plan([(f"{SHOTS[i][0]:g} с · {SHOTS[i][1]}", H.M_I2I, H.PRICE[H.M_I2I]) for i in todo], go) or not todo:
        return
    os.makedirs(os.path.join(OUT, "storyboard"), exist_ok=True)
    refs = [H.data_uri(p) for p in (BABCIA, DID, CAT, DAUGHTER)]
    jobs = [(f"frame{i + 1:02d}", {"prompt": STYLE + SHOTS[i][2], "image_urls": refs, "num_images": 1, "aspect_ratio": "9:16",
                                   "resolution": "1K", "output_format": "png"}, frame_path(i)) for i in todo]
    submit_all(jobs, os.path.join(OUT, "pending.json"))


def board():
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    tiles = []
    for i, (t, cap, _) in enumerate(SHOTS):
        if not os.path.exists(frame_path(i)):
            continue
        end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else 30.0
        dst = os.path.join(OUT, "tmp", f"t{i:02d}.jpg"); os.makedirs(os.path.dirname(dst), exist_ok=True)
        cap = cap.replace(":", "\\:").replace("'", "’")
        vf = (f"scale=432:768,pad=432:880:0:0:color=0x1d1a17,"
              f"drawtext=fontfile={font}:text='{t:g}–{end:g} с':x=12:y=12:fontsize=26:fontcolor=white:box=1:boxcolor=0xE4572E@0.9:boxborderw=8,"
              f"drawtext=fontfile={font}:text='{cap}':x=12:y=790:fontsize=19:fontcolor=white")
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
    elif stage in ("daughter", "frames"):
        H.key()
        {"daughter": daughter, "frames": frames}[stage](go)
        if stage == "frames" and go:
            board()
    else:
        print(__doc__)
