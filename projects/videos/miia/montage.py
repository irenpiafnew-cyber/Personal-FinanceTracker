"""Мія, пілот: монтаж без звуку й підписів. Вирізано D1 9.7–11.85 с (модель зробила з Мії робота)."""
import subprocess, pathlib
OUT = pathlib.Path(__file__).parent / "output"
EDL = [("D1", 0.0, 9.65), ("D1", 11.9, 15.0), ("D2", 0.0, 15.0)]
inp, parts = [], []
for k, (c, a, b) in enumerate(EDL):
    inp += ["-i", str(OUT / "clips" / f"{c}.mp4")]
    parts.append(f"[{k}:v]trim={a}:{b},setpts=PTS-STARTPTS,scale=1080:1920,fps=24,setsar=1,format=yuv420p[v{k}]")
fc = ";".join(parts) + ";" + "".join(f"[v{k}]" for k in range(len(EDL))) + f"concat=n={len(EDL)}:v=1:a=0[out]"
subprocess.run(["ffmpeg", "-v", "error", "-y", *inp, "-filter_complex", fc, "-map", "[out]", "-c:v", "libx264", "-crf", "22",
                "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(OUT / "Miia.mp4")], check=True)
print("✅", OUT / "Miia.mp4")
