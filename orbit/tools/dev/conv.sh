#!/bin/bash
# conv.sh name... : full conversion with baked shading, three at a time, picture generator paused meanwhile
cd /home/user/Runner/orbit/tools; export RAYS=20; pkill -STOP -f imagine.py; trap 'pkill -CONT -f imagine.py' EXIT
printf '%s\n' "$@" | xargs -P 3 -I{} sh -c 'timeout 600 node vehicle.mjs /tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/out2 {} 2>&1 | cut -c1-420' > /tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/conv.log 2>&1; echo done >> /tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/conv.log
