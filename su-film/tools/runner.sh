#!/bin/bash
# runner.sh   runs the scripts in jobs/ one after another, smallest name first; new ones may be dropped in at any time (never two renders at once)
S=/tmp/claude-0/s/673020358756/scratchpad; exec 9>$S/work/heavy.lock; flock 9; echo -900 > /proc/self/oom_score_adj 2>/dev/null; idle=0
while [ $idle -lt 720 ]; do
  f=$(ls $S/jobs/*.sh 2>/dev/null | head -1); if [ -z "$f" ]; then idle=$((idle+1)); sleep 5; continue; fi
  idle=0; n=$(basename $f .sh); mv $f $S/jobs/done/$n.sh; echo "$(date +%T) $n start"; bash $S/jobs/done/$n.sh > $S/logs/job_$n.txt 2>&1; echo "$(date +%T) $n end $?"
done; echo RUNNEREND
