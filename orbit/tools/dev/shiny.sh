#!/bin/bash
# shiny.sh PAGE tier build? : the same cars at the same places, for looking at the paint
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S
P=${1:-d}; T=${2:-high}
BUILD=$3 TL=1700 LINES_MAX=60 CUT=700 ./rp.sh "$P|${OPEN-open:tier=$T&fq=128&go=teheran,turbo;;}file:$S/pv.js;;file:$S/sh.js;;js:(async()=>{for(let i=0;i<1200&&APP.state!=='play';i++)await new Promise(q=>setTimeout(q,250));return APP.state})();;js:BARE(1);;js:CARAT('turbo',43523,13721,68,16.2);;js:EYE(35,9,6.6);;shot:p1;;js:EYE(205,7,6.2);;shot:p2;;js:CARAT('ghost',43523,13721,68,16.2);;js:EYE(150,8,8);;shot:p3;;js:CARAT('gls',43523,13721,68,20.5);;js:EYE(35,9,7.6);;shot:p4;;js:EYE(200,8,7.4);;shot:p5"
