#!/usr/bin/env bash
# Head for the suited agent, with the skill's anime head generator (roblox-game-studio anime-r6/tools,
# anime-head-generator.md, default RELL Seas style). Run after build_suit.py, from this folder.
# Reference read (references/character-photo.jpg): short spiky red-orange hair swept up and back, a few short spikes
# over the forehead, sideburns; narrow brown eyes, heavy stern brows, flat closed mouth, tanned skin.
#   BLENDER: command that runs a Blender script, e.g. "blender -b --factory-startup --python"
#   PYTHON:  python with Pillow
set -euo pipefail
T="${R6_TOOLS:-$HOME/.claude/skills/roblox-game-studio/anime-r6/tools}"
BLENDER="${BLENDER:-blender -b --factory-startup --python}"; PYTHON="${PYTHON:-python3}"
$PYTHON -I "$T/anime_face.py" references/face.png --iris "#5a3a22" --hair "#c4602f" --eyes narrow --lashes male \
        --lid .42 --brows stern --mouth line --skin "#dab694"
$BLENDER "$T/anime_head.py" -- "$PWD/r6_suit.blend" "$PWD/head.json"
if [ "${SKIP_CHECK:-0}" != 1 ]; then
  $BLENDER "$T/head_check.py" -- "$PWD/r6_suit.blend" "$PWD/headcheck"
  $PYTHON -I "$T/join_sweep_sheet.py" "$PWD/headcheck"
fi
