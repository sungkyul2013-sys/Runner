import json,struct,sys
for f in sys.argv[1:]:
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); t=0; no=0
    cnt={}
    def walk(i):
        q=j['nodes'][i]
        if 'mesh' in q: cnt[q['mesh']]=cnt.get(q['mesh'],0)+1
        for c in q.get('children',[]): walk(c)
    sc=j['scenes'][j.get('scene',0)]
    for i in sc['nodes']: walk(i)
    for mi,k in cnt.items():
        for p in j['meshes'][mi]['primitives']:
            a=p.get('indices'); c=j['accessors'][a]['count'] if a is not None else j['accessors'][p['attributes']['POSITION']]['count']
            t+=c//3*k
            if 'NORMAL' not in p['attributes']: no+=1
    im=[ (i.get('mimeType','?')[6:], j['bufferViews'][i['bufferView']]['byteLength']//1024) for i in j.get('images',[]) if 'bufferView' in i]
    print(f.split('/')[-1], 'tris',t,'without normals',no,'pictures',len(im),'KB',sum(x[1] for x in im), sorted(im,key=lambda x:-x[1])[:4])
