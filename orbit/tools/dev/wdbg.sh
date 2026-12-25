#!/bin/bash
# wdbg.sh "glsl vec3 expression" view... : shows a value of the water shader instead of its colour
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S; X="$1"; shift
rm -f sh_*.jpg; timeout 100 node shot.cjs $S/sh 640 360 2 "tier=mid&fq=128" "$1" "!(()=>{const m=E.terrain.mat;m.fragmentShader=m.fragmentShader.replace('saturate(foam));','saturate(foam)); col = ($X)*3.;');m.needsUpdate=true})()" "$@" 2>&1 | grep -v "^$" | cut -c1-200 | head -12
python3 - <<'PY'
from PIL import Image; import glob
ims=[Image.open(f) for f in sorted(glob.glob('sh_*.jpg'),key=lambda f:int(f[3:-4]))]; w,h=ims[0].size; o=Image.new('RGB',(w,h*len(ims))); [o.paste(m,(0,h*i)) for i,m in enumerate(ims)]; o.save('c.jpg',quality=90)
PY
