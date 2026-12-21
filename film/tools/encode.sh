#!/bin/bash
# tools/encode.sh frames_dir score.wav|none out.mp4 [crf]
if [ "$2" = none ]; then A=(-an); I=(); else A=(-c:a aac -b:a 320k -shortest); I=(-i "$2"); fi
ffmpeg -v error -stats -y -framerate 24 -i "$1/f%04d.png" "${I[@]}" -vf "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,format=yuv420p" -c:v libx264 -preset slower -crf ${4:-14} -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 "${A[@]}" -movflags +faststart "$3"
