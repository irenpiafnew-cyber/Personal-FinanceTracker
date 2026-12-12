"""Реклама «Меню оживає»: чізкейк і капучино виростають з фото в меню. 16:9, 10 с.
Kling 3.0 Pro, перший кадр = меню з фото, останній = справжні десерт і кава; 5 планів по 2 с (20 кадрів сторіборду по 0,5 с).
python3 video.py        → кошторис
python3 video.py --yes  → output/menu.mp4
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../posylka")); sys.path.insert(0, os.path.join(HERE, "../hropinnia"))
import rw, hropinnia as H  # noqa: E402

OUT = os.path.join(HERE, "output")
LOOK = ("Photorealistic premium restaurant commercial, realistic iPhone footage. Completely fixed 90-degree overhead camera: "
        "no camera movement, no cuts, no zoom. Natural oak table, open ivory menu, warm natural sunlight from the upper left, consistent lighting. "
        "Realistic physics, dynamic spring animation, beautiful realistic fluid simulation, natural textures. "
        "No magical particles, no glow, no sparkles, no overlays, no text changes, no duplicated objects. Only two black-gloved hands enter the frame.")
SHOTS = [  # кадри сторіборду 1–4, 5–8, 9–12, 13–16, 17–20
    (2, "A pair of black-gloved hands enters from the bottom and one finger touches the printed cheesecake photograph on the left page; "
        "the flat print starts to bulge upward: the white ceramic plate gains real thickness and lifts out of the paper."),
    (2, "Layer by layer the cheesecake physically assembles on the plate: the golden biscuit crust rises, smooth vanilla cream swells on top, "
        "fresh raspberries, blueberries and a mint sprig spring into the air and land naturally on the dessert; it gently bounces and settles."),
    (2, "The gloved finger touches the printed cappuccino photograph on the right page: the saucer, then the white cup and its handle progressively "
        "rise out of the paper and gain real volume."),
    (2, "Elegant intertwined spiral streams of dark espresso and silky white milk rise and pour into the cup, merging and drawing a beautiful "
        "rosetta latte art; the cup gently bounces and settles without spilling."),
    (2, "Natural soft steam rises from the cappuccino, the black-gloved hands slowly withdraw out of frame, revealing the real cheesecake and "
        "cappuccino standing directly on the open menu in warm sunlight; everything is still."),
]
COST = 10 * 12


if __name__ == "__main__":
    bal = rw.balance()
    print(f"Kling 3.0 Pro · 1920×1080 · 10 с · 5 планів · ≈ {COST} кредитів · баланс {bal} → {bal - COST}")
    if "--yes" not in sys.argv:
        sys.exit("Це лише план — нічого не витрачено.")
    assert bal >= COST and all(len(t) <= 512 for _, t in SHOTS)
    body = {"model": "kling3.0_pro", "promptText": LOOK,
            "promptImage": [{"uri": H.data_uri(os.path.join(OUT, "start.png")), "position": "first"},
                            {"uri": H.data_uri(os.path.join(OUT, "end.png")), "position": "last"}],
            "ratio": "1920:1080", "duration": 10, "audio": False, "cfgScale": 0.6,
            "providerSettings": {"multiPrompt": [{"prompt": t, "duration": d} for d, t in SHOTS], "shotType": "customize"}}
    tid = rw.submit("/image_to_video", body, "menu_v1", os.path.join(OUT, "pending_runway.json"))
    rw.fetch(rw.wait(tid)[0], os.path.join(OUT, "menu.mp4"))
    print("баланс після:", rw.balance())
