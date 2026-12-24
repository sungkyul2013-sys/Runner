#!/bin/bash
# cl.sh case ... : the clash bench, cases at the same time
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd /home/user/Runner/orbit && npx esbuild test/clash.ts --bundle --platform=node --format=cjs --outfile=$S/clash.cjs --define:__WORKER__='""' --log-level=error --loader:.webp=empty || exit 1
cd $S; export DATA=$S/out2; printf '%s\n' ${@:-carcar side stack under leg jets wall wing mast water river room} | xargs -P 4 -I{} sh -c 'timeout 70 node -r ./rtpre.cjs clash.cjs {} 2>&1' | cut -c1-${CUT:-420}
