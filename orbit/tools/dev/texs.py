import json,struct,sys,io
from PIL import Image
ims=[]
for f in sys.argv[2:]:
    b=open(f,'rb').read(); n=struct.unpack('<I',b[12:16])[0]; j=json.loads(b[20:20+n]); bi=b[20+n+8:]
    for i,m in enumerate(j['materials']):
        p=m.get('pbrMetallicRoughness',{}); t=p.get('baseColorTexture'); print(f.split('/')[-1],i,m.get('name'),m.get('alphaMode'),p.get('baseColorFactor'),'tex' if t else '-')
        if t:
            im=j['images'][j['textures'][t['index']]['source']]; v=j['bufferViews'][im['bufferView']]; q=Image.open(io.BytesIO(bi[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']])); print('   ',q.size,q.mode,'alpha' if q.mode in('RGBA','LA','P') else '')
            if q.mode=='RGBA':
                a=q.split()[3]; print('    alpha range',a.getextrema())
            r=q.convert('RGBA'); bg=Image.new('RGBA',r.size,(255,0,255,255)); bg.alpha_composite(r); ims.append(bg.convert('RGB').resize((400,400)))
if ims:
    o=Image.new('RGB',(400*min(4,len(ims)),400*((len(ims)+3)//4)))
    for i,q in enumerate(ims): o.paste(q,(i%4*400,i//4*400))
    o.save(sys.argv[1],quality=90)
