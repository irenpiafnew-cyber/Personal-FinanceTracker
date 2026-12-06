"""Розкадровка «Вдягни шапку»: 20 кадрів (Kling O3 image-to-image з обличчями героїв «Хропіння») + дошка з таймкодами.

  FAL_KEY=... python3 storyboard.py          # план і ціна, нічого не витрачає
  FAL_KEY=... python3 storyboard.py --yes    # генерація (усі запити відправляються разом, ID одразу на диск)
  python3 storyboard.py board                # лише зібрати дошку з готових кадрів
"""
import json, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "hropinnia"))
import hropinnia as H  # noqa: E402  (http, data_uri, plan, fetch, моделі й ціни — одне місце)

OUT = os.path.join(HERE, "output", "storyboard")
REFS = os.path.join(HERE, "..", "hropinnia", "output", "refs")
FACES = [os.path.join(REFS, f) for f in ("babcia_face.png", "did_face.png", "cat_1.png")]

STYLE = ("Pixar-style 3D animated comedy film still, vertical 9:16, warm summer light, expressive faces, no text. "
         "Grandmother has exactly the face of @Image1: grey hair in a low bun, black hexagonal glasses with red-orange temples, "
         "freckles, wearing a lilac house dress with an apron. Grandfather has exactly the face of @Image2: skinny, bald with wispy "
         "white hair, very big ears, blue rectangular glasses, white moustache and goatee. The cat is exactly @Image3: fat fluffy ginger cat. ")
DID_SUMMER = "grandfather in shorts, a white tank top and a straw sun hat, holding a fishing rod and a small bucket"
DID_WINTER = "grandfather bundled in a fur hat with ear flaps, a long red scarf, a thick knitted sweater and mittens"

# (секунда, підпис українською, сцена англійською)
SHOTS = [
    (0.0, "Рука діда тягнеться до клямки", "extreme close-up of an old man's hand reaching for the handle of a wooden front door, cozy hallway, suspense"),
    (1.0, "Дід крадеться навшпиньки, озирається", f"hallway, the {DID_SUMMER} tiptoes toward the front door, looking back over his shoulder with a sneaky grin"),
    (2.5, "Кіт на вішаку округлює очі", "close-up of the fat ginger cat sitting on top of a coat rack, eyes wide open in alarm, looking past the camera"),
    (3.5, "За дідом виростає бабця з вушанкою", f"hallway, the {DID_SUMMER} frozen on one leg mid-step with a guilty face, the grandmother standing right behind him smiling sweetly, holding a fur hat with ear flaps"),
    (5.0, "Вжух — вушанка", "hallway, the grandmother pulls a fur hat with ear flaps onto the grandfather's head (he wears shorts and a tank top), he looks resigned"),
    (6.0, "Вжух-вжух — шарф у три оберти", "hallway, the grandmother wraps a very long red scarf three times around the grandfather's neck, he wears a fur hat, shorts and a tank top"),
    (7.0, "Вжух — светр", "hallway, the grandmother pulls a thick knitted sweater over the grandfather who wears a fur hat and a red scarf, motion blur"),
    (8.0, "Вжух — рукавиці, вудку в рукавицю", f"hallway, the grandmother puts mittens on the {DID_WINTER} and pushes the fishing rod into his mitten, she is proud"),
    (9.0, "Від діда лишились самі окуляри", "close-up: between the fur hat and the red scarf only the grandfather's blue glasses and blinking eyes are visible, helpless look"),
    (10.0, "Двері відчиняються — сліпуче літо", f"view from inside: the front door opens onto a blinding hot sunny village street with heat haze, silhouette of the {DID_WINTER} in the doorway like an astronaut"),
    (11.5, "Сусід на велосипеді ледь не в паркан", f"sunny village street, a neighbor in shorts on a bicycle stares in shock at the {DID_WINTER} and almost crashes into a wooden fence"),
    (13.0, "Крапля поту, окуляри запотіли", "extreme close-up of the grandfather's face between the fur hat and scarf: a big drop of sweat runs down his forehead, his glasses completely fogged up, hot sun"),
    (15.0, "Дід пінгвіном чвалає назад", f"sunny street, the {DID_WINTER} waddles back toward the house like a penguin, seen from behind, heat haze"),
    (17.0, "Бабця в халатику п'є компот з льодом", "house porch in the sun, the grandmother in a light summer dress blissfully sips cold compote with ice cubes from a glass, eyes closed"),
    (18.0, "«О!» — бабця торкається лоба", "close-up: the grandmother touches the grandfather's red sweaty forehead and gasps, huge round shocked eyes behind her glasses, he is still in the fur hat"),
    (20.0, "Дід під трьома ковдрами, ноги в мисці", "cozy bedroom, the grandfather lies in bed under three thick blankets, his bare feet in a basin of steaming water, only his eyes say 'why?!'; the grandmother kneels and rubs his feet"),
    (22.5, "Ложка малинового чаю", "cozy bedroom, the grandmother spoon-feeds raspberry tea to the grandfather tucked under blankets up to his nose, she is caring, he gives up"),
    (24.5, "Дід косить очі на двері", "close-up of the grandfather under blankets up to his nose, eyes sadly looking sideways toward the door"),
    (26.0, "Кіт у панамі тягне вудку з хати", "view through the open bedroom door into the hallway: the fat ginger cat wearing the grandfather's straw sun hat quietly walks out of the house dragging a fishing rod and a small bucket"),
    (28.5, "Кіт підморгує в камеру", "close-up of the fat ginger cat in a straw sun hat standing on the sunny doorstep with a fishing rod, looking into the camera and winking, smug"),
]


