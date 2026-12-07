"""Монтаж «Тільки подивимось»: без підписів і без звуку (музику Ірина додає в TikTok).
python3 montage.py → output/Koty.mp4 (легкий файл для телефона)
"""
import subprocess, pathlib

OUT = pathlib.Path(__file__).parent / "output"
W, H, FPS = 1080, 1920, 24

EDL = [  # (кліп, від, до), секунди
    ("K1", 0.0, 3.0),   # диван: «тільки подивимось»
    ("K2", 0.0, 3.0),   # вітрина
    ("K3", 0.0, 4.0),   # кошик переповнюється
    ("K4", 0.0, 3.0),   # чек до підлоги (далі з'являється чужий рудий — обрізано)
    ("K5", 0.0, 5.0),   # вулиця: гора подарунків
    ("K6", 0.0, 10.0),  # ялинка: коробка
]


def main():
    inputs, parts = [], []
    for k, (c, a, b) in enumerate(EDL):
        inputs += ["-i", str(OUT / "clips" / f"{c}.mp4")]
        parts.append(f"[{k}:v]trim={a}:{b},setpts=PTS-STARTPTS,scale={W}:{H},fps={FPS},setsar=1,format=yuv420p[v{k}]")
    n = len(EDL)
    fc = ";".join(parts) + ";" + "".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[out]"
    dst = OUT / "Koty.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[out]",
                    "-c:v", "libx264", "-crf", "22", "-preset", "slow", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(dst)], check=True)
    print("✅", dst)


if __name__ == "__main__":
    main()
