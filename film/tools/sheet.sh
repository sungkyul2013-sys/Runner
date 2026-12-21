#!/bin/bash
# contact sheet: tools/sheet.sh dir from to step cols width out
d=$1;L=();for((f=$2;f<=$3;f+=$4));do p=$(printf "%s/f%04d.png" $d $f);[ -f $p ]&&L+=(-i $p);done
n=$((${#L[@]}/2));[ $n -eq 0 ]&&{ echo none;exit 1;};c=$5;r=$(((n+c-1)/c));s="";for((i=0;i<n;i++));do s+="[$i:v]scale=$6:-2,setsar=1[v$i];";done
for((i=0;i<n;i++));do s+="[v$i]";done
ffmpeg -v error -y "${L[@]}" -filter_complex "${s}concat=n=$n:v=1,tile=${c}x${r}:padding=3" -frames:v 1 $7&&echo "$n frames -> $7"
