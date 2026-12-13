#!/usr/bin/env bash
# Head v3 for the shadow mage, with the skill's anime head generator (roblox-game-studio, anime-r6/tools,
# technique anime-head-generator.md, default RELL Seas style). Run after build_mage.py, from this folder.
# Reference read (references/character-photo-2.jpg): short messy black hair with a blue-grey sheen (mid-tone #272b3b),
# volume on top, fringe falling across the forehead from a parting on the screen right, short sides; narrow sharp
# blue-grey eyes, lid half down (calm), straight brows, neutral closed mouth.
#   BLENDER: command that runs a Blender script, e.g. "blender -b --factory-startup --python"
#   PYTHON:  python with Pillow
set -euo pipefail
T="${R6_TOOLS:-$HOME/.claude/skills/roblox-game-studio/anime-r6/tools}"
BLENDER="${BLENDER:-blender -b --factory-startup --python}"; PYTHON="${PYTHON:-python3}"
$PYTHON -I "$T/anime_face.py" references/face.png --iris "#4a5f8e" --hair "#272b3b" --eyes sharp --lashes male \
        --lid .38 --brows stern --mouth line --skin "#fad6be"
$BLENDER "$T/anime_head.py" -- "$PWD/r6_mage.blend" "$PWD/head.json"
if [ "${SKIP_CHECK:-0}" != 1 ]; then
  $BLENDER "$T/head_check.py" -- "$PWD/r6_mage.blend" "$PWD/headcheck"
  $PYTHON -I "$T/join_sweep_sheet.py" "$PWD/headcheck"
  $BLENDER "$T/head_check.py" -- "$PWD/r6_mage.blend" "$PWD/headcheck_mag" --magenta
  $PYTHON -I "$T/join_sweep_sheet.py" "$PWD/headcheck_mag"
fi
