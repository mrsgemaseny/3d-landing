#!/bin/bash
# 24 fps intermediates -> 60 fps motion-interpolated clips; "<room>_hall" = reversed frames, interpolated after reversing
set -e
SRC=/mnt/user-data/uploads/Videos/hyde-park-apartment/web_v3/src; OUT=/home/claude/apt/web3/v
MI="minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
ENC="-c:v libx264 -preset medium -crf 21 -profile:v high -pix_fmt yuv420p -g 120 -movflags +faststart"
for r in "$@"; do
  ffmpeg -loglevel error -y -i $SRC/hall_${r}_24.mp4 -vf "$MI" $ENC $OUT/hall_${r}.mp4
  ffmpeg -loglevel error -y -i $SRC/hall_${r}_24.mp4 -vf "reverse,$MI" $ENC $OUT/${r}_hall.mp4
  echo "done $r $(date +%T)"
done
