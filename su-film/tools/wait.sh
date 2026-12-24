#!/bin/bash
# wait.sh seconds file pattern   waits until a line appears in a log, or the time is up
for i in $(seq 1 $1); do grep -qE "$3" "$2" 2>/dev/null && break; sleep 1; done; tail -n ${4:-3} "$2" | cut -c1-420
