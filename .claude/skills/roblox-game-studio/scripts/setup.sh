#!/usr/bin/env bash
# One-time toolchain setup (Linux container or Debian/Ubuntu). Idempotent: re-run safely.
# Installs: Blender (+EGL, numpy for its FBX exporter), ffmpeg, Pillow/numpy,
#           Rokit -> Rojo (file sync to Studio), Selene (lint), StyLua (format), Luau (analyze/run).
# On Windows/macOS: install Blender + Roblox Studio + Rokit manually, then `rokit install` in the project.
set -u
say() { printf '\033[1;36m[setup]\033[0m %s\n' "$*"; }
SUDO=""; [ "$(id -u)" -ne 0 ] && command -v sudo >/dev/null && SUDO="sudo"

if command -v apt-get >/dev/null; then
  need=()
  command -v blender >/dev/null || need+=(blender)
  command -v ffmpeg  >/dev/null || need+=(ffmpeg)
  dpkg -s libegl1 >/dev/null 2>&1 || need+=(libegl1 libgl1)
  dpkg -s python3-numpy >/dev/null 2>&1 || need+=(python3-numpy)   # Blender's FBX exporter needs it
  if [ ${#need[@]} -gt 0 ]; then
    say "apt install ${need[*]}"
    $SUDO apt-get install -y "${need[@]}" >/dev/null 2>&1 || { $SUDO apt-get update >/dev/null 2>&1; $SUDO apt-get install -y "${need[@]}" >/dev/null 2>&1; }
  fi
fi
python3 -c "import PIL, numpy, scipy" 2>/dev/null || { say "pip install pillow numpy scipy"; python3 -m pip install -q pillow numpy scipy; }   # scipy: anime-r6/tools/pad_sheet.py

export PATH="$HOME/.rokit/bin:$PATH"
if ! command -v rokit >/dev/null; then
  say "installing rokit"
  curl -sSfL https://raw.githubusercontent.com/rojo-rbx/rokit/main/scripts/install.sh | bash >/dev/null 2>&1 || say "rokit install failed (network?)"
fi
if command -v rokit >/dev/null; then
  for t in rojo-rbx/rojo JohnnyMorganz/StyLua Kampfkarren/selene luau-lang/luau; do
    rokit add --global --force "$t" >/dev/null 2>&1 || say "could not add $t"
  done
fi

say "versions:"
for c in blender ffmpeg rojo selene stylua luau-analyze; do
  if command -v "$c" >/dev/null; then printf '  %-13s %s\n' "$c" "$("$c" --version 2>/dev/null | head -1)"; else printf '  %-13s MISSING\n' "$c"; fi
done
say "add to PATH in new shells: export PATH=\"\$HOME/.rokit/bin:\$PATH\""
