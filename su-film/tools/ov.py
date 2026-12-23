"""ov.py uid...  is a model in the open Objaverse index? prints its path; with -d also downloads it"""
import gzip, json, sys, os, subprocess
S='/tmp/claude-0/s/673020358756/scratchpad/assets/objaverse/'; p=json.load(gzip.open(S+'object-paths.json.gz')); d='-d' in sys.argv
for u in [a for a in sys.argv[1:] if a!='-d']:
    q=p.get(u); print(u,q)
    if d and q and not os.path.exists(S+u+'.glb'): r=subprocess.run(['curl','-sL','--max-time','50','-o',S+u+'.glb','-w','%{http_code} %{size_download}','https://huggingface.co/datasets/allenai/objaverse/resolve/main/'+q],capture_output=True,text=True); print(r.stdout)
