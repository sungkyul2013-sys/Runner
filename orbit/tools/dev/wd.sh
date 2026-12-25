#!/bin/bash
# wd.sh "drive seoul gls 3 40 40" ... : one process per argument, seeds 1..n, four at a time. SLOW NET TIER TL TOP
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd /home/user/Runner/orbit && npx esbuild test/world.ts --bundle --platform=node --format=cjs --outfile=$S/world.cjs --define:__WORKER__='""' --define:__DEV__=true --log-level=error --loader:.webp=empty --loader:.css=empty --loader:.svg=text || exit 1
cd $S; export DATA=$S/out2; i=0; for a in "$@"; do i=$((i+1)); echo "$((i+${SEED0:-0}))|$a"; done | xargs -P 4 -I{} bash -c 'x="{}"; SEED=${x%%|*} timeout ${TL:-100} node --max-old-space-size=3000 -r ./wpre.cjs world.cjs ${x#*|} 2>&1' | cut -c1-${CUT:-900}
