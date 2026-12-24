#!/bin/bash
# hot.sh PAGE "step;;step" : swaps the cockpit code in the running page, then runs the steps
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; (cd /home/user/Runner/orbit && npx tsc --noEmit -p tsconfig.json | head -8; node tools/hot.mjs $S/hot.js); cd $S; TL=${TL:-112} CUT=${CUT:-900} ./rp.sh "$1|file:$S/hot.js;;file:$S/pv.js;;js:JSON.stringify([__pit&&__pit.ms,__pit&&__pit.tris]);;$2"
