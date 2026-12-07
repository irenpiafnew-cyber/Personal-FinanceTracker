"""«Посилка» — відео через Runway Kling 3.0 Pro, багатоплановий кліп (до 6 планів), старт з еталона локації.

  python3 video.py A          # план: плани кліпу, тривалість, кредити (нічого не витрачає)
  python3 video.py A --yes    # генерація одного кліпу → output/clips/A.mp4
Один кліп за запуск: спершу перевіряємо, потім наступний.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "hropinnia"))
import rw  # noqa: E402
import hropinnia as H  # noqa: E402  (data_uri — стиснення великих PNG)

OUT = os.path.join(HERE, "output")
CREDITS_PER_S = 12  # kling3.0_pro без аудіо (docs.dev.runwayml.com/guides/pricing.md)

LOOK = ("Pixar-style 3D animated comedy, vertical 9:16, warm cinematic light, expressive faces, no text, no subtitles. "
        "Grandmother: grey hair in a low bun, black hexagonal glasses with red-orange temples, freckles, lilac dress, flowered apron. "
        "Grandfather: skinny, bald with wispy white hair, very big ears, blue rectangular glasses, white moustache and goatee, cream cable-knit sweater, brown trousers. "
        "Fat fluffy ginger cat. ")
DAUGHTER = ("Young woman about 35: chestnut-brown hair in a ponytail, the same black hexagonal glasses with red-orange temples, "
            "green eyes, freckles, beige trench coat over a cream knitted sweater. ")

CLIPS = {
    "A": {"start": "masters/kitchen_2.png", "look": LOOK,
          "summary": "Cozy village kitchen in the evening. The grandparents pack a parcel for their daughter who lives far away; the ginger cat sneaks into the box.",
          "shots": [
              (2, "Extreme close-up: the grandmother's hands push a jar of jam wrapped in a man's grey wool sock into an open cardboard box full of jars."),
              (2, "Medium shot: the grandfather holds out one more jar with a 'seriously?' face; the grandmother takes it and firmly squeezes it into the overfull box."),
              (2, "Close-up: the grandmother gently places a small framed photo of herself and the grandfather on top of the parcel and strokes it with one finger, tender sad smile."),
              (2, "Medium shot: the box will not close, the grandfather sits on the lid, it springs up and bounces him into the air, the grandmother laughs."),
              (2, "Medium shot: the grandfather wraps the box with packing tape and tapes his own sleeve to it; behind them the ginger cat slips into a gap of the box, its tail disappears."),
          ]},
    # A2 замінює 4–10 с кліпу А: стара коробка замала → велетенська коробка з-під холодильника; фото батьків такими, як зараз
    "A2": {"start": "masters/A2_start_1.png", "look": LOOK,
           "summary": "Cozy village kitchen in the evening. The old box was too small, so the grandparents now pack a GIGANTIC refrigerator-size cardboard box, taller than them, for their daughter who lives far away.",
           "shots": [
               (2, "Close-up: the grandmother's hands gently place the small wooden-framed photo of the elderly couple on top of the jars inside the gigantic box and stroke it with one finger, tender sad smile."),
               (2, "Wide shot of the kitchen: a GIGANTIC refrigerator-size cardboard box, taller than the grandparents; the grandfather climbs on a stool and sits on its lid to close it, the lid springs up and bounces him into the air, the grandmother laughs."),
               (2, "Medium-wide shot: the grandfather wraps the gigantic box with packing tape; the fat ginger cat jumps clearly into the gap at the top of the gigantic box, only its fluffy tail sticks out and then disappears inside."),
           ]},
    "A3": {"start": "masters/A3_start.png", "look": LOOK,
           "summary": "Cozy village kitchen in the evening. The grandparents pack a GIGANTIC refrigerator-size cardboard box, taller than them, for their daughter who lives far away. Static camera, all three characters stay in frame.",
           "shots": [
               (2, "Wide shot: the grandfather on the wooden stool leans over and presses the lid flaps of the gigantic box down with both hands, the flaps spring back up and bounce him, he wobbles on the stool; the grandmother laughs, hands on her cheeks."),
               (2, "Same wide shot: while the grandfather pulls a long strip of packing tape, the fat ginger cat leaps from the chair high into the open top of the gigantic box; its fluffy tail sticks out for a moment and disappears inside. Nobody notices."),
           ]},
    "B": {"start": "masters/post.png", "look": LOOK,
          "summary": "Small post office. The grandparents send a gigantic parcel; a young clerk is shocked.",
          "shots": [
              (2, "Wide shot: the tiny grandparents push the gigantic tilting cardboard parcel on a hand truck to the counter, proud."),
              (2, "Close-up: the young clerk with a black ponytail slowly looks up at the parcel, mouth open, her pen drops."),
              (2, "Medium shot: the parcel lands on the scales, the needle spins past the maximum and the scales bend with a creak; the grandparents smile proudly."),
              (2, "Medium shot: the grandfather shakes an empty wallet, the grandmother pulls a roll of banknotes out of a knotted handkerchief and slaps it on the counter; the parcel rides away on a conveyor belt, the box wiggles, they wave goodbye."),
          ]},
    "V": {"start": "masters/flat_1.png", "look": DAUGHTER + "Pixar-style 3D animated film, vertical 9:16, cinematic, no text, no subtitles. ",
          "summary": "Small rented apartment in a foreign city at night, rain on the window. The daughter, alone and tired, opens the parcel from her parents.",
          "shots": [
              (2, "Wide shot: the young woman comes home from work, wet from the rain, alone; city lights and rain behind the big window."),
              (2, "Medium shot: she finds the gigantic refrigerator-size cardboard parcel, taller than her, in the middle of the room and cuts the tape open with her keys, surprised."),
              (2, "Close-up: warm golden light pours out of the open box onto her face; she pulls out a jar of jam wrapped in a man's grey wool sock and laughs."),
              (2, "Close-up: she holds the small wooden-framed photo of her elderly parents as they are now (grey-haired grandmother in black hexagonal glasses, bald grandfather with big ears and blue glasses); her smile trembles, tears in her eyes, she presses it to her heart."),
              (2, "Medium shot: she sits on the floor in hand-knitted wool socks wrapped in a blanket next to the box, hugging a jar, tangerines and a candle around, cozy."),
              (2, "Medium shot: a fat fluffy ginger cat pops out of the box with a dumpling in its mouth and winks at the camera; she laughs through tears."),
          ]},
}


def body(c):
    shots = c["shots"]
    assert all(len(t) <= 512 for _, t in shots), "план довший за 512 символів"
    dur = sum(d for d, _ in shots)
    assert 3 <= dur <= 15 and len(shots) <= 6
    prompt = c["look"] + c["summary"]
    assert len(prompt) <= 2500
    return dur, {"model": "kling3.0_pro", "promptText": prompt, "promptImage": [{"uri": H.data_uri(os.path.join(OUT, c["start"])), "position": "first"}],
                 "ratio": "1080:1920", "duration": dur, "audio": False, "cfgScale": 0.6,
                 "providerSettings": {"multiPrompt": [{"prompt": t, "duration": d} for d, t in shots], "shotType": "customize"}}


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else ""
    if name not in CLIPS:
        sys.exit(__doc__)
    c = CLIPS[name]
    dur, b = body(c)
    t = 0
    for d, txt in c["shots"]:
        print(f"  {t:>2}–{t + d:<2} с  {txt}"); t += d
    bal = rw.balance()
    cost = dur * CREDITS_PER_S
    print(f"\nКліп {name}: {dur} с · {len(c['shots'])} планів · старт {c['start']} · ≈ {cost} кредитів · баланс {bal} → {bal - cost}")
    if "--yes" not in sys.argv:
        sys.exit("Це лише план — нічого не витрачено.")
    if bal < cost:
        sys.exit("❌ не вистачає кредитів")
    dst = os.path.join(OUT, "clips", f"{name}.mp4")
    if os.path.exists(dst):
        sys.exit(f"↪︎ {dst} уже є — видали, щоб перегенерувати")
    tid = rw.submit("/image_to_video", b, f"clip_{name}", os.path.join(OUT, "pending_runway.json"))
    rw.fetch(rw.wait(tid)[0], dst)
    print("баланс після:", rw.balance())
