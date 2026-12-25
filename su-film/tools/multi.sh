#!/bin/bash
# multi.sh name '{json with "frames":[..]}' '{finish}'  -> one sheet of all frames
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; X=/home/user/Runner/su-film/src; rm -f $S/work/exr/$1_[0-9]*.exr
python $X/p1.py -- "$(python3 -c "import json,sys; d=json.loads(sys.argv[1].replace('@M','$S/work/man')); d['paper']='$S/assets/paper/world'; d.setdefault('rocks','$S/assets/polyhaven/models'); d['burst']=d.get('burst','').replace('@K','$S/work/smoke'); d['paths']='$S/paths.json'; d['out']='$S/work/exr/$1_%04d.exr'; print(json.dumps(d))" "$2")" > $S/logs/$1.log 2>&1; grep -E "^\[set|^built|^frame|Error|line [0-9]|error" $S/logs/$1.log
python - "$1" "${3:-{\}}" <<'PY'
import sys, json, glob, numpy as np, cv2; sys.path.insert(0,'/home/user/Runner/su-film/src'); import finish as F
S='/tmp/claude-0/s/673020358756/scratchpad/'; n,k=sys.argv[1],json.loads(sys.argv[2]); a=[]
for f in sorted(glob.glob(f'{S}work/exr/{n}_*.exr')):
    i=int(f[-8:-4]); q={a_:(np.interp(i,[p[0] for p in v],[p[1] for p in v]) if a_ in ('exposure',) and isinstance(v,list) else v) for a_,v in k.items()}; y=F.finish(F.load(f),**q); F.save(y,f'{S}renders/p1/{n}_{i:04d}.jpg'); a.append(y)
c=1 if len(a)<3 else 2
while len(a)%c: a.append(a[-1]*0)
F.save(np.vstack([np.hstack(a[i:i+c]) for i in range(0,len(a),c)]),f'{S}renders/p1/{n}.jpg')
PY
