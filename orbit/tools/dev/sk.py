import sys,json,urllib.request,urllib.parse,concurrent.futures as cf
def q(t):
    o=[]
    for lic in ('cc0','by'):
        u='https://api.sketchfab.com/v3/search?'+urllib.parse.urlencode(dict(type='models',q=t,downloadable='true',license=lic,sort_by='-likeCount',count=12))
        try: d=json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'asset-fetch/1.0'}),timeout=40))
        except Exception as e: o.append((t,lic,'ERR',str(e)[:80])); continue
        for m in d['results']: o.append((t,lic,m['uid'],m['name'][:46],m['faceCount'],m['likeCount'],m['user']['username'][:18],[ (k,v and v.get('size') and round(v['size']/1e6,1)) for k,v in (m.get('archives') or {}).items() if k in('glb','gltf')]))
    return o
seen=set()
with cf.ThreadPoolExecutor(6) as ex:
    for r in ex.map(q,sys.argv[1:]):
        for x in r:
            if x[2] in seen: continue
            seen.add(x[2]); print(*x[1:],'|',x[0])
