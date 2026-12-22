#!/bin/bash
# tools/encode.sh frames_dir score.wav|none out.mp4 [crf]
# The lens warp reads up to 15 px past the frame, so the picture is blown up 1.6 % and that margin is cropped away.
if [ "$2" = none ]; then A=(-an); I=(); else A=(${AF:+-af "$AF"} -c:a aac -b:a 320k -shortest); I=(-i "$2"); fi
ffmpeg -v error -stats -y -framerate 24 ${START:+-start_number $START} -i "$1/f%04d.png" "${I[@]}" \
 -vf "scale=1950:816:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv444p,crop=1920:804,pad=1920:1080:(ow-iw)/2:(oh-ih)/2:black,format=yuv420p" \
 -c:v libx264 -preset slower -crf ${4:-14} -profile:v high -pix_fmt yuv420p -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 "${A[@]}" -movflags +faststart "$3"
