#!/bin/bash
# guard.sh pattern limitMB   stops my own render (only a process whose command line holds the pattern) before the machine runs out of memory
while sleep 2; do P=$(pgrep -f "python .*src/$1" | head -1); [ -z "$P" ] && { [ -n "$SEEN" ] && exit; continue; }; SEEN=1; R=$(awk '/VmRSS/{print int($2/1024)}' /proc/$P/status 2>/dev/null); [ "${R:-0}" -gt "${M:-0}" ] && M=$R && echo "$(date +%T) peak $M MB"; [ "${R:-0}" -gt "$2" ] && { echo "stopped at $R MB"; kill $P; exit; }; done
