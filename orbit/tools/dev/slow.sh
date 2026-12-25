#!/bin/bash
# slow.sh TAG car... : low-speed bench, four at a time, into slow_TAG_car.txt
cd /home/user/Runner/orbit; S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; T=$1; shift; npx esbuild test/slow.ts --bundle --platform=node --format=cjs --outfile=$S/slow_$T.cjs --log-level=error || exit 1; cd $S; printf '%s\n' "$@" | DATA=$S/out2 xargs -P 4 -I{} sh -c "timeout 100 node slow_$T.cjs {} > slow_${T}_{}.txt 2>&1"
