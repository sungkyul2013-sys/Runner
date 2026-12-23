"""ph_tex.py tex|hdr res id...   photographed CC0 materials and skies"""
import sys, json, os, subprocess, concurrent.futures as cf
kind, res, ids = sys.argv[1], sys.argv[2], sys.argv[3:]; R='/tmp/claude-0/s/673020358756/scratchpad/assets/polyhaven/'
def get(u, p):
    if os.path.exists(p) and os.path.getsize(p) > 1000: return p
    os.makedirs(os.path.dirname(p), exist_ok=True); r = subprocess.run(['curl','-sf','--retry','3','--max-time','280','-o',p,u]); return p if r.returncode == 0 else 'FAILED ' + u
def files(i): return json.loads(subprocess.run(['curl','-sf','--retry','3','--max-time','40',f'https://api.polyhaven.com/files/{i}'],capture_output=True).stdout)
def one(i):
    f = files(i); out = []
    if kind == 'hdr': q = f['hdri'][res]; e = 'hdr' if 'hdr' in q else 'exr'; out.append(get(q[e]['url'], f'{R}hdri/{i}_{res}.{e}'))
    else:
        for k, v in f.items():
            if k in ('Diffuse','diff_png','nor_gl','Rough','Displacement','AO','Translucent') and res in v: q = v[res]; e = 'jpg' if 'jpg' in q else 'png'; out.append(get(q[e]['url'], f'{R}tex/{i}/{k}.{e}'))
    return i, [os.path.basename(o) if not o.startswith('F') else o for o in out]
with cf.ThreadPoolExecutor(6) as ex:
    for f in [ex.submit(one, i) for i in ids]:
        try: print(*f.result())
        except Exception as e: print('ERR', repr(e)[:160])
