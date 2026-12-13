#!/usr/bin/env bash
# ARISE v10 : post-traitement des images de arise.py, bande son du skill (sfx_synth.py --scene), titre ARISE
# (bandes noires, zone sûre, lisible 1.1 s) au marqueur Arise, puis contrôle du son de la vidéo finale (--check).
#   usage: bash make_video.sh FRAMES_RENDUS OUT.mp4
set -euo pipefail
FR=${1:?frames}; OUT=${2:-arise_v10.mp4}; H=$(cd "$(dirname "$0")" && pwd)
PY=${PYTHON:-python3}
T=~/.claude/skills/roblox-game-studio/scripts/tools
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf
$PY -I "$H/post.py" "$FR" "$FR/post"
$PY -I $T/sfx_synth.py --scene "$H/sfx/arise_sfx.json" "$H/sfx/arise.wav" >/dev/null
T0=4.30; T1=5.40
VF="drawbox=y=0:w=iw:h=ih*0.11:color=black@1:t=fill:enable='between(t,$T0,$T1)',
drawbox=y=ih*0.89:w=iw:h=ih*0.11:color=black@1:t=fill:enable='between(t,$T0,$T1)',
drawtext=fontfile=$FONT:text='ARISE':fontsize=h*0.15:fontcolor=0xeae4ff:borderw=5:bordercolor=0x0a0614:x=(w-tw)/2:y=h*0.66:
alpha='if(lt(t,$T0+0.08),(t-$T0)/0.08,if(gt(t,$T1-0.3),($T1-t)/0.3,1))':enable='between(t,$T0,$T1)',format=yuv420p"
ffmpeg -y -v error -framerate 24 -i "$FR/post/f_%04d.png" -i "$H/sfx/arise.wav" -vf "$VF" -map 0:v -map 1:a \
  -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 192k -shortest -movflags +faststart "$OUT"
$PY -I $T/sfx_synth.py --check "$OUT"
echo "ok -> $OUT"
