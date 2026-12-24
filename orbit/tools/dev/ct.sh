#!/bin/bash
cd /home/user/Runner/orbit && npx tsc --noEmit -p . | head -20; S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; T=${TEST:-car}; npx esbuild test/$T.ts --bundle --platform=node --format=cjs --outfile=$S/$T-test.cjs --log-level=error; DATA=$S/out2 timeout 100 node $S/$T-test.cjs "$@"
