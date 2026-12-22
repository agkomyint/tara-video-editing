#!/bin/bash
# "Colour panel + action shot" thumbnail with pentool. Run in Git Bash on Windows.
# usage: bash thumbnail.sh recording.mp4 seconds [out.png]
set -e
out=${3:-thumbnail.png}
tmp=$(mktemp -d)
ffmpeg -v error -nostdin -y -ss "$2" -i "$1" -frames:v 1 -vf scale=1280:-2 -q:v 2 "$tmp/hero.jpg"
doc="$tmp/thumb.pen"
pentool new "$doc" --width 1280 --height 720 --background "#000000" >/dev/null
pentool migrate "$doc" --target 6 >/dev/null
pentool layer "$doc" add fg >/dev/null
pentool image add "$doc" hero --file "$tmp/hero.jpg" --layer fg --x 320 --y 0 --width 1280 --height 720 --fit cover --embed >/dev/null
pentool shape "$doc" rect panel --layer fg --x 0 --y 0 --width 600 --height 720 --fill "#ffe500" >/dev/null
text(){ pentool text "$doc" put "$1" --layer fg --content "$2" --x 300 --y "$3" --size "$4" --fill "$5" --align center --font Impact >/dev/null; }
text top "TOP 10" 230 190 "#111111"
text mid "ROBLOX" 390 150 "#e2231a"
text low "GAMES 2027" 490 92 "#111111"
pentool export "$doc" "$out" >/dev/null
rm -rf "$tmp"
echo "$out"
