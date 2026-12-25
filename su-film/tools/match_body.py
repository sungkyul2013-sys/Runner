# vertex correspondence between the head model and the head part of the body model (same topology, different order)
import numpy as np, collections
from scipy.spatial import cKDTree
S='/tmp/claude-0/s/673020358756/scratchpad/assets/gnm/raw/'; b=np.load(S+'gnm_body.npz',allow_pickle=True); h=np.load(S+'gnm_head.npz',allow_pickle=True); g=dict(zip(b['vertex_group_names'],b['vertex_groups']))
bi=np.nonzero(g['head']>.5)[0]; Eb=b['expression_basis'][:,bi].transpose(1,0,2).reshape(len(bi),-1); Eh=h['expression_basis'].transpose(1,0,2).reshape(17821,-1); rng=np.random.default_rng(0); R=rng.normal(0,1,(Eh.shape[1],24))/5; Db,Dh=Eb@R,Eh@R
mv=np.linalg.norm(Eh,axis=1); d,i=cKDTree(Db).query(Dh,k=2); print('descriptor match: exact fraction',((d[:,0]<1e-6)&(d[:,1]>1e-5)).mean(),'moving',(mv>1e-5).mean()); m=np.full(17821,-1); ok=(d[:,0]<1e-6)&(d[:,1]>1e-5); m[ok]=i[ok,0]
inv=np.full(37105,-1); inv[bi]=np.arange(len(bi)); bq=b['quads']; bq=inv[bq[(g['head'][bq]>.5).all(1)]]; hq=h['quads']
def edges(q):
    D={}
    for k,f in enumerate(q):
        for j in range(4): D[(f[j],f[(j+1)%4])]=(k,j)
    return D
Bd=edges(bq.tolist()); seen=np.zeros(len(hq),bool); Hd=edges(hq.tolist()); hl=hq.tolist(); bl=bq.tolist(); Q=collections.deque(); bad=0
for k,f in enumerate(hl):
    if (m[f]>=0).all() and (m[f[0]],m[f[1]]) in Bd: Q.append(k)
while Q:
    k=Q.popleft()
    if seen[k]: continue
    f=hl[k]; j=next((j for j in range(4) if m[f[j]]>=0 and m[f[(j+1)%4]]>=0 and (m[f[j]],m[f[(j+1)%4]]) in Bd),None)
    if j is None: continue
    seen[k]=True; kb,jb=Bd[(m[f[j]],m[f[(j+1)%4]])]; fb=bl[kb]
    for t in range(4):
        a,c=f[(j+t)%4],fb[(jb+t)%4]
        if m[a]<0: m[a]=c
        elif m[a]!=c: bad+=1
    for t in range(4):
        n=Hd.get((f[(t+1)%4],f[t]))
        if n and not seen[n[0]]: Q.append(n[0])
print('matched',(m>=0).sum(),'conflicts',bad,'quads',seen.mean(), 'unique',len(np.unique(m[m>=0])))
np.save('/tmp/claude-0/s/673020358756/scratchpad/assets/gnm/head_to_body.npy',np.where(m>=0,bi[np.maximum(m,0)],-1)); u=m>=0; D=b['template_vertex_positions'][bi[m[u]]]-h['template_vertex_positions'][u]; print('offset',D.mean(0).round(4),'std mm',(D.std(0)*1000).round(2),'max',(np.linalg.norm(D-D.mean(0),axis=1).max()*1000).round(1)); E=np.abs(b['expression_basis'][:,bi[m[u]]]-h['expression_basis'][:,u]).max()*1000; print('expression diff mm',E)
I=[k for k,n in enumerate(b['identity_names']) if str(n).startswith('face')]; print('face basis size',len(I))
