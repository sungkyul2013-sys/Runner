#!/bin/bash
# objget.sh list   lines "uid path" -> assets/objaverse/uid.glb
S=/tmp/claude-0/s/673020358756/scratchpad; cd $S/assets/objaverse
xargs -P 5 -L 1 bash -c '[ -s $0.glb ] || { curl -sfL --retry 3 --max-time 240 -o $0.part https://huggingface.co/datasets/allenai/objaverse/resolve/main/$1 && mv $0.part $0.glb; }; ls -la $0.glb | awk "{print \$5,\$9}"' < $1
echo GOT
