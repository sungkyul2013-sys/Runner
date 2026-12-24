import json,struct,sys
S='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/'
import os
for n in sys.argv[1:]:
    f=S+'sk/m/'+n+'.glb'
    if not os.path.exists(f): f=S+'own/'+n+'.glb'
    b=open(f,'rb').read(); L=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+L]); use={}
    for nd in j['nodes']:
        if 'mesh' in nd:
            for p in j['meshes'][nd['mesh']]['primitives']: use.setdefault(p.get('material'),[]).append(nd.get('name','?')[:26])
    print('==',n)
    for i,m in enumerate(j.get('materials',[])):
        p=m.get('pbrMetallicRoughness',{}); print(i,m.get('name'),m.get('alphaMode','O')[0],[round(x,2) for x in p.get('baseColorFactor',[1,1,1,1])],'m%.1f r%.1f'%(p.get('metallicFactor',1),p.get('roughnessFactor',1)),('T%d'%p['baseColorTexture']['index']) if 'baseColorTexture' in p else '', 'em'+str(m.get('emissiveFactor')) if m.get('emissiveFactor') else '','emT' if 'emissiveTexture' in m else '','|',len(use.get(i,[])),','.join(use.get(i,[])[:3]))
