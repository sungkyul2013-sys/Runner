#!/bin/bash
# restore.sh   새 컴퓨터(또는 새 세션)에서 작업 폴더를 되살린다. 코드가 쓰는 경로는 아래 S 하나로 고정돼 있다.
# 1) 파이썬 환경  2) 시뮬레이션 결과·설정·대기열·편지 글씨 풀기  3) 종이 질감 다시 만들기  4) 내려받을 자료 안내(ASSETS.md)
set -e
S=/tmp/claude-0/s/673020358756/scratchpad; R=/home/user/Runner/su-film; mkdir -p $S; cd $S
mkdir -p scripts jobs/done jobs/held logs renders/{final,s2,s3,b,p1,check} work/{exr,pair,uni2,uni3,blood,man4,man5,bags,bagpack,plume} assets/{paper/world,pulp,polyhaven/{tex,models,hdri},objaverse,lps,mocap/{bvh,interhuman}} actors audio/casting perf fonts
[ -x venv/bin/python ] || { uv venv --python 3.13 venv; uv pip install --python venv/bin/python -r $R/state/requirements.txt; }
cp -n $R/tools/* scripts/; chmod +x scripts/*.sh
venv/bin/python $R/state/pack.py unpack $R/state/data $S
cp -n $R/state/settings/*.json work/; mv -n work/paths.json paths.json 2>/dev/null || true; mv -n work/V18_x.json work/V20_x.json work/pair/ 2>/dev/null || true
cp -n $R/state/letter/* assets/paper/world/; cp -n $R/state/readers.png work/; cp -n $R/state/voices/*.mp3 audio/casting/
cp -n $R/state/jobs/*.sh jobs/; cp -n $R/state/jobs/held/*.sh jobs/held/
cp -n $R/state/pictures/set_a/*.jpg renders/s2/; cp -n $R/state/pictures/set_b/*.jpg renders/b/; cp -n $R/state/pictures/original/*.jpg renders/p1/
cp -n $R/state/pictures/embrace/wide_M4.jpg renders/final/M4.jpg; cp -n $R/state/pictures/embrace/hand_H3b.jpg renders/final/H3b.jpg
if [ "$1" = pulp ]; then for t in "a 20 200" "b 6 640" "c 8 500 writing" "d 16 250 writing"; do set -- $t; [ -s assets/pulp/$1/pulp_h.png ] || venv/bin/python $R/src/pulp.py assets/pulp/$1 $2 $3 $4; done; fi
echo "풀었습니다. 다음: $R/state/ASSETS.md 의 자료를 내려받고(종이 질감은 'restore.sh pulp'), 피부 지도를 다시 굽고, scripts/runner.sh 를 켠다."
