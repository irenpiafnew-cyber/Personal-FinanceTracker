#!/usr/bin/env bash
# Монтаж ролика «Дід і радіо» з 5 AI-кліпів (по 8 с, з кожного беремо 6 с) → 30 с, 1080×1920.
#   bash montage.sh                 — без музики (музику додаєш у TikTok/Shorts з їхньої бібліотеки)
#   bash montage.sh track.mp3       — з власною ліцензійною музикою (−14 LUFS, затухання в кінці)
# Кожен кліп ріжеться на 2 плани по 3 с: другий — «наїзд» 112%. Так ритм «новий план кожні 3 с» без нових генерацій.
# Результат: out/clean.mp4 (без тексту) і out/final.mp4 (з текстом у безпечній зоні).
set -euo pipefail
cd "$(dirname "$0")"
FONT="../../../brand/fonts/Manrope_800ExtraBold.ttf"
SHOTS=(s1-radio s2-rollingpin s3-twist s4-dip s5-cat)
# з якої секунди брати 6 с з кожного 8-секундного кліпу (підбирається після перегляду)
START=(${START:-1 1 1 1 1})
MUSIC="${1:-}"
mkdir -p out
inputs=(); fc=""; n=0; i=0
for s in "${SHOTS[@]}"; do
  [ -f "$s.mp4" ] || { echo "❌ немає $s.mp4 — спершу згенеруй кліпи (shots.json)"; exit 1; }
  inputs+=(-i "$s.mp4")
  base="fps=30,scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
  a0=${START[$i]}; a1=$(echo "$a0+3"|bc); a2=$(echo "$a0+6"|bc)
  fc+="[$i:v]trim=$a0:$a1,setpts=PTS-STARTPTS,$base[v$n];"; n=$((n+1))
  # наїзд: збільшуємо на 12% і ріжемо трохи вище центру (обличчя зазвичай у верхній половині)
  fc+="[$i:v]trim=$a1:$a2,setpts=PTS-STARTPTS,$base,scale=1210:2150,crop=1080:1920:65:90,setsar=1[v$n];"; n=$((n+1))
  i=$((i+1))
done
for k in $(seq 0 $((n-1))); do fc+="[v$k]"; done
fc+="concat=n=$n:v=1:a=0[cat]"
ffmpeg -v error -y "${inputs[@]}" -filter_complex "$fc" -map "[cat]" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p out/video.mp4

# текст: верх кадру (y≈13%), поза нижніми 20% і правими 15% — там інтерфейс платформи
dt=""; t=0
while IFS='|' read -r a b txt; do
  [[ -z "$a" || "$a" == \#* ]] && continue
  IFS='/' read -ra lines <<< "$txt"; li=0
  for line in "${lines[@]}"; do
    line="${line#"${line%%[![:space:]]*}"}"; line="${line%"${line##*[![:space:]]}"}"
    printf '%s' "$line" > "out/t$t-$li.txt"
    dt+="${dt:+,}drawtext=fontfile=$FONT:textfile=out/t$t-$li.txt:fontsize=66:fontcolor=white:borderw=5:bordercolor=0x1A1528:shadowx=0:shadowy=6:shadowcolor=black@0.45:x=(w*0.85-text_w)/2+w*0.02:y=h*0.12+$li*86:enable='between(t,$a,$b)'"
    li=$((li+1))
  done
  t=$((t+1))
done < titles.txt

if [ -n "$MUSIC" ]; then
  AIN=(-i "$MUSIC"); AOPT=(-filter:a "atrim=0:30,afade=t=out:st=28.5:d=1.5,loudnorm=I=-14:TP=-1.5:LRA=11" -c:a aac -b:a 192k)
else
  AIN=(-f lavfi -i anullsrc=r=48000:cl=stereo); AOPT=(-c:a aac)
fi
ffmpeg -v error -y -i out/video.mp4 "${AIN[@]}" -map 0:v -map 1:a -c:v copy "${AOPT[@]}" -shortest out/clean.mp4
ffmpeg -v error -y -i out/clean.mp4 -vf "$dt" -c:v libx264 -crf 18 -preset medium -pix_fmt yuv420p -c:a copy out/final.mp4
rm -f out/video.mp4 out/t*.txt
echo "✅ out/clean.mp4 і out/final.mp4 ($(ffprobe -v error -show_entries format=duration -of csv=p=0 out/final.mp4) с)"
