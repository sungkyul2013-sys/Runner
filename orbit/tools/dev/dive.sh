#!/bin/bash
# dive.sh car sec "x,z x,z" ...
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd /home/user/Runner/orbit && npx esbuild test/dive.ts --bundle --platform=node --format=cjs --outfile=$S/dive.cjs --define:__WORKER__='""' --define:__DEV__=true --log-level=error --loader:.webp=empty --loader:.css=empty --loader:.svg=text || exit 1
cd $S; export DATA=$S/out2; C=$1; T=$2; shift 2; printf '%s\n' "$@" | xargs -P 4 -I{} bash -c "timeout 100 node --max-old-space-size=3000 -r ./wpre.cjs dive.cjs $C $T {} 2>&1"
