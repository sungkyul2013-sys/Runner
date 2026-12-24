#!/bin/bash
pkill -STOP -f imagine.py; trap 'pkill -CONT -f imagine.py' EXIT
# go.sh W H frames tier view... : build, shoot, stack into c.jpg
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd /home/user/Runner/orbit && node build.mjs --dev && (npx tsc -p tsconfig.json | head -8) && cd $S && curl -s -o /dev/null http://127.0.0.1:8123/idx.json || (DATA=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/out2 setsid nohup node serve.mjs > serve.log 2>&1 < /dev/null &) ; W=$1; H=$2; F=$3; Q=$4; shift 4; rm -f sh_*.jpg; timeout 100 node shot.cjs $S/sh $W $H $F "$Q" "$@" 2>&1 | head -${LINES_MAX:-40}
python3 - "$#" ${COLS_N:-1} <<'PY'
import sys; from PIL import Image; import glob
n=int(sys.argv[1]); c=int(sys.argv[2]); ims=[Image.open(f) for f in sorted(glob.glob('sh_*.jpg'),key=lambda f:int(f[3:-4]))]
if ims:
    w,h=ims[0].size; r=-(-len(ims)//c); o=Image.new('RGB',(w*c,h*r)); [o.paste(m,(w*(i%c),h*(i//c))) for i,m in enumerate(ims)]; o.save('c.jpg',quality=90)
PY
