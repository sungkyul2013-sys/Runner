cd /tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/gen
while pgrep -f "imagine.py klein j1.json" > /dev/null; do sleep 3; done
for j in j2 j3 j4 j5; do mamba/envs/g/bin/python /home/user/Runner/orbit/tools/imagine.py klein $j.json out > $j.log 2>&1; done
