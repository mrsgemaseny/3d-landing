#!/bin/bash
# Encodes the rendered frames into the clips used by the landing.
# "<room>_hall" is the same frame range played backwards, so every clip touching the hall shares its exact first/last frame.
set -e
ROOT="$HOME/mnt/Videos/hyde-park-apartment"
FR="$ROOT/frames_v3"; OUT="$ROOT/web_v3/v"; TMP="$HOME/enc_tmp"
mkdir -p "$OUT"
enc() { # name first last reverse
  local name=$1 a=$2 b=$3 rev=$4
  rm -rf "$TMP"; mkdir -p "$TMP"; local i=1
  if [ "$rev" = 1 ]; then seq_list=$(seq "$b" -1 "$a"); else seq_list=$(seq "$a" "$b"); fi
  for f in $seq_list; do ln -s "$FR/f_$(printf %04d "$f").jpg" "$TMP/$(printf %05d $i).jpg"; i=$((i+1)); done
  # rendered at 24 fps; motion-compensated interpolation to 60 fps removes the 3:2 judder on 60 Hz screens
  ffmpeg -loglevel error -y -framerate 24 -i "$TMP/%05d.jpg" \
    -vf "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1" \
    -c:v libx264 -preset medium -crf 21 -profile:v high -pix_fmt yuv420p -g 120 -movflags +faststart "$OUT/$name.mp4"
  echo "$name $(du -h "$OUT/$name.mp4" | cut -f1)"
}
which="${1:-all}"
if [ "$which" = intro ] || [ "$which" = all ]; then
  enc intro 1 678 0
  ffmpeg -loglevel error -y -i "$FR/f_0001.jpg" -q:v 3 "$OUT/start.jpg"
  ffmpeg -loglevel error -y -i "$FR/f_0678.jpg" -q:v 3 "$OUT/hall.jpg"
fi
if [ "$which" = rooms ] || [ "$which" = all ]; then
  enc hall_living 679 1013 0;   enc living_hall 679 1013 1
  enc hall_kitchen 1014 1269 0; enc kitchen_hall 1014 1269 1
  enc hall_bedroom 1270 1612 0; enc bedroom_hall 1270 1612 1
  enc hall_kids 1613 1920 0;    enc kids_hall 1613 1920 1
fi
rm -rf "$TMP"
