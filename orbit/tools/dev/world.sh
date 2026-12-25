#!/bin/bash
# the whole road and building chain; progress in $S/wall.log
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; O=/home/user/Runner/orbit; cd $S; rm -f wall.log
[ "$1" = net ] && { python3 $O/tools/roads_build.py $S/out2 > rb.log 2>&1 || { echo FAIL build >> wall.log; exit 1; }; echo built >> wall.log; python3 $O/tools/roads_mouths.py $S/src > rm.log 2>&1 || { echo FAIL mouths >> wall.log; exit 1; }; }
python3 $O/tools/roads_pack.py $S/out2 > rpk.log 2>&1 || { echo FAIL pack >> wall.log; exit 1; }; echo packed >> wall.log
cd $O && npx esbuild tools/lines.ts --bundle --platform=node --format=cjs --outfile=$S/lines.cjs --log-level=error && node --max-old-space-size=6000 $S/lines.cjs $S/out2 $S/hgrid.bin $S/src/lines.bin >> $S/wall.log 2>&1 || { echo FAIL lines >> $S/wall.log; exit 1; }
python3 $O/tools/buildings_pack.py $S/out2 > $S/bpk.log 2>&1 || { echo FAIL buildings >> $S/wall.log; exit 1; }; tail -2 $S/bpk.log >> $S/wall.log
python3 $O/tools/spans_pack.py $S/out2 > $S/spk.log 2>&1 || { echo FAIL spans >> $S/wall.log; exit 1; }
node tools/pub.mjs $S/out2 --cells 2>&1 | head -2 >> $S/wall.log; echo ALLDONE >> $S/wall.log
