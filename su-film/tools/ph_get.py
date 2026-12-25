import sys, json, os, urllib.request as U, concurrent.futures as F
R='/tmp/claude-0/s/673020358756/scratchpad/assets/polyhaven/models/'; res=sys.argv[1]; H={'User-Agent':'film-asset-fetch'}
def get(u,p):
    if os.path.exists(p) and os.path.getsize(p)>0: return
    os.makedirs(os.path.dirname(p),exist_ok=True); d=U.urlopen(U.Request(u,headers=H),timeout=90).read(); open(p,'wb').write(d)
def one(k):
    j=json.load(U.urlopen(U.Request(f'https://api.polyhaven.com/files/{k}',headers=H),timeout=40)); b=j['blend']; r=res if res in b else sorted(b)[0]; b=b[r]['blend']; get(b['url'],f'{R}{k}/{k}.blend'); [get(v['url'],f'{R}{k}/{p}') for p,v in b.get('include',{}).items()]; return k,r,round(b['size']/1e6,1)
with F.ThreadPoolExecutor(5) as ex:
    for k,f in {k:ex.submit(one,k) for k in sys.argv[2:]}.items():
        try: print(f.result(),flush=True)
        except Exception as e: print(k,'FAIL',str(e)[:90],flush=True)
