#!/usr/bin/env python3
"""Стан студії одним звітом (Markdown): скіли, відкриті проблеми проєктів, TODO в коді, ризики.
Запуск з кореня репозиторію: python3 .claude/skills/studio-retro/scripts/studio_status.py [--since 2026-11-01]
Лише читає файли й git — нічого не змінює і не звертається до платних сервісів."""
import glob, json, os, re, subprocess, sys

since = sys.argv[sys.argv.index("--since") + 1] if "--since" in sys.argv else None
git = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()

print("# Стан студії\n")
# 1. Скіли
check = subprocess.run(["bash", ".claude/skills/skill-writer/scripts/check-skills.sh"], capture_output=True, text=True).stdout
bad = {l[2:].strip() for l in check.splitlines() if l.startswith("❌")}
print("## Скіли\n\n| Скіл | Рядків | Скрипти | Остання зміна | Структура |\n|---|---|---|---|---|")
for f in sorted(glob.glob(".claude/skills/*/SKILL.md")):
    d = os.path.dirname(f); name = os.path.basename(d)
    scripts = len(glob.glob(f"{d}/scripts/*"))
    last = git("log", "-1", "--format=%ad", "--date=short", "--", d) or "не в git"
    print(f"| `{name}` | {sum(1 for _ in open(f))} | {scripts or '—'} | {last} | {'❌' if name in bad else '✅'} |")

# 2. Відкриті проблеми з QA-звітів (рядки таблиці «Що виправити»)
print("\n## Відкриті проблеми проєктів\n")
found = False
for rp in sorted(glob.glob("projects/**/qa/report.md", recursive=True)):
    txt = open(rp, encoding="utf-8").read()
    fix = txt.split("## Що виправити")[-1] if "## Що виправити" in txt else ""
    rows = [l for l in fix.splitlines() if re.match(r"\|\s*(🔴|🟡)", l)]
    if rows:
        found = True
        red = sum("🔴" in r for r in rows)
        print(f"**{rp}** — 🔴 {red} · 🟡 {len(rows) - red}")
        for r in rows: print("- " + " · ".join(c.strip() for c in r.strip("|").split("|")[:2]))
        print()
if not found: print("Немає звітів QA з розділом «Що виправити».\n")

# 3. TODO в проєктах (код і нотатки)
todos = [l for l in git("grep", "-n", "-I", "TODO", "--", "projects").splitlines() if "node_modules" not in l]
print(f"## TODO у проєктах ({len(todos)})\n")
for t in todos[:15]:
    path, line, text = t.split(":", 2); print(f"- `{path}:{line}` — {text.strip()[:110]}")

# 4. Ризики, які легко пропустити
print("\n## Ризики\n")
risks = []
for dm in glob.glob("projects/sites/*/DEPLOY.md"):
    if "лише з входом у Vercel" in open(dm, encoding="utf-8").read(): risks.append(f"`{dm}`: сайт бачить лише власниця (Vercel Authentication)")
for site in sorted({os.path.dirname(os.path.dirname(a)) for a in glob.glob("projects/sites/*/api/*.js")}):  # один ризик на сайт
    if any("ANTHROPIC_API_KEY" in open(a, encoding="utf-8").read() for a in glob.glob(f"{site}/api/*.js")):
        risks.append(f"`{site}`: AI-фіча чекає ключ `ANTHROPIC_API_KEY` у Vercel + ліміт витрат")
for sj in glob.glob("projects/**/shots.json", recursive=True) + glob.glob("projects/**/images.json", recursive=True):
    d = os.path.dirname(sj)
    if not glob.glob(f"{d}/clips.json") and not glob.glob(f"{d}/gen/log.json"): risks.append(f"`{sj}`: план AI-генерації є, генерацій ще не було")
tracked_big = [l.split("\t") for l in git("ls-files", "-s").splitlines()]
big = []
for _, f in [(x[0], x[1]) for x in tracked_big if len(x) > 1]:
    try:
        if os.path.getsize(f) > 2_000_000: big.append(f)
    except OSError: pass
if big: risks.append("великі файли в git (> 2 МБ): " + ", ".join(f"`{b}`" for b in big))
print("\n".join("- " + r for r in risks) or "Не знайдено.")

# 5. Що зроблено за період
if since:
    # «2026-11-30» без часу git трактує як «з поточної години того дня» — додаємо початок доби
    log = git("log", f"--since={since if ' ' in since else since + ' 00:00'}", "--format=- %ad %s", "--date=short")
    print(f"\n## Коміти з {since}\n\n{log}")
