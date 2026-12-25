"""slit.py '{trench settings}' W px0,px1,py0,py1   builds the trench without the men and says what the camera's rays meet around a place in the picture"""
import sys, json, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import trench, bpy
from mathutils import Vector
S='/tmp/claude-0/s/673020358756/scratchpad/'; c=json.load(open(S+'work/trench.json')); c.update(json.loads(sys.argv[1])); c.pop('pair',None); c.update(w=int(sys.argv[2]),spp=1,threads=2); W=int(sys.argv[2]); x0,x1,y0,y1=map(int,sys.argv[3].split(','))
s,_=trench.trench(c); print('end',s.tr.end,flush=True); dg=bpy.context.evaluated_depsgraph_get(); k=c['cam']; e=np.array(k['eye']); f=np.array(k['at'])-e; f/=np.linalg.norm(f); r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,f); H=W/2.388; import collections; hit=collections.Counter(); far=[]
for y in range(y0,y1,1):
    row=[]
    for x in range(x0,x1,4):
        D=f+r*(x-W/2)/W*36/k['lens']-u*(y-H/2)/W*36/k['lens']; D/=np.linalg.norm(D); ok,p,n,i,o,_m=s.sc.ray_cast(dg,Vector(e+D*.9),Vector(D)); nm=o.name if ok else 'SKY'; hit[nm]+=1; row.append((nm,None if not ok else tuple(round(v,2) for v in p)))
        if not ok: far.append((x,y))
    if y%4==0: print(y,row[len(row)//4][:2],row[len(row)//2][:2],row[3*len(row)//4][:2])
print(hit); print('sky holes',len(far), (min(a for a,b in far),max(a for a,b in far),min(b for a,b in far),max(b for a,b in far)) if far else None)
