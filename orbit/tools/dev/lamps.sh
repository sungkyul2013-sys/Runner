#!/bin/bash
# lamps.sh PAGE "cars" hour : three pictures per car (rear with tail+reverse, rear with brake+left indicator, front with low beam+right indicator)
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; T="$1|open:tier=mid&fq=128&go=banpo,ghost;;file:$S/w.js;;file:$S/sh.js;;file:$S/lmp.js;;js:UP();;js:HUDOFF()"
for c in $2; do T="$T;;js:LMP('$c',${3:-18.15});;js:LS({2:1,6:2,10:1});;js:EYE(12,7,6.2,33,-.2);;shot:a_$c;;js:LS({2:1,3:3,4:3});;js:EYE(12,7,6.2,33,-.2,2);;shot:b_$c;;js:LS({1:1,10:1,5:3});;js:EYE(192,7,6.2,33,-.2);;shot:c_$c"; done; echo "$T"
