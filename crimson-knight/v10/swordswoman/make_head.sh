#!/usr/bin/env bash
# Head v3 for the swordswoman, with the skill's anime head generator (roblox-game-studio, anime-r6/tools,
# technique anime-head-generator.md). Run after build_swordswoman.py, from this folder.
# Reference read (references/character-photo-2.jpg): chin bob, long fringe swept from a parting on the screen right,
# pale golden blonde (mid-tone #eed79e), sharp violet eyes under thin brows, neutral closed mouth.
#   BLENDER: command that runs a Blender script, e.g. "blender -b --factory-startup --python"
#   PYTHON:  python with Pillow
set -euo pipefail
T="${R6_TOOLS:-$HOME/.claude/skills/roblox-game-studio/anime-r6/tools}"
BLENDER="${BLENDER:-blender -b --factory-startup --python}"; PYTHON="${PYTHON:-python3}"
$PYTHON -I "$T/anime_face.py" references/face.png --iris "#9468c8" --hair "#eed79e" --eyes sharp --lashes female \
        --lid .3 --brows stern --mouth line --skin "#fadac4"
$BLENDER "$T/anime_head.py" -- "$PWD/r6_swordswoman.blend" "$PWD/head.json"
$BLENDER "$T/head_check.py" -- "$PWD/r6_swordswoman.blend" "$PWD/headcheck"
$PYTHON -I "$T/join_sweep_sheet.py" "$PWD/headcheck"
$BLENDER "$T/head_check.py" -- "$PWD/r6_swordswoman.blend" "$PWD/headcheck_mag" --magenta
$PYTHON -I "$T/join_sweep_sheet.py" "$PWD/headcheck_mag"
