#!/bin/bash
# gal.sh: the picture set for the player. two sessions at a time, sharp (deviceScaleFactor 2)
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S; export NODE_PATH=$(npm root -g) DSF=2
one() { IFS='|' read -r n w h t q st <<< "$1"; rm -f ga_${n}_[0-9e]*.jpg; mapfile -t steps < <(printf '%s' "$st" | sed 's/;;/\n/g'); timeout 900 node ui.cjs $S/ga_$n $w $h $t "$q" "file:$S/w.js" "file:$S/gx.js" "${steps[@]}" > ga_$n.log 2>&1; }
Q=${Q:-tier=high}
for a in "$@"; do while [ $(jobs -rp | wc -l) -ge ${J:-2} ]; do sleep 1; done; one "$a" & done; wait; echo done > ga_done.txt
