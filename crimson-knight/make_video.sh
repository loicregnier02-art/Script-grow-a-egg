#!/usr/bin/env bash
# Assemble les PNG de summon_scene.py en MP4 : impact frames (négatif N&B) + bande son synthétique.
# usage: bash make_video.sh FRAMES_DIR OUT.mp4
set -euo pipefail
FR=${1:?frames dir}; OUT=${2:-eveil_de_l_ombre.mp4}; D=$(cd "$(dirname "$0")" && pwd)/sfx
T=11   # 264 frames @ 24 fps

# n = index 0-based : frames 157-158 négatif désaturé, 159 noir et blanc dur (impact frame anime)
VF="hue=s=0:enable='between(n,156,158)',negate=enable='between(n,156,157)',eq=contrast=6:enable='eq(n,158)',format=yuv420p"

# sfx à (secondes) ; drone grave synthétisé pour l'ambiance
ffmpeg -y -v error -framerate 24 -i "$FR/f_%04d.png" \
  -f lavfi -t $T -i "sine=f=48:r=44100,volume=0.35" \
  -f lavfi -t $T -i "anoisesrc=c=brown:r=44100:a=0.25,lowpass=f=180" \
  -i "$D/portal.ogg" -i "$D/whoosh.ogg" -i "$D/whoosh.ogg" -i "$D/grab_thud.ogg" -i "$D/beam_charge.ogg" -i "$D/beam_charge.ogg" \
  -i "$D/slash.ogg" -i "$D/slash.ogg" -i "$D/explosion.ogg" -i "$D/heavy_impact.ogg" -i "$D/ground_slam.ogg" \
  -i "$D/sparkle.ogg" -i "$D/whoosh.ogg" -i "$D/grab_thud.ogg" \
  -filter_complex "
    [0:v]$VF[v];
    [1:a][2:a]amix=inputs=2:normalize=0,afade=t=in:d=1.5,afade=t=out:st=9.5:d=1.5[amb];
    [3:a]adelay=700|700,volume=0.9[a1];
    [4:a]adelay=2100|2100[a2]; [5:a]adelay=3600|3600[a3]; [6:a]adelay=3950|3950,volume=1.2[a4];
    [7:a]adelay=4300|4300,volume=0.8[a5]; [8:a]adelay=5500|5500,volume=0.9[a6];
    [9:a]adelay=4700|4700,volume=0.5[a7]; [10:a]adelay=5900|5900,volume=0.5[a8];
    [11:a]adelay=6520|6520,volume=1.1[a9]; [12:a]adelay=6520|6520[a10]; [13:a]adelay=6600|6600[a11];
    [14:a]adelay=7550|7550,volume=1.2[a12]; [15:a]adelay=8700|8700,volume=0.7[a13]; [16:a]adelay=9250|9250,volume=1.3[a14];
    [amb][a1][a2][a3][a4][a5][a6][a7][a8][a9][a10][a11][a12][a13][a14]amix=inputs=15:normalize=0,alimiter=limit=0.9,atrim=0:$T[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -crf 18 -preset slow -pix_fmt yuv420p -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "ok -> $OUT"
