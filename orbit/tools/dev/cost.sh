#!/bin/bash
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S
W="js:(async()=>{for(let i=0;i<1200&&APP.state!=='play';i++)await new Promise(q=>setTimeout(q,250));return APP.state})()"
P=${1:-p}; T=${2:-low}
BUILD=$3 TL=1700 LINES_MAX=60 CUT=900 ./rp.sh "$P|open:tier=$T&fq=128&go=teheran,turbo;;file:$S/pv.js;;file:$S/sh.js;;file:$S/va.js;;file:$S/mvb.js;;file:$S/cost.js;;file:$S/perf.js;;$W;;js:CARAT('turbo',43523,13721,68,16.2);;js:RUSH(100,0,'chase');;shot:v1;;js:COST();;js:CARAT('turbo',43523,13721,68,20.6);;js:RUSH(100,0,'chase');;shot:v2;;js:COST();;js:CARAT('rover',-46736,13898,-87,9);;js:RUSH(80,0,'chase');;shot:v3;;js:COST()"
