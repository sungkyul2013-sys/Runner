#!/bin/bash
# shot.sh <script> <name> '<json tail>' : render in the background, log to logs/<name>.txt
S=/tmp/claude-0/s/673020358756/scratchpad; . $S/venv/bin/activate; cd /home/user/Runner/su-film/src; mkdir -p $S/renders/look
nohup python $1 -- "{\"paths\":\"$S/paths.json\",\"out\":\"$S/renders/look/$2.jpg\"$3}" > $S/logs/$2.txt 2>&1 &
