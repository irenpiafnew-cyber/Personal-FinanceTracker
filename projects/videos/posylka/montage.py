"""Монтаж «Посилки»: кліпи Runway + вставка-фото з повільним наближенням.
Без звуку (за рішенням Ірини: музику додає на платформі). Безкоштовно.
python3 montage.py → output/posylka_final.mp4
"""
import subprocess, pathlib

OUT = pathlib.Path(__file__).parent / "output"
W, H, FPS = 1080, 1920, 24

# (джерело, від, до) — секунди; "photo" = вставка-фото з кухні
EDL = [
    ("clips/A.mp4", 0.0, 4.0),     # пакують: банка в шкарпетці, коробка замала
    ("photo", 0.0, 2.0),            # фото батьків на гостинцях (нерухомий кадр, наближення)
    ("clips/A3.mp4", 0.0, 4.0),     # велетенська коробка, кіт пірнає всередину
    ("clips/B.mp4", 0.0, 4.0),      # котять посилку, шок молодої працівниці
    ("clips/B.mp4", 4.0, 5.0),      # посилка на вагах
    ("clips/B.mp4", 6.0, 8.0),      # розплачуються, посилка їде
    ("clips/V.mp4", 0.0, 10.0),     # донька відкриває, фото, сльози, кіт з вареником
    ("hold", 0.0, 0.8),             # заморозка фіналу на коті
]


def main():
    inputs, parts = [], []
    for k, (src, a, b) in enumerate(EDL):
        d = b - a
        if src == "photo":
            inputs += ["-loop", "1", "-t", str(d), "-i", str(OUT / "masters/A2_start_1.png")]
            parts.append(
                f"[{k}:v]scale={W*2}:{H*2},zoompan=z='1+0.10*on/{int(d*FPS)}':x='iw/2-iw/zoom/2':"
                f"y='ih/2-ih/zoom/2':d={int(d*FPS)}:s={W}x{H}:fps={FPS},trim=0:{d},setpts=PTS-STARTPTS,"
                f"setsar=1,format=yuv420p[v{k}]")
        elif src == "hold":
            inputs += ["-sseof", "-0.05", "-i", str(OUT / "clips/V.mp4")]
            parts.append(f"[{k}:v]scale={W}:{H},fps={FPS},tpad=stop_mode=clone:stop_duration={d},"
                         f"trim=0:{d},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{k}]")
        else:
            inputs += ["-i", str(OUT / src)]
            parts.append(f"[{k}:v]trim={a}:{b},setpts=PTS-STARTPTS,scale={W}:{H},fps={FPS},"
                         f"setsar=1,format=yuv420p[v{k}]")
    n = len(EDL)
    fc = ";".join(parts) + ";" + "".join(f"[v{k}]" for k in range(n)) + f"concat=n={n}:v=1:a=0[out]"
    dst = OUT / "posylka_final.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[out]",
                    "-c:v", "libx264", "-crf", "18", "-preset", "slow", "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart", str(dst)], check=True)
    print("✅", dst)


if __name__ == "__main__":
    main()
