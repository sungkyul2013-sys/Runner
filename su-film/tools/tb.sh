#!/bin/bash
# tb.sh key [finish json]   one test from work/tests_b.json -> renders/s2/<key>.jpg
S=/tmp/claude-0/s/673020358756/scratchpad; nice -n 6 bash $S/scripts/s2.sh $1 "$(python3 -I -c "import json,sys; print(json.dumps(json.load(open('$S/work/tests_b.json'))[sys.argv[1]]))" $1)" "${2:-{\"exposure\":0.2,\"white\":8,\"grain\":0.007}}"
