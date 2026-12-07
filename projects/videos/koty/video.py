"""«Тільки подивимось»: кліпи Runway Kling 3.0 Pro зі старт-кадрів Ірини.
python3 video.py K1        → план і кошторис (безкоштовно)
python3 video.py K1 --yes  → генерація output/clips/K1.mp4
python3 video.py all       → план усіх кліпів
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../posylka")); sys.path.insert(0, os.path.join(HERE, "../hropinnia"))
import rw, hropinnia as H  # noqa: E402

OUT = os.path.join(HERE, "output")
CREDITS_PER_S = 12
LOOK = ("Photo-realistic cinematic Christmas comedy, vertical 9:16, warm festive light, shallow depth of field, no text. "
        "Two cats: SHE is a slim long-haired grey tabby cat with green eyes and a pink satin bow on her ear; "
        "HE is a very fat round orange British-longhair cat with amber eyes and a green knitted scarf. ")

CLIPS = {
    "K1": {"start": "start/1_sofa916.png", "summary": "Cozy living room before Christmas.",
           "shots": [(3, "Static shot: the grey cat slowly turns her head to the ginger cat and blinks sweetly with big pleading eyes; the ginger cat gulps nervously and his scarf slides down a little.")]},
    "K2": {"start": "start/2_window.png", "summary": "Snowy evening Christmas market, the grey cat at a toy shop window.",
           "shots": [(3, "Slow push-in: the grey cat raises one paw and presses it against the glass, her pupils grow huge and reflect the twinkling lights, snow falls softly.")]},
    "K3": {"start": "start/3_shop.png", "summary": "Inside a Christmas decorations shop, the grey cat stands on hind legs with a wicker basket.",
           "shots": [(2, "The grey cat quickly sweeps a glass bauble from the shelf into her basket, then a candle."),
                     (2, "She adds more and more ornaments, the basket overflows, a bauble rolls off the top; she looks delighted.")]},
    "K4": {"start": "start/4_till.png", "summary": "Shop counter with a card terminal; the grey cat sits innocently on the counter.",
           "shots": [(3, "The receipt printer keeps printing a never-ending white receipt that pours down to the floor in big curls; the grey cat sits still with an innocent face."),
                     (2, "The fat ginger cat with the green scarf walks into frame beside the counter, stares at the endless receipt, his eye twitches.")]},
    "K5": {"start": "start/5_street.png", "summary": "Snowy street with festive shop windows at night.",
           "shots": [(3, "The fat ginger cat waddles slowly carrying a huge tower of gift boxes and shopping bags on his back; the grey cat trots lightly beside him with her tail held high."),
                     (2, "The top gift box slips off the tower and bonks the ginger cat on the head; he stops and closes his eyes in silent suffering.")]},
    "K6": {"start": "start/6_tree.png", "summary": "Living room with a Christmas tree, plain shopping bags and gifts; the grey cat sits in an empty cardboard box, the fat ginger cat lies on the carpet.",
           "shots": [(3, "The fat ginger cat lets out a huge exhausted sigh and flattens on the carpet like a pancake."),
                     (4, "The grey cat ignores all the gifts, closes her eyes blissfully and snuggles deeper into the plain cardboard box, purring; the ginger cat slowly turns his head and looks straight into the camera."),
                     (3, "The fat ginger cat squeezes into the same small box next to her, the cardboard bulges and splits at the corner, both cats look completely happy.")]},
}


def body(c):
    shots = c["shots"]
    assert all(len(t) <= 512 for _, t in shots)
    dur = sum(d for d, _ in shots)
    assert 3 <= dur <= 15 and len(shots) <= 6
    b = {"model": "kling3.0_pro", "promptText": LOOK + c["summary"],
         "promptImage": [{"uri": H.data_uri(os.path.join(OUT, c["start"])), "position": "first"}],
         "ratio": "1080:1920", "duration": dur, "audio": False, "cfgScale": 0.6}
    if len(shots) > 1:
        b["providerSettings"] = {"multiPrompt": [{"prompt": t, "duration": d} for d, t in shots], "shotType": "customize"}
    else:
        b["promptText"] += " " + shots[0][1]
    return dur, b


def run(name, go):
    c = CLIPS[name]
    dur, b = body(c)
    cost = dur * CREDITS_PER_S
    print(f"{name}: {dur} с · {len(c['shots'])} план(и) · ≈ {cost} кредитів")
    if not go:
        return cost
    dst = os.path.join(OUT, "clips", f"{name}.mp4")
    if os.path.exists(dst):
        print("  ↪︎ уже є"); return 0
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    tid = rw.submit("/image_to_video", b, f"clip_{name}", os.path.join(OUT, "pending_runway.json"))
    rw.fetch(rw.wait(tid)[0], dst)
    return cost


if __name__ == "__main__":
    names = list(CLIPS) if sys.argv[1:2] == ["all"] else sys.argv[1:2]
    if not names or names[0] not in CLIPS:
        sys.exit(__doc__)
    go = "--yes" in sys.argv
    total = sum(run(n, go) for n in names)
    print(f"Разом ≈ {total} кредитів · баланс {rw.balance()}" + ("" if go else " · це лише план"))
