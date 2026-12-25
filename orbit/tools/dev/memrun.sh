#!/bin/bash
# memory of old upload (8125) and new build (8123) in the same situations
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S; export NODE_PATH=$(npm root -g)
for q in "tier=low&go=banpo,ghost" "tier=low&go=gimpo,f22"; do for u in 8125 8123; do echo "== $u $q"; URL_=http://127.0.0.1:$u/ TOPN=${TOPN:-0} CVS=1 STEP="void 0" WAIT=45000 timeout 170 node mem.cjs p 1 "$q" 2>&1 | grep -v "  cv 0" | cut -c1-260; done; done; echo DONE
