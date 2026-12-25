#!/bin/bash
# commits the game data (and the finished sources named as arguments) and pushes
cd /home/user/Runner || exit 1; B=claude/sweet-shannon-gh9cft; T=$'\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01A72G9dWPZAaQJ8EzC1WpfU'
git add orbit/data "${@:2}" && git commit -q -m "$1$T"; for i in 1 2 3 4; do if timeout 900 git push -q -u origin $B 2>&1 | tail -4; [ ${PIPESTATUS[0]} -eq 0 ]; then echo "$(date -u +%T) pushed"; git log --oneline | head -1; exit 0; fi; echo "retry $i"; sleep $((i*8)); done; echo FAILED
