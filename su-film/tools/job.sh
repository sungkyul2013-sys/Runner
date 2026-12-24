#!/bin/bash
# job.sh name command...   puts one render into the queue
S=/tmp/claude-0/s/673020358756/scratchpad; n=$1; shift; printf 'cd %s\n' $S > $S/jobs/.$n.tmp; printf '%q ' "$@" >> $S/jobs/.$n.tmp; echo >> $S/jobs/.$n.tmp; mv $S/jobs/.$n.tmp $S/jobs/$n.sh
