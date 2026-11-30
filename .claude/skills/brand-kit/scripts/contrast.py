#!/usr/bin/env python3
"""Перевіряє контраст пар кольорів бренду (WCAG 2.x) у світлій і темній темі.

Запуск: python3 .claude/skills/brand-kit/scripts/contrast.py projects/brand/tokens.css
Читає змінні --x: #hex з блоку :root (світла тема) і з блоку
@media (prefers-color-scheme: dark) (темна тема; чого там нема — береться зі світлої).
"""
import re
import sys

# (текст, фон, мінімум, що це)
PAIRS = [
    ("fg", "bg", 4.5, "основний текст"),
    ("muted", "bg", 4.5, "другорядний текст"),
    ("accent", "bg", 3.0, "акцент: великі заголовки, іконки, рамки"),
    ("accent-strong", "bg", 4.5, "посилання й дрібний акцентний текст"),
    ("on-accent", "accent-strong", 4.5, "текст на кнопці"),
    ("accent-2", "bg", 3.0, "другий акцент: декор і великі елементи"),
]


def lum(hex_):
    h = hex_.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = out
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def vars_in(block):
    return dict(re.findall(r"--([a-z0-9-]+)\s*:\s*(#[0-9a-fA-F]{3,6})\b", block))


def main(path):
    css = open(path, encoding="utf-8").read()
    light_part, _, dark_part = css.partition("prefers-color-scheme: dark")
    light = vars_in(light_part)
    dark = {**light, **vars_in(dark_part)}
    ok = True
    for theme, v in (("Світла", light), ("Темна", dark)):
        print(f"\n{theme} тема")
        for fg, bg, need, what in PAIRS:
            if fg not in v or bg not in v:
                continue
            r = ratio(v[fg], v[bg])
            mark = "✅" if r >= need else "❌"
            ok &= r >= need
            print(f"  {mark} {r:5.2f}:1 (треба ≥ {need}) --{fg} на --{bg} — {what}")
    print("\nУсе проходить." if ok else "\nЄ провали — підбери відтінок і запусти знову.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "projects/brand/tokens.css"))
