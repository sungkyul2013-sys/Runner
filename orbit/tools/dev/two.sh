#!/bin/bash
# two.sh "tierA query" "tierB query" view... : the same views with two settings side by side (uses the last build)
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S; A=$1; B=$2; shift 2
(timeout 95 node shot.cjs $S/ta 720 405 3 "$A" "$@" > ta.log 2>&1) & (timeout 95 node shot.cjs $S/tb 720 405 3 "$B" "$@" > tb.log 2>&1) & wait; cut -c1-300 ta.log | tail -12; echo ----; cut -c1-300 tb.log | tail -12
python3 - <<'PY'
import glob; from PIL import Image
a=sorted(glob.glob('ta_*.jpg'),key=lambda f:int(f[3:-4])); b=sorted(glob.glob('tb_*.jpg'),key=lambda f:int(f[3:-4])); n=max(len(a),len(b)); o=Image.new('RGB',(1440,405*n))
for i,f in enumerate(a): o.paste(Image.open(f),(0,405*i))
for i,f in enumerate(b): o.paste(Image.open(f),(720,405*i))
o.save('c.jpg',quality=88)
PY
