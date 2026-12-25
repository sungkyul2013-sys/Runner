#!/bin/bash
# commits the big files in parts and pushes each part
cd /home/user/Runner || exit 1; B=claude/sweet-shannon-gh9cft; git config core.compression 1; git config pack.threads 2; git config http.postBuffer 524288000
T=$'\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01A72G9dWPZAaQJ8EzC1WpfU'
go() { git commit -q -m "$1$T" || return; for i in 1 2 3 4; do if timeout 900 git push -q -u origin $B 2>&1 | tail -4; [ ${PIPESTATUS[0]} -eq 0 ]; then echo "$(date -u +%T) pushed: $1"; return; fi; echo "retry $i"; sleep $((i*8)); done; echo "FAILED: $1"; exit 1; }
date -u +%T
git add orbit/README.md orbit/CREDITS.md orbit/tools orbit/assets/MODELS.md orbit/assets/pictures orbit/assets/own flight/scripts/build_kanto.py; go "Readme, development tools, source pictures and the player's own car files"
git add orbit/data; go "Game data: land, cities, vehicles, textures, sounds"
i=0; for f in $(ls -S orbit/assets/models/*.glb); do i=$((i+1)); git add "$f"; if [ $((i%15)) -eq 0 ]; then go "Source models, part $((i/15))"; fi; done; git diff --cached --quiet || go "Source models, last part"
echo ALLDONE
