#!/bin/bash
# tr.sh name width spp threads '{shot overrides}' '{finish}'   the trench scene -> renders/s3/name.jpg
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; export TWIST=1 BUILD=soldier BIG=${BIG:-0}
J=$(python3 -I - "$2" "$3" "$4" "${5:-{\}}" <<'PY'
import json,sys
def merge(a,b):
    for k,v in b.items(): merge(a[k],v) if isinstance(v,dict) and isinstance(a.get(k),dict) else a.__setitem__(k,v)
c=json.load(open('/tmp/claude-0/s/673020358756/scratchpad/work/trench.json')); merge(c,json.loads(sys.argv[4])); c.update(w=int(sys.argv[1]),spp=int(sys.argv[2]),threads=int(sys.argv[3])); print(json.dumps(c))
PY
)
PROG=trench.py bash $S/scripts/s4.sh "$1" "$J" "${6:-{\"exposure\":0.0,\"white\":5\}}"
