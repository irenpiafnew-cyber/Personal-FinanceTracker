#!/usr/bin/env bash
# Аніматик ролика #1: сцени (scenes.html) + справжній скрол портфоліо + субтитри бренду. Без голосу.
# Запуск з кореня репозиторію: bash projects/videos/animatic/2026-11-28-znayomtes-ai-dvijnyk/build.sh
set -euo pipefail
D=projects/videos/animatic/2026-11-28-znayomtes-ai-dvijnyk; W=$D/work; mkdir -p $W
SUBS=projects/videos/subs/2026-11-28-znayomtes-ai-dvijnyk/2026-11-28-znayomtes-ai-dvijnyk.ass
node - <<'JS'
const { chromium } = require('playwright'); const path = require('path');
const D = 'projects/videos/animatic/2026-11-28-znayomtes-ai-dvijnyk';
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
  for (let n = 1; n <= 7; n++) {
    await p.goto('file://' + path.resolve(D, 'scenes.html') + '?scene=' + n);
    await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
    await p.screenshot({ path: `${D}/work/scene-${n}.png`, omitBackground: n === 6 });
  }
  // Справжній скрол портфоліо, одразу в ширині 1080 (чітко, без розтягування)
  const s = await b.newPage({ viewport: { width: 390, height: 693 }, deviceScaleFactor: 1080 / 390, reducedMotion: 'reduce', colorScheme: 'dark' }); // темна тема — білий текст читається
  await s.goto('file://' + path.resolve('projects/sites/iryna-portfolio/index.html'), { waitUntil: 'networkidle' });
  await s.waitForTimeout(500);
  await s.screenshot({ path: `${D}/work/site-full.png`, fullPage: true });
  await b.close();
})();
JS
FPS=30
# Нерухомі сцени → кліпи з легким наїздом камери (Ken Burns)
clip(){ n=$1; dur=$2; frames=$((dur*FPS))
  ffmpeg -y -loglevel error -loop 1 -framerate $FPS -i $W/scene-$n.png -t $dur \
    -vf "scale=1188:2112,zoompan=z='min(1+on/$frames*0.06,1.06)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=$FPS,format=yuv420p" \
    -c:v libx264 -preset veryfast -crf 18 $W/c$n.mp4; }
clip 1 2; clip 2 3; clip 3 4; clip 4 5; clip 5 5; clip 7 5
# Сцена 6: скрол сайту (6 с) + оверлей з текстом і кружечком аватара
H=$(ffprobe -v error -show_entries stream=height -of csv=p=0 $W/site-full.png)
MAXY=$(( H > 9000 ? 7000 : H - 1920 ))
ffmpeg -y -loglevel error -loop 1 -framerate $FPS -i $W/site-full.png -loop 1 -framerate $FPS -i $W/scene-6.png -t 6 \
  -filter_complex "[0:v]crop=1080:1920:0:'min($MAXY\,t/6*$MAXY)'[bg];[bg][1:v]overlay=0:0,format=yuv420p" \
  -c:v libx264 -preset veryfast -crf 18 $W/c6.mp4
printf "file 'c%s.mp4'\n" 1 2 3 4 5 6 7 > $W/list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i $W/list.txt -c copy $W/joined.mp4
# Глітч на старті (0.3 с), субтитри бренду, тиха доріжка (платформи не люблять відео без аудіо)
ffmpeg -y -loglevel error -i $W/joined.mp4 -f lavfi -i anullsrc=r=44100:cl=stereo \
  -vf "rgbashift=rh=-14:bh=14:enable='lt(t,0.3)',noise=alls=40:allf=t:enable='lt(t,0.3)',ass=$SUBS:fontsdir=projects/brand/fonts" \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -c:a aac -shortest -movflags +faststart -t 30 $D/animatic.mp4
ffprobe -v error -show_entries format=duration:stream=width,height -of csv=p=0 $D/animatic.mp4
echo "✅ $D/animatic.mp4"
