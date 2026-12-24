#!/bin/bash
# pics.sh id… : final start pictures, three pages at a time -> out2/st_<id>.webp
cd "$(dirname "$0")"; rm -rf pic; mkdir -p pic; ids=("$@"); n=${#ids[@]}
one() { k=$1; a=(); names=(); for ((i=k;i<n;i+=3)); do a+=("#__pic('${ids[$i]}',undefined,6)"); names+=("${ids[$i]}"); done; [ ${#a[@]} = 0 ] && return; timeout 600 node shot.cjs $PWD/pic/p$k ${W:-1200} ${H:-900} 1 "tier=${T:-high}&fq=${FQ:-512}" "${a[@]}" > pic/p$k.log 2>&1; j=0; for m in "${names[@]}"; do python3 -c "
from PIL import Image; import sys
im=Image.open('pic/p$k'+'_$j.jpg').convert('RGB'); im.save('pic/st_$m.png'); im.save('out2/st_$m.webp',quality=76,method=6)"; j=$((j+1)); done; }
one 0 & one 1 & one 2 & wait; date > pic/done
