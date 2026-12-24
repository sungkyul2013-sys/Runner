import sys,json,os,urllib.request,concurrent.futures as cf
P='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/ph/t/'; res=sys.argv[1]; ids=sys.argv[2:]
def get(u,b=False):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch/1.0'}),timeout=60).read()
        except Exception as e: err=e
    raise err
def one(i):
    os.makedirs(P+i,exist_ok=True); f=json.loads(get('https://api.polyhaven.com/files/'+i)); out=[]
    for k,s in (('Diffuse','d'),('nor_gl','n'),('Rough','r'),('Displacement','h'),('AO','a')):
        key=next((q for q in f if q.lower()==k.lower()),None)
        if not key: continue
        r=f[key].get(res) or f[key][sorted(f[key])[0]]; t=r.get('jpg') or r.get('png')
        if not t: continue
        p=P+i+'/'+s+'.'+t['url'].rsplit('.',1)[1]
        if not os.path.exists(p): open(p,'wb').write(get(t['url']))
        out.append(s)
    return i,''.join(out)
with cf.ThreadPoolExecutor(8) as ex:
    for r in ex.map(lambda i: (lambda: one(i))() , ids): print(*r,end='; ')
