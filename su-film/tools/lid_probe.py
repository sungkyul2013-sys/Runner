import sys; sys.path.insert(0,'/home/user/Runner/su-film/src')
import numpy as np, headmesh as hm, time
S=sys.argv[1]; d=np.load(S+'/assets/gnm/mother_base.npz'); V,Q,uv,tile=d['V'],d['quads'],d['uv'],d['tile']; G=dict(zip(d['names'],d['groups']))
t=time.time(); M,q2,uv2,_=hm.subdivide(Q,len(V),uv); print('subdiv',M.shape,q2.shape,round(time.time()-t,2),'row sums',np.asarray(M.sum(1)).min().round(5),np.asarray(M.sum(1)).max().round(5))
E=set()
for q in Q[tile==1001]:
    for a,b in zip(q,np.roll(q,-1)): E.add((min(a,b),max(a,b)))
for n in ('eyelid_shrinkwrap','eyelid_thickness','eyelid_keepabove','eye_sockets'):
    k=G[n]>.5; L=(V[:,0]>0)&k; e=[x for x in E if L[x[0]] and L[x[1]]]; lp=hm.loops(e); print(n,'left n',L.sum(),'weights',np.unique(G[n].round(2))[:6],'loops',[(len(p),c) for p,c in lp][:6])
    p=lp[0][0]; 
    if n in('eyelid_shrinkwrap','eyelid_thickness'): print((V[p]*1000).round(1)[::max(1,len(p)//10)].tolist())
lm=open('/home/user/google/gnm/gnm/shape/data/landmarks/head_sparse_68.txt').read().split('\n'); print(len(lm),lm[:4])
