"""Мія, пілот «Перший танець»: 2 кліпи Kling 3.0 Pro по 15 с.
python3 video.py         → план і кошторис (безкоштовно)
python3 video.py --yes   → D1 з майстер-кадру, потім D2 з останнього кадру D1
"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../posylka")); sys.path.insert(0, os.path.join(HERE, "../hropinnia"))
import rw, hropinnia as H  # noqa: E402

OUT = os.path.join(HERE, "output")
CREDITS_PER_S = 12
LOOK = ("Stop-motion style handmade knitted doll character dancing alone on a seamless warm light-grey studio backdrop with a soft shadow. "
        "She is tall and slender with elongated legs, porcelain face, green eyes, coral lips, copper-red hair in a fluffy high bun, "
        "cropped bright blue-green knitted cardigan with coral buttons, cream pleated skirt, cream knee socks, coral ballet flats, thin aqua bracelet. "
        "STATIC locked camera, full body always in frame from head to toe, smooth graceful rhythmic dance to an upbeat pop song, no text, no other characters.")

CLIPS = {
    "D1": [
        (2, "She stands perfectly still like a doll on a shelf, then suddenly blinks and tilts her head, listening to the music."),
        (3, "She starts bouncy steps in place on the beat, shoulders popping up and down one after another, snapping her fingers."),
        (2, "Three light tiptoe steps to the side with delicate wavy hands, flirty smile."),
        (2, "She does a full spin on one foot, the pleated skirt flares out beautifully."),
        (3, "Playful puppet-like moves: sharp stops of arms and head on every beat, she stays the same knitted girl."),
        (3, "A high kick forward, then a confident catwalk step with one hand on her hip."),
    ],
    "D2": [
        (3, "She jumps lightly crossing her legs in the air and lands softly on her toes."),
        (2, "She trips over her own foot and wobbles, arms flailing, surprised face."),
        (2, "She turns the stumble into an elegant double pirouette, proud smile."),
        (3, "A smooth body wave from head to toes with both arms raised above her head."),
        (3, "She glides backwards with a moonwalk, sliding smoothly across the floor."),
        (2, "She stops, faces the camera, winks and touches her bracelet."),
    ],
}


def body(name, start):
    shots = CLIPS[name]
    assert all(len(t) <= 512 for _, t in shots) and len(shots) <= 6
    dur = sum(d for d, _ in shots)
    assert 3 <= dur <= 15 and len(LOOK) <= 2500
    return dur, {"model": "kling3.0_pro", "promptText": LOOK,
                 "promptImage": [{"uri": H.data_uri(start), "position": "first"}],
                 "ratio": "1080:1920", "duration": dur, "audio": False, "cfgScale": 0.6,
                 "providerSettings": {"multiPrompt": [{"prompt": t, "duration": d} for d, t in shots], "shotType": "customize"}}


def last_frame(mp4, png):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.1", "-i", mp4, "-frames:v", "1", png], check=True)


if __name__ == "__main__":
    go = "--yes" in sys.argv
    total = sum(sum(d for d, _ in s) for s in CLIPS.values()) * CREDITS_PER_S
    bal = rw.balance()
    print(f"2 кліпи × 15 с · ≈ {total} кредитів · баланс {bal} → {bal - total}")
    if not go:
        sys.exit("Це лише план — нічого не витрачено.")
    assert bal - total >= 1000, "нижче порогу автопоповнення — зупиняюсь"
    os.makedirs(os.path.join(OUT, "clips"), exist_ok=True)
    pend = os.path.join(OUT, "pending_runway.json")
    start = os.path.join(OUT, "refs", "miia_master.png")
    for name in CLIPS:
        dst = os.path.join(OUT, "clips", f"{name}.mp4")
        if not os.path.exists(dst):
            _, b = body(name, start)
            tid = rw.submit("/image_to_video", b, f"clip_{name}", pend)
            rw.fetch(rw.wait(tid)[0], dst)
        start = os.path.join(OUT, "clips", f"{name}_last.png")
        last_frame(dst, start)
    print("баланс після:", rw.balance())
