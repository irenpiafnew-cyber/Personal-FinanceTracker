"""«Одна безперервна нитка»: медуза → восьминіг → риба, Hailuo 3.0, 2K, 15 с, один кадр без склейок.
python3 video.py        → кошторис
python3 video.py --yes  → output/morph.mp4
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../posylka")); sys.path.insert(0, os.path.join(HERE, "../hropinnia"))
import rw, hropinnia as H  # noqa: E402

OUT = os.path.join(HERE, "output")
COST = 15 * 15 + 3 * 2  # 2K: 15 кр/с + 2 кр за кожне референс-зображення

PROMPT = (
    "One single continuous shot with no cuts and no cross-fades: a seamless physical morph between three translucent deep-sea creatures "
    "from the reference images, in this order: first the iridescent glass jellyfish, then the glass octopus, then the glass fish with veil fins. "
    "0-5 s: the jellyfish pulses slowly, its bell contracting and expanding, long tentacles and frilly lace arms drifting. "
    "5-10 s: the bell stretches and folds into a rounded mantle, the frilly arms thicken and curl into eight elegant octopus arms with suckers, "
    "large eyes slowly open; the octopus swirls gracefully. "
    "10-15 s: the arms gather and flow backward into long silky veil-like fins and a tail, the body elongates into a fish shape, "
    "the glass fish swims forward and turns its head toward the camera. "
    "Truly three-dimensional volumetric look: the camera slowly orbits around the creature with real parallax, floating particles drift "
    "in the foreground and background with deep depth of field, light refracts through the glass body with rainbow iridescence and soft "
    "bioluminescent aqua and lavender glow, coral-pink inner structures. Pure black deep-sea background with faint blue haze. "
    "Photorealistic macro underwater cinematography, smooth slow motion, the creature stays centered and fully in frame, no text."
)


if __name__ == "__main__":
    bal = rw.balance()
    print(f"Hailuo 3.0 · 2K · 15 с · 3 референси · ≈ {COST} кредитів · баланс {bal} → {bal - COST}")
    if "--yes" not in sys.argv:
        sys.exit("Це лише план — нічого не витрачено.")
    assert bal - COST >= 1000, "нижче порогу автопоповнення — зупиняюсь"
    refs = [{"uri": H.data_uri(os.path.join(OUT, f))} for f in ("meduza_3.png", "octopus.png", "fish.png")]
    body = {"model": "hailuo3", "promptText": PROMPT, "promptImage": refs, "resolution": "2k", "duration": 15, "ratio": "9:16"}
    tid = rw.submit("/image_to_video", body, "morph_2k", os.path.join(OUT, "pending_runway.json"))
    rw.fetch(rw.wait(tid)[0], os.path.join(OUT, "morph.mp4"))
    print("баланс після:", rw.balance())
