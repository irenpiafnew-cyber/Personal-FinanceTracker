#!/usr/bin/env bash
# Перевіряє структуру всіх скілів студії.
# Запуск з кореня репозиторію: bash .claude/skills/skill-writer/scripts/check-skills.sh
set -u
fail=0
for f in .claude/skills/*/SKILL.md; do
  dir=$(basename "$(dirname "$f")")
  errs=()
  [ "$(head -1 "$f")" = "---" ] || errs+=("немає frontmatter (перший рядок має бути ---)")
  name=$(sed -n 's/^name: *//p' "$f" | head -1)
  [ "$name" = "$dir" ] || errs+=("name «$name» не збігається з папкою «$dir»")
  desc=$(sed -n 's/^description: *//p' "$f" | head -1)
  [ -n "$desc" ] || errs+=("немає description")
  echo "$desc" | grep -q "Використовуй, коли" || errs+=("description без «Використовуй, коли …»")
  grep -qE "^## ([0-9]+\. )?Чекліст" "$f" || errs+=("немає розділу «## Чекліст …»")
  grep -qE "^## ([0-9]+\. )?Зв'язки" "$f" || errs+=("немає розділу «## Зв'язки»")
  lines=$(wc -l < "$f")
  [ "$lines" -le 150 ] || errs+=("$lines рядків — винеси частину в references/ чи templates/")
  # Посилання на файли всередині скіла мають існувати
  # Посилання «інший-скіл/scripts/…» перевіряємо в папці того скіла
  for ref in $(grep -oE '([a-z0-9-]+/)?(templates|references|scripts|examples)/[A-Za-z0-9._/-]+' "$f" | sort -u); do
    owner="${ref%%/*}"
    if [ -d ".claude/skills/$owner" ]; then base=".claude/skills"; else base="$(dirname "$f")"; ref="${ref#*/}"; [[ "$owner" =~ ^(templates|references|scripts|examples)$ ]] && ref="$owner/$ref"; fi
    [ -e "$base/$ref" ] || errs+=("посилання на відсутній файл $ref")
  done
  if [ ${#errs[@]} -eq 0 ]; then
    echo "✅ $dir"
  else
    fail=1
    echo "❌ $dir"
    for e in "${errs[@]}"; do echo "   - $e"; done
  fi
done
exit $fail
