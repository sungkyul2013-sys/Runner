#!/bin/bash
# queue.sh worker of  : renders every key frame whose index matches the worker
S=/tmp/claude-0/s/673020358756/scratchpad; cd $S; i=0
python3 scripts/keys.py ${@:3} | while IFS=$'\t' read -r n a b; do i=$((i+1)); [ $((i % $2)) -eq $1 ] || continue; nice -n 8 scripts/multi.sh "$n" "$a" "$b" < /dev/null > logs/q_$n.txt 2>&1; echo "$n $(tail -1 logs/q_$n.txt)" >> logs/queue.txt; done
