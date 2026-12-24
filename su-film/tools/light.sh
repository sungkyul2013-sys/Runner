#!/bin/bash
# light.sh command...   small jobs beside a big render: they are the first to go when memory runs out, and may not take more than LIM kilobytes
echo 1000 > /proc/self/oom_score_adj; ulimit -v ${LIM:-6000000}; exec nice -n 15 "$@"
