import sys, numpy as np, numba as nb, collections
sys.path.insert(0,'/home/user/Runner/orbit/tools')
from roads_pack import half
Z=np.load(sys.argv[1]); co,off,vid,h,g,A=Z['co'],Z['off'],Z['vid'],Z['h'].astype(float),Z['g'],Z['A']; ne=len(A); ix=np.repeat(np.arange(ne),np.diff(off)); s=np.nonzero(ix[1:]==ix[:-1])[0]; se=ix[s]; P,Q=co[s],co[s+1]; f=A[se,3]
@nb.njit(cache=True)
def cross(P,Q,a_,b_,sel,cell,x0,z0,nx,nz):
    cnt=np.zeros(nx*nz+1,np.int64); ns=len(P)
    def rng(k):
        return max(int((min(P[k,0],Q[k,0])-x0)/cell),0),min(int((max(P[k,0],Q[k,0])-x0)/cell),nx-1),max(int((min(P[k,1],Q[k,1])-z0)/cell),0),min(int((max(P[k,1],Q[k,1])-z0)/cell),nz-1)
    for k in range(ns):
        if not sel[k]: continue
        a,b,c,d=rng(k)
        for j in range(c,d+1):
            for i in range(a,b+1): cnt[j*nx+i+1]+=1
    cnt=np.cumsum(cnt); fill=cnt[:-1].copy(); items=np.empty(cnt[-1],np.int32)
    for k in range(ns):
        if not sel[k]: continue
        a,b,c,d=rng(k)
        for j in range(c,d+1):
            for i in range(a,b+1): items[fill[j*nx+i]]=k; fill[j*nx+i]+=1
    out=[]
    for g in range(nx*nz):
        for z in range(cnt[g],cnt[g+1]):
            k=items[z]; p=P[k]; r=Q[k]-p
            for y in range(z+1,cnt[g+1]):
                o=items[y]
                if a_[o]==a_[k] or a_[o]==b_[k] or b_[o]==a_[k] or b_[o]==b_[k]: continue
                q=P[o]; w=Q[o]-q; den=r[0]*w[1]-r[1]*w[0]
                if abs(den)<1e-9: continue
                v=q-p; t=(v[0]*w[1]-v[1]*w[0])/den; e=(v[0]*r[1]-v[1]*r[0])/den
                if t<0 or t>1 or e<0 or e>1: continue
                if int((p[1]+r[1]*t-z0)/cell)*nx+int((p[0]+r[0]*t-x0)/cell)!=g: continue
                out.append((float(k),t,float(o),e))
    return out
x0,z0=co.min(0)-10; nx,nz=((co.max(0)-co.min(0)+20)/48).astype(int)+1
R=np.array(cross(P,Q,vid[s],vid[s+1],f==0,48.,x0,z0,nx,nz)); k,t,o,e=R[:,0].astype(int),R[:,1],R[:,2].astype(int),R[:,3]
hk=h[s[k]]*(1-t)+h[s[k]+1]*t; ho=h[s[o]]*(1-e)+h[s[o]+1]*e; dy=np.abs(hk-ho); xy=P[k]+(Q[k]-P[k])*t[:,None]; ck,cos_=A[se[k],0],A[se[o],0]
print('ground x ground crossings without a junction',len(R)); print('dy pct',np.round(np.percentile(dy,[10,25,50,75,90,95,99,100]),2))
lo=np.minimum(ck,cos_); hi=np.maximum(ck,cos_)
for a,b in ((0,.12),(.12,.3),(.3,.6),(.6,1.2),(1.2,2.2),(2.2,3.2),(3.2,4.2),(4.2,6),(6,99)):
    m=(dy>=a)&(dy<b); print(f'dy {a}-{b}: {int(m.sum())}', collections.Counter(zip(lo[m].tolist(),hi[m].tolist())).most_common(8))
low=np.where(hk<ho,ck,cos_); m=dy>.3; print('the lower one is the smaller road:',int((low[m]==hi[m]).sum()),'of',int(m.sum()))
np.save(sys.argv[2],np.column_stack([se[k],se[o],hk,ho,xy,s[k],t,s[o],e]))
