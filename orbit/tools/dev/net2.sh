#!/bin/bash
# sideways look at the solved network, then the whole network once more, tunnel mouths and a count of what is left; progress in net2.log
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; T=/home/user/Runner/orbit/tools; cd $S; rm -f net2.log
python3 $T/roads_aside.py $S/src > ra.log 2>&1 || { echo FAIL aside >> net2.log; exit 1; }; tail -2 ra.log | cut -c1-200 >> net2.log
DUMP=$S/src/state.npz python3 $T/roads_build.py $S/out2 > rb.log 2>&1 || { echo FAIL build >> net2.log; exit 1; }; echo built >> net2.log; cp src/net.npz src/net_e0.npz
python3 $T/roads_mouths.py $S/src > rm.log 2>&1 || { echo FAIL mouths >> net2.log; exit 1; }; tail -1 rm.log >> net2.log
python3 $T/dev/clashes.py $S/src/net.npz $S/w/clash.npy > chk/clash3.txt 2>&1; echo NETDONE >> net2.log