def frame_path(i):
    return os.path.join(OUT, f"{i + 1:02d}_{SHOTS[i][0]:04.1f}.png")


def generate(go):
    todo = [i for i in range(len(SHOTS)) if not os.path.exists(frame_path(i))]
    rows = [(f"{SHOTS[i][0]:g} с · {SHOTS[i][1]}", H.M_I2I, H.PRICE[H.M_I2I]) for i in todo]
    if not H.plan(rows, go) or not todo:
        return
    os.makedirs(OUT, exist_ok=True)
    refs = [H.data_uri(p) for p in FACES]
    pend_f = os.path.join(OUT, "pending.json")
    pend = json.load(open(pend_f)) if os.path.exists(pend_f) else {}
    for i in todo:  # спершу відправляємо все й одразу пишемо ID на диск
        if str(i) in pend:
            continue
        sub = H.http("POST", f"{H.QUEUE}/{H.M_I2I}", {"prompt": STYLE + SHOTS[i][2], "image_urls": refs, "num_images": 1,
                                                       "aspect_ratio": "9:16", "resolution": "1K", "output_format": "png"})
        pend[str(i)] = {k: sub[k] for k in ("request_id", "status_url", "response_url")}
        json.dump(pend, open(pend_f, "w"), indent=2)
        print(f"⏳ {i + 1:02d} {SHOTS[i][1]} · {sub['request_id']}", flush=True)
    left = set(todo)
    while left:
        time.sleep(5)
        for i in sorted(left):
            st = H.http("GET", pend[str(i)]["status_url"])
            if st.get("status") != "COMPLETED":
                continue
            res = H.http("GET", pend[str(i)]["response_url"])
            left.discard(i)
            if res.get("images"):
                H.fetch(res["images"][0]["url"], frame_path(i))
            else:
                print(f"❌ {i + 1:02d}: {res.get('detail') or res}")


def board():
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    tiles = []
    for i, (t, cap, _) in enumerate(SHOTS):
        src = frame_path(i)
        if not os.path.exists(src):
            continue
        dst = os.path.join(OUT, "tmp", f"t{i:02d}.jpg"); os.makedirs(os.path.dirname(dst), exist_ok=True)
        end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else 30.0
        cap = cap.replace(":", "\\:").replace("'", "’")
        vf = (f"scale=432:768,pad=432:900:0:0:color=0x1d1a17,"
              f"drawtext=fontfile={font}:text='{t:g}–{end:g} с':x=12:y=12:fontsize=26:fontcolor=white:box=1:boxcolor=0xE4572E@0.9:boxborderw=8,"
              f"drawtext=fontfile={font}:text='{cap}':x=12:y=790:fontsize=19:fontcolor=white")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-vf", vf, "-q:v", "3", dst], check=True)
        tiles.append(dst)
    for n, chunk in enumerate([tiles[:10], tiles[10:]], 1):
        if not chunk:
            continue
        ins = sum((["-i", p] for p in chunk), [])
        k = len(chunk); cols = 5; rows = (k + cols - 1) // cols
        layout = "|".join(f"{(j % cols) * 432}_{(j // cols) * 900}" for j in range(k))
        dst = os.path.join(OUT, f"storyboard_{n}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex",
                        f"xstack=inputs={k}:layout={layout}:fill=0x1d1a17" if k > 1 else "null", "-q:v", "3", dst], check=True)
        print(f"🖼  {os.path.relpath(dst, HERE)}")


if __name__ == "__main__":
    if "board" in sys.argv:
        board()
    else:
        H.key()
        generate("--yes" in sys.argv)
        if "--yes" in sys.argv:
            board()
