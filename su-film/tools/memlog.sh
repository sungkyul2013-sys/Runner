#!/bin/bash
# memlog.sh command...   runs it and notes its memory every two seconds
S=/tmp/claude-0/s/673020358756/scratchpad; "$@" & p=$!; : > $S/logs/mem.txt; while kill -0 $p 2>/dev/null; do echo "$(date +%T) $(ps -eo rss,args --sort=-rss | grep -m1 'src/' | awk '{print int($1/1024)}')" >> $S/logs/mem.txt; sleep 2; done; wait $p
