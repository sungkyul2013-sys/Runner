#!/bin/bash
# collect finished photos and repack the skins (fast unless FULL=1)
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/gen; cd $S; pkill -STOP -f imagine.py; trap 'pkill -CONT -f imagine.py' EXIT
ln -sf ../out/t_mansion.png photos/mansion_glass.png; ln -sf ../out/t_ribbon.png photos/office_ribbon.png; ln -sf ../out/t_shops.png photos/shops_a.png
for f in out/*.png; do n=$(basename $f .png); case $n in t_*|lf_*|ad_*|vend) ;; *.tmp) ;; *) ln -sf ../out/$n.png photos/$n.png;; esac; done
F=--fast; [ -n "$FULL" ] && F=; timeout 100 python3 /home/user/Runner/orbit/tools/photo.py guides photos $S/pk --sheet $F 2>&1 | grep -E "photo|MB|Error|error"; cp pk/*.webp pk/facades.json ../n/out2/
