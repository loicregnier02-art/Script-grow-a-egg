#!/usr/bin/env bash
# v6 (marche d'arrivée : pas + froissement du manteau, cercle à 1.35 s). Monte les PNG de cinematic.py : impact frames (marqueur Arise = frame 87), lignes de vitesse, carton-titre,
# bande son en couches calée sur le même tableau de temps que les anims.  usage: bash make_video.sh FRAMES OUT.mp4
set -euo pipefail
FR=${1:?frames}; OUT=${2:-eveil_v6.mp4}; H=$(cd "$(dirname "$0")" && pwd)/../v2; D=$H/sfx; STEP=$H/../sfx/grab_thud.ogg; T=10
FONT=/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf
A=86   # index 0-based de la frame d'impact

VF="[0:v]hue=s=0:enable='between(n,$A,$((A+1)))',negate=enable='eq(n,$A)',eq=contrast=8:enable='eq(n,$((A+1)))'[b];
[1:v]scale=1280:720,format=rgba,colorchannelmixer=aa=0.55,fade=t=out:st=0.25:d=0.35:alpha=1[sl];
[b][sl]overlay=enable='between(n,$((A+2)),$((A+16)))',
drawbox=y=0:w=iw:h=86:color=black@1:t=fill:enable='between(t,3.85,5.05)',
drawbox=y=ih-86:w=iw:h=86:color=black@1:t=fill:enable='between(t,3.85,5.05)',
drawtext=fontfile=$FONT:text='ÉVEIL':fontsize=128:fontcolor=0xe6d2ff:borderw=4:bordercolor=0x2a0a4a:x=(w-tw)/2:y=h*0.62:
alpha='if(lt(t,3.92),(t-3.85)/0.07,if(gt(t,4.8),(5.05-t)/0.25,1))':enable='between(t,3.85,5.05)',format=yuv420p[v]"

AF="[2:a][3:a]amix=inputs=2:normalize=0,afade=t=in:d=1,afade=t=out:st=8.8:d=1.2[amb];
[4:a]adelay=1300|1300,volume=.7[s1]; [5:a]adelay=1300|1300[s2]; [6:a]adelay=1900|1900,volume=.8[s3]; [7:a]adelay=2800|2800,volume=.8[s4];
[8:a]adelay=3350|3350[s5]; [9:a]adelay=2900|2900,volume=1.2[s6]; [10:a]adelay=3600|3600,volume=1.1[s7]; [11:a]adelay=3600|3600[s8];
[12:a]adelay=3620|3620[s9]; [13:a]adelay=3950|3950,volume=.8[s10]; [14:a]adelay=3900|3900,volume=1.2[s11]; [15:a]adelay=9000|9000[s12];
[16:a]adelay=5200|5200,volume=.8[s13]; [17:a]adelay=8600|8600,volume=.7[s14]; [18:a]adelay=7200|7200,volume=1.1[s15];
[19:a]lowpass=f=900,volume=.35,asplit=4[p1][p2][p3][p4]; [p1]adelay=60|60[f1]; [p2]adelay=330|330[f2]; [p3]adelay=600|600[f3]; [p4]adelay=1060|1060[f4];
[20:a]adelay=100|100,volume=.35[s16];
[amb][s1][s2][s3][s4][s5][s6][s7][s8][s9][s10][s11][s12][s13][s14][s15][f1][f2][f3][f4][s16]amix=inputs=21:normalize=0,alimiter=limit=.9,atrim=0:$T[a]"

ffmpeg -y -v error -framerate 24 -i "$FR/f_%04d.png" -loop 1 -framerate 24 -t $T -i "$H/vfx/speedlines.png" \
  -f lavfi -t $T -i "sine=f=46:r=44100,volume=.3" -f lavfi -t $T -i "anoisesrc=c=brown:r=44100:a=.2,lowpass=f=160" \
  -i "$D/portal.ogg" -i "$D/dark_riser.ogg" -i "$D/electric_crackle.ogg" -i "$D/electric_crackle.ogg" -i "$D/electric_crackle.ogg" \
  -i "$D/summon_boom.ogg" -i "$D/hit_heavy.ogg" -i "$D/wind_burst.ogg" -i "$D/rock_debris.ogg" -i "$D/rock_debris.ogg" \
  -i "$D/armor_clank.ogg" -i "$D/armor_clank.ogg" -i "$D/cape_flutter.ogg" -i "$D/cape_flutter.ogg" -i "$D/sparkle.ogg" -i "$STEP" -i "$D/cape_flutter.ogg" \
  -filter_complex "$VF;$AF" -map "[v]" -map "[a]" -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 192k -movflags +faststart "$OUT"
echo "ok -> $OUT"
