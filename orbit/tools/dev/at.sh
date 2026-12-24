#!/bin/bash
# at.sh "activity car sec tune" ... : robot runs in parallel, four at a time
cd /home/user/Runner/orbit && npx tsc --noEmit -p . | head -20; S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; npx esbuild test/acts.ts --bundle --platform=node --format=cjs --outfile=$S/acts-test.cjs --define:__WORKER__='""' --log-level=error --loader:.webp=empty || exit 1
export DATA=$S/out2; cd $S; printf '%s\n' "$@" | xargs -P 4 -I{} bash -c "timeout 80 node -r ./islpre.cjs acts-test.cjs {} 2>&1 | cut -c1-${CUT:-900}"
