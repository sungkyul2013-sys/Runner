#!/bin/bash
# quick preview: tools/pv.sh scene times [w] [spp] [q] -> contact sheet
P=${PV_DIR:-$PWD/frames/prev}; mkdir -p $P; cd "$(dirname "$0")/.."
S=$1;T=$2;W=${3:-960};N=${4:-0.34};Q=${5:-1}; rm -f $P/${S}_*.png
timeout 115 node tools/render.mjs --only $S --t $T --w $W --spp $N --q $Q --out $P
F=(); for t in ${T//,/ }; do F+=(-i $P/${S}_$t.png); done; n=${#F[@]}; n=$((n/2)); c=2; [ $n -lt 2 ] && c=1; r=$(((n+c-1)/c))
if [ $n -gt 1 ]; then f=""; for ((i=0;i<n;i++)); do f+="[$i:v]"; done
ffmpeg -v error -y "${F[@]}" -filter_complex "${f}concat=n=$n:v=1:a=0,scale=960:-2,tile=${c}x${r}:padding=4" -frames:v 1 $P/sheet_$S.png; else cp $P/${S}_$T.png $P/sheet_$S.png; fi
