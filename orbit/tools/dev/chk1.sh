#!/bin/bash
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd /home/user/Runner/orbit
python3 tools/dev/clashes.py $S/src/net.npz $S/chk/clash.npy > $S/chk/clash.txt 2>&1
python3 $S/w/cl2.py $S/src/net.npz $S/chk/clash.npy > $S/chk/cl2.txt 2>&1
npx esbuild test/reach.ts --bundle --platform=node --format=cjs --outfile=$S/reach.cjs --log-level=error; DATA=$S/out2 timeout 1500 node --max-old-space-size=3000 $S/reach.cjs > $S/chk/reach.txt 2>&1
npx esbuild test/steps.ts --bundle --platform=node --format=cjs --outfile=$S/steps.cjs --log-level=error; TOP=20 DATA=$S/out2 timeout 1500 node --max-old-space-size=6000 $S/steps.cjs $S/hgrid.bin > $S/chk/steps.txt 2>&1
npx esbuild test/lanes.ts --bundle --platform=node --format=cjs --outfile=$S/lanes.cjs --log-level=error; for c in 19_17 20_17 21_17 15_14 16_14; do EACH=1 TOP=10 DATA=$S/out2 timeout 900 node --max-old-space-size=3000 $S/lanes.cjs $S/hgrid.bin $c > $S/chk/lanes_$c.txt 2>&1; done
npx esbuild test/joints.ts --bundle --platform=node --format=cjs --outfile=$S/joints.cjs --log-level=error; timeout 900 node --max-old-space-size=4000 $S/joints.cjs $S/out2 $S/hgrid.bin > $S/chk/joints.txt 2>&1
npx esbuild test/through.ts --bundle --platform=node --format=cjs --outfile=$S/through.cjs --log-level=error; EACH=5 DATA=$S/out2 timeout 900 node --max-old-space-size=4000 $S/through.cjs $S/hgrid.bin > $S/chk/through.txt 2>&1
echo DONE > $S/chk/done.txt
