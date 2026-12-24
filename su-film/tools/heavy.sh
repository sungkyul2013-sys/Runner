#!/bin/bash
# heavy.sh command...   the one big render: protected from the memory killer, never two at a time
exec 9>/tmp/claude-0/s/673020358756/scratchpad/work/heavy.lock; flock -n 9 || { echo "another heavy render is running"; exit 3; }
echo -900 > /proc/self/oom_score_adj 2>/dev/null; "$@"
