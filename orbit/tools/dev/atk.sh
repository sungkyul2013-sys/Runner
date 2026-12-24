#!/bin/bash
# atk.sh "K activity car sec tune" ... : like at.sh but with a grip number per line; no rebuild
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; export DATA=$S/out2; cd $S
printf '%s\n' "$@" | xargs -P 4 -I{} bash -c 'set -- {}; K=$1; shift; export K; [ "$K" = 0 ] && unset K; echo "K=$K $(timeout 80 node -r ./islpre.cjs acts-test.cjs "$@" 2>&1 | cut -c1-${CUT:-420})"'
