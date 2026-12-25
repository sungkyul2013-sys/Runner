#!/bin/bash
# hugshot.sh NAME settings.json width spp '{finish}' '{motes}'   one shot of the embrace: picture, air, dust, finish -> renders/final/NAME.jpg
S=/tmp/claude-0/s/673020358756/scratchpad; cd $S; mkdir -p renders/final; (scripts/guard.sh trench.py 14700 > logs/guard_$1.txt 2>&1 &)
(echo 300 > /proc/self/oom_score_adj; ulimit -v 26000000; exec timeout 3400 scripts/tr.sh "$1" "$3" "$4" 4 "$(cat work/$2)" "$5") > logs/try_$1.txt 2>&1      # small tests (score 1000) are always stopped before this one
. venv/bin/activate; python scripts/airfin.py "$1_0000" "renders/final/$1.jpg" "$(cat work/air1.json)" "$5" "$6" > logs/air_$1.txt 2>&1; tail -2 logs/air_$1.txt
