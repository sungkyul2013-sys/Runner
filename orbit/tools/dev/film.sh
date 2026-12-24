#!/bin/bash
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S
P=${1:-d}; T=${2:-high}
BUILD=$3 TL=1700 LINES_MAX=60 CUT=700 ./rp.sh "$P|open:tier=$T&fq=128&go=teheran,turbo;;file:$S/pv.js;;file:$S/sh.js;;file:$S/va.js;;file:$S/mvb.js;;js:(async()=>{for(let i=0;i<1200&&APP.state!=='play';i++)await new Promise(q=>setTimeout(q,250));return APP.state})();;js:BARE(1);;js:CARAT('turbo',43523,13721,68,16.2);;js:RUSH(100,0,'chase');;shot:v1;;js:EYE(68,5,5.4,40,.5,1);;js:RUSH(100,0,'hood');;shot:v2;;js:CARAT('ghost',43523,13721,68,20.6);;js:EYE(35,8,7.6);;shot:v3;;js:EYE(205,6,7);;shot:v4;;js:RUSH(80,0,'chase');;shot:v5"
