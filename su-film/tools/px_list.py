import json,sys,re
raw=open(sys.argv[1]).read(); d=json.loads(raw)
print('row keys',[list(r)[:9] for r in (d.get('data') or [])[:1]], file=sys.stderr)
b=raw.replace('\\\\','\\').replace('\\/','/').replace('\\"','"')
files={}
for m in re.finditer(r'videos\.pexels\.com/video-files/(\d+)/([\w.-]+?\.mp4)',b): files.setdefault(m[1],set()).add(m[2])
names={}
for m in re.finditer(r'pexels\.com/(?:[a-z-]+/)?video/([a-z0-9-]+?)-(\d{5,})/',b): names.setdefault(m[2],m[1])
print('with file url:'); [print('  ',i,sorted(f),names.get(i,'')[:50]) for i,f in files.items()]
print('all candidates',len(names)); print('\n'.join(f'  {i} {n[:64]}' for i,n in sorted(names.items(),key=lambda x:x[1])[:120]))
