import sys; sys.path.insert(0,'/home/user/Runner/orbit/tools'); sys.argv=['x','/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/out2']
import numpy as np, shapely, glob
from world import SRC
from roads_pack import half
R,P,O,pc=[],[],[0],[]
for f in sorted(glob.glob(f'{SRC}/bx_*_*.npz')):
    d=np.load(f)
    if not len(d['R']): continue
    R.append(d['R']); O+=(d['O'][1:]+O[-1]).tolist(); P.append(d['P'])
R=np.concatenate(R); P=np.concatenate(P); O=np.array(O); OI=np.cumsum(R[:,10]>0)-1
d=np.load(f'{SRC}/net.npz'); co,off,A=d['co'],d['off'],d['A']; HW=np.array([half(int(c),int(o)) for c,o in zip(A[:,0],A[:,2])])
BB=np.column_stack([np.minimum.reduceat(co[:,0],off[:-1]),np.maximum.reduceat(co[:,0],off[:-1]),np.minimum.reduceat(co[:,1],off[:-1]),np.maximum.reduceat(co[:,1],off[:-1])])
for x,z in ():
    near=np.nonzero((np.abs(R[:,0]-x)<200)&(np.abs(R[:,1]-z)<200))[0]; hit=[]
    for i in near:
        if R[i,10]>0: pg=shapely.make_valid(shapely.Polygon(P[O[OI[i]]:O[OI[i]+1]]))
        else:
            cs,sn=np.cos(R[i,4]),np.sin(R[i,4]); pg=shapely.Polygon([(R[i,0]+u*R[i,2]*cs-v*R[i,3]*sn,R[i,1]+u*R[i,2]*sn+v*R[i,3]*cs) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))])
        if pg.buffer(1).contains(shapely.Point(x,z)): hit.append((i,pg))
    k=np.nonzero((BB[:,0]<x+100)&(BB[:,1]>x-100)&(BB[:,2]<z+100)&(BB[:,3]>z-100)&(A[:,3]==0))[0]; L=[shapely.LineString(co[off[j]:off[j+1]]) for j in k]
    for i,pg in hit:
        u=shapely.union_all([shapely.buffer(l,w+.5,cap_style='flat') for l,w in zip(L,HW[k]) if l.distance(pg)<w+.5]); q=pg.difference(u); g=list(q.geoms) if hasattr(q,'geoms') else [q]
        print((x,z),'box' if R[i,10]<=0 else 'outline','half',np.round(R[i,2:4],1).tolist(),'area',round(pg.area),'height',R[i,7],'parts',[(round(a.area),len(a.interiors)) for a in g if a.geom_type=='Polygon'][:9],'road classes',A[k[[l.distance(pg)<1 for l in L]],0].tolist())
print('----')
for x,z in ((-6865,-13202),(4352,-14228),(-41363,55707)):
    k=np.nonzero((BB[:,0]<x+60)&(BB[:,1]>x-60)&(BB[:,2]<z+60)&(BB[:,3]>z-60))[0]; pt=shapely.Point(x,z); l=sorted((round(shapely.LineString(co[off[j]:off[j+1]]).distance(pt),1),A[j].tolist(),np.round(co[off[j]],0).tolist(),np.round(co[off[j+1]-1],0).tolist()) for j in k)[:6]
    print((x,z),l)
