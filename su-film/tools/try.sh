#!/bin/bash
# try.sh out width spp threads scene '{overrides}'   one quick test of a scene from shots.py
S=/tmp/claude-0/s/673020358756/scratchpad; mapfile -t J < <(python3 -I - "$5" "$2" "$3" "$4" "${6:-{\}}" <<'PY'
import sys, json, runpy; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import shots
n, w, q, t, o = sys.argv[1:]; d, f = shots.F[n]; o = json.loads(o); f = {**f, **o.pop('finish', {})}; print(json.dumps({**d, 'w': int(w), 'spp': int(q), 'threads': int(t), **o})); print(json.dumps(f))
PY
); bash $S/scripts/s2.sh $1 "${J[0]}" "${J[1]}"
