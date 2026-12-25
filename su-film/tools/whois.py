"""whois.py settings.json W px,py;px,py...   builds the trench with the two men and names every object a camera ray passes, front to back"""
import sys, json, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import trench, bpy
from mathutils import Vector
S='/tmp/claude-0/s/673020358756/scratchpad/'; c=json.load(open(S+'work/trench.json')); c.update(json.load(open(S+'work/'+sys.argv[1]))); W=int(sys.argv[2]); c.update(w=W,spp=1,threads=4,quick=1); s,_=trench.trench(c); dg=bpy.context.evaluated_depsgraph_get(); k=c['cam']; e=np.array(k['eye']); f=np.array(k['at'])-e; f/=np.linalg.norm(f); r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,f); H=W/2.388
for q in sys.argv[3].split(';'):
    x,y=map(float,q.split(',')); D=f+r*(x-W/2)/W*36/k['lens']-u*(y-H/2)/W*36/k['lens']; D/=np.linalg.norm(D); o=e+D*.5; print('pixel',q)
    for i in range(7):
        ok,p,n,j,ob,_m=s.sc.ray_cast(dg,Vector(o),Vector(D))
        if not ok: break
        m=ob.evaluated_get(dg).data.polygons[j].material_index if ob.type=='MESH' else -1; print('   ',round(float(np.linalg.norm(np.array(p)-e)),4),ob.name,ob.data.materials[m].name if m>=0 and len(ob.data.materials) else '',tuple(round(v,3) for v in p)); o=np.array(p)+D*.0002
print('who end',flush=True)
