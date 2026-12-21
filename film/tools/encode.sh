#!/bin/bash
# tools/encode.sh frames_dir score.wav out.mp4 [crf]
ffmpeg -v error -stats -y -framerate 24 -i "$1/f%04d.png" -i "$2" -vf "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,format=yuv420p" -c:v libx264 -preset slower -crf ${4:-14} -profile:v high -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 320k -shortest -movflags +faststart "$3"
