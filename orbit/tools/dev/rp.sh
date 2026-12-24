#!/bin/bash
# rp.sh "name|step;;step" ... : runs steps on the open pages, different pages at the same time. BUILD=1 builds first
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S; export NODE_PATH=$(npm root -g)
if [ -n "$BUILD" ]; then (cd /home/user/Runner/orbit && node build.mjs --dev | tail -1 && npx tsc --noEmit -p tsconfig.json | head -8); fi
curl -s -o /dev/null -m 2 http://127.0.0.1:8124/ -d '{"name":"zz","steps":[]}' || { (setsid nohup node repl.cjs > repl.log 2>&1 < /dev/null &); for i in $(seq 40); do sleep .25; grep -q ready repl.log 2>/dev/null && break; done; }
i=0; for a in "$@"; do n=${a%%|*}; python3 -c 'import sys,json; a=sys.argv[1]; n,s=a.split("|",1); print(json.dumps({"name":n,"steps":[x for x in s.split(";;") if x]}))' "$a" > rp_$n.json; (curl -s -m ${TL:-110} -d @rp_$n.json http://127.0.0.1:8124/run > rp_$n.out || echo "timeout" >> rp_$n.out) & done; wait
for a in "$@"; do n=${a%%|*}; echo "== $n"; head -${LINES_MAX:-24} rp_$n.out | cut -c1-${CUT:-600}; done
