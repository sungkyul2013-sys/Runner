import sys; sys.path.insert(0,'/home/user/Runner/orbit/tools'); OUT='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/out2'; sys.argv=['x',OUT]
import numpy as np, shapely, buildings_pack as bp
bp.OUT=OUT
R,P,O,pc=bp.load(); OI=np.cumsum(R[:,10]>0)-1; co,off,A,hd,hg=bp.lines(); s_=np.minimum.reduceat(co,off[:-1]); e_=np.maximum.reduceat(co,off[:-1])
for x,z in ((-12947,4963),(-14753,3948),(-12430,4604),(-9850,3370)):
    near=np.nonzero((np.abs(R[:,0]-x)<260)&(np.abs(R[:,1]-z)<260))[0]; pt=shapely.Point(x,z)
    k=np.nonzero((s_[:,0]<x+90)&(e_[:,0]>x-90)&(s_[:,1]<z+90)&(e_[:,1]>z-90))[0]; l=sorted((round(shapely.LineString(co[off[j]:off[j+1]]).distance(pt),1),A[j].tolist(),int(off[j+1]-off[j])) for j in k)[:3]; print((x,z),'roads',l)
    for i in near:
        if R[i,10]>0:
            raw=P[O[OI[i]]:O[OI[i]+1]]; q=shapely.Polygon(raw)
        else:
            cs,sn=np.cos(R[i,4]),np.sin(R[i,4]); raw=np.array([(R[i,0]+u*R[i,2]*cs-v*R[i,3]*sn,R[i,1]+u*R[i,2]*sn+v*R[i,3]*cs) for u,v in((-1,-1),(1,-1),(1,1),(-1,1))]); q=shapely.Polygon(raw)
        v=shapely.make_valid(q)
        if v.buffer(.5).contains(pt): print('   ','outline' if R[i,10]>0 else 'box','centre',np.round(R[i,:2]).tolist(),'half',np.round(R[i,2:4],1).tolist(),'angle',round(float(R[i,4]),2),'area',round(v.area),'valid',q.is_valid,'points',len(raw),'col10',R[i,10])
