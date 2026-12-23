"""ph_model.py res id...   photoscanned CC0 props (blend + textures) from Poly Haven"""
import sys, json, os, subprocess, concurrent.futures as cf
res, ids = sys.argv[1], sys.argv[2:]; R = '/tmp/claude-0/s/673020358756/scratchpad/assets/polyhaven/models/'
def get(u, p):
    if os.path.exists(p) and os.path.getsize(p) > 200: return True
    os.makedirs(os.path.dirname(p), exist_ok=True); return subprocess.run(['curl', '-sf', '--retry', '3', '--max-time', '200', '-o', p, u]).returncode == 0
def one(i):
    f = json.loads(subprocess.run(['curl', '-sf', '--retry', '3', '--max-time', '40', f'https://api.polyhaven.com/files/{i}'], capture_output=True).stdout); b = f['blend']; r = res if res in b else sorted(b)[0]; q = b[r]['blend']; d = R + i + '/'; ok = get(q['url'], d + i + '.blend')
    for k, v in q.get('include', {}).items():
        if '..' in k or k.startswith('/'): continue
        ok &= get(v['url'], d + k)
    return i, r, ok
with cf.ThreadPoolExecutor(5) as ex:
    for f in [ex.submit(one, i) for i in ids]:
        try: print(*f.result(), flush=True)
        except Exception as e: print('ERR', repr(e)[:160], flush=True)
