import sys, numpy as np
sys.path.insert(0,'/home/user/Runner/orbit/tools')
import buildings_pack as B, hgrid as HG
from world import SRC
g=np.load(f'{SRC}/hgrid.npz'); W=g['W']; H=g['H']
R,P,O,pc=B.load(); print('all',len(R))
i=np.clip(((R[:,0]-HG.X0)/16-.5).round().astype(int),0,HG.NX*2-1); j=np.clip(((R[:,1]-HG.Z0)/16-.5).round().astype(int),0,HG.NZ*2-1); w=W[j,i]
print('W',W.shape,W.dtype,float(W.min()),float(W.max()))
for lim in (0,-5,-10,-20,-40): 
    m=(w<lim); print('sd<',lim,'n',int(m.sum()),'by piece',[int((m&(pc==k)).sum()) for k in range(3)],'big',int((m&(R[:,5]>300)).sum()))
m=(np.hypot(R[:,0]-38830,R[:,1]-13000)<350); q=np.nonzero(m)[0]; q=q[np.argsort(-R[q,5])][:25]
for k in q: print(np.round(R[k,:6],1).tolist(),'h',R[k,7],'fl',R[k,8],'src',R[k,9],'sd %.0f'%w[k])
