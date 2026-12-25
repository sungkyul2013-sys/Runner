#!/bin/bash
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd /home/user/Runner/orbit
SEED0=20 TL=1500 CUT=1500 $S/wd.sh "rail seoul ghost 6 90 21 4" "rail tokyo gls 6 90 21 4" > $S/chk/rail1.txt 2>&1
SEED0=30 TL=1500 CUT=1500 $S/wd.sh "rail fuji rover 6 90 19 4" "rail seoul turbo 6 90 23 4" > $S/chk/rail2.txt 2>&1
SEED0=40 TL=1500 CUT=1500 $S/wd.sh "rail all kei 6 90 16 6" "rail tokyo coupe 6 90 21 5" > $S/chk/rail3.txt 2>&1
echo DONE > $S/chk/rail_done.txt
