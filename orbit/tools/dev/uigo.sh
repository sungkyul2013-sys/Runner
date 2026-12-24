#!/bin/bash
# uigo.sh: build once, then run player-like sessions in parallel. each arg: "name|W|H|touch|query|step;;step;;..."
S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; export NODE_PATH=$(npm root -g); pkill -STOP -f imagine.py; trap 'pkill -CONT -f imagine.py' EXIT
cd /home/user/Runner/orbit && [ -z "$NOBUILD" ] && { node build.mjs --dev | tail -1; npx tsc --noEmit -p tsconfig.json | head -8; }
cd $S; for a in "$@"; do IFS='|' read -r n w h t q st <<< "$a"; rm -f ui_${n}_[0-9e]*.jpg; mapfile -t steps < <(printf '%s' "$st" | sed 's/;;/\n/g'); steps+=(); (timeout ${TL:-100} node ui.cjs $S/ui_$n $w $h $t "$q" "${steps[@]}" > ui_$n.log 2>&1) & done; wait
for a in "$@"; do n=${a%%|*}; echo "== $n"; head -${LINES_MAX:-24} ui_$n.log | cut -c1-${CUT:-700}; done
python3 - "$@" <<'PY'
import sys,glob; from PIL import Image
for a in sys.argv[1:]:
    n,w,h=a.split('|')[:3]; f=sorted(glob.glob(f'ui_{n}_[0-9]*.jpg'),key=lambda f:int(f.split('_')[-1][:-4]))
    if not f: continue
    im=[Image.open(x) for x in f]; w,h=im[0].size; c=max(1,min(len(im),(1800 if h>w else 1700)//w)); r=-(-len(im)//c); o=Image.new('RGB',(w*c,h*r)); [o.paste(m,(w*(i%c),h*(i//c))) for i,m in enumerate(im)]; o.save(f'ui_{n}.jpg',quality=90)
PY
