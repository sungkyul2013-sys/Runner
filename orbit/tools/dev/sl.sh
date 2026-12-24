#!/bin/bash
# sl.sh "DT list" cars... : slide hold test for several lead times, in parallel
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd /home/user/Runner/orbit; npx tsc --noEmit -p . | head; npx esbuild test/slide.ts --bundle --platform=node --format=cjs --outfile=$S/slide-test.cjs --log-level=error; L=$1; shift; cd $S; for d in $L; do echo "globalThis.DT_=$d" > dt_$d.js; done
export DATA=$S/out2 LAUNCH=1; for d in $L; do (echo "### DT $d"; timeout 90 node -r ./dt_$d.js slide-test.cjs "$@") > dt_$d.txt & done; wait; for d in $L; do cat dt_$d.txt; rm dt_$d.*; done
