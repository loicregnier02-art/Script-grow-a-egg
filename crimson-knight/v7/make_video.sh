#!/usr/bin/env bash
# v7 : monte les PNG de cinematic.py + la bande son du skill (sfx_synth.py --scene sfx/eveil_sfx.json), titre ÉVEIL
# (bandes noires, zone sûre, 1.2 s lisible) puis contrôle qualité du son de la vidéo finale (--check, aucun drapeau).
# L'impact frame et le flash SOMBRE sont faits dans le compositeur Blender (cinematic.py), pas ici.
#   usage: bash make_video.sh FRAMES OUT.mp4
set -euo pipefail
FR=${1:?frames}; OUT=${2:-eveil_v7.mp4}; H=$(cd "$(dirname "$0")" && pwd)
T=~/.claude/skills/roblox-game-studio/scripts/tools
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf
python3 -I $T/sfx_synth.py --scene "$H/sfx/eveil_sfx.json" "$H/sfx/eveil.wav" >/dev/null
T0=4.45; T1=5.65
VF="drawbox=y=0:w=iw:h=ih*0.11:color=black@1:t=fill:enable='between(t,$T0,$T1)',
drawbox=y=ih*0.89:w=iw:h=ih*0.11:color=black@1:t=fill:enable='between(t,$T0,$T1)',
drawtext=fontfile=$FONT:text='ÉVEIL':fontsize=h*0.15:fontcolor=0xeae4ff:borderw=5:bordercolor=0x0a0614:x=(w-tw)/2:y=h*0.66:
alpha='if(lt(t,$T0+0.08),(t-$T0)/0.08,if(gt(t,$T1-0.3),($T1-t)/0.3,1))':enable='between(t,$T0,$T1)',format=yuv420p"
ffmpeg -y -v error -framerate 24 -i "$FR/f_%04d.png" -i "$H/sfx/eveil.wav" -vf "$VF" -map 0:v -map 1:a \
  -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
python3 -I $T/sfx_synth.py --check "$OUT"
echo "ok -> $OUT"
