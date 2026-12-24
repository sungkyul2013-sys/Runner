import sys,json,os,urllib.request,concurrent.futures as cf
P='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/ph/m/'; res=sys.argv[1]; ids=sys.argv[2:]
def get(u):
    for k in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch/1.0'}),timeout=90).read()
        except Exception as e: err=e
    raise err
def one(i):
    try:
        f=json.loads(get('https://api.polyhaven.com/files/'+i)); g=f['gltf']; r=res if res in g else sorted(g)[0]; e=g[r]['gltf']; D=P+i+'/'; tot=0; jobs=[(e['url'],D+i+'.gltf')]+[(v['url'],D+os.path.normpath('/'+k).lstrip('/')) for k,v in e.get('include',{}).items()]
        for u,p in jobs:
            os.makedirs(os.path.dirname(p),exist_ok=True)
            if not os.path.exists(p): open(p,'wb').write(get(u))
            tot+=os.path.getsize(p)
        j=json.load(open(D+i+'.gltf')); tri=sum(j['accessors'][q['indices']]['count']//3 for m in j['meshes'] for q in m['primitives'])
        return i,r,f'{tot/1e6:.1f}MB','tris',tri,'meshes',len(j['meshes']),'mats',[m.get('name') for m in j.get('materials',[])]
    except Exception as x: return i,'ERR',str(x)[:120]
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(one,ids): print(*r)
