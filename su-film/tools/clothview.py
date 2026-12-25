"""clothview.py coarse.pkl out.jpg  -- quick shaded pictures of the draped pair (plain clay look on purpose: only the folds matter here)"""
import sys, pickle, json, numpy as np, cv2, os
sys.path.insert(0,'/home/user/Runner/su-film/src')
def shade(P, F, C, az, el, W=520, H=640, c=(0,.62,0), span=1.45):
    """tiny software rasteriser with a sun and sky term; P metres y up"""
    a,e=np.radians(az),np.radians(el); d=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]); r=np.array([np.cos(a),0,-np.sin(a)]); u=np.cross(d,r); Q=P-np.array(c); x=Q@r; y=Q@u; z=Q@d; s=H/span; X=W/2+x*s; Y=H/2-y*s
    n=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); vn=np.stack([np.bincount(F.ravel(),np.repeat(n[:,k],3),minlength=len(P)) for k in range(3)],1); vn/=np.linalg.norm(vn,axis=1,keepdims=True)+1e-12
    from numba import njit
    return raster(X.astype(np.float64),Y.astype(np.float64),z.astype(np.float64),F.astype(np.int64),vn,C.astype(np.float64),d,r,u,W,H)
from numba import njit
@njit(cache=True,fastmath=True)
def raster(X,Y,Z,F,N,C,d,r,u,W,H):
    B=np.full((H,W),-1e9); I=np.full((H,W,3),.42); L=r*.55+u*.60+d*.35; L=L/np.sqrt((L*L).sum())
    for t in range(len(F)):
        a,b,c=F[t]; x0=max(int(min(X[a],X[b],X[c])),0); x1=min(int(max(X[a],X[b],X[c]))+1,W-1); y0=max(int(min(Y[a],Y[b],Y[c])),0); y1=min(int(max(Y[a],Y[b],Y[c]))+1,H-1); D=(X[b]-X[a])*(Y[c]-Y[a])-(X[c]-X[a])*(Y[b]-Y[a])
        if abs(D)<1e-9: continue
        for y in range(y0,y1+1):
            for x in range(x0,x1+1):
                w1=((x-X[a])*(Y[c]-Y[a])-(X[c]-X[a])*(y-Y[a]))/D; w2=((X[b]-X[a])*(y-Y[a])-(x-X[a])*(Y[b]-Y[a]))/D; w0=1-w1-w2
                if w0<0 or w1<0 or w2<0: continue
                z=Z[a]*w0+Z[b]*w1+Z[c]*w2
                if z>B[y,x]:
                    B[y,x]=z; n=N[a]*w0+N[b]*w1+N[c]*w2; n=n/(np.sqrt((n*n).sum())+1e-12)
                    if (n*d).sum()<0: n=-n
                    s=max(0.,(n*L).sum()); k=.22+.95*s+.18*(n*u).sum()
                    for q in range(3): I[y,x,q]=C[t,q]*k
    return I
def tri(q): return np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
if __name__=='__main__':
    import body
    Q=json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p=body.Person(Q['body'],Q['h2b'],f"{Q['actors']}/son/base.npz"); d=pickle.load(open(sys.argv[1],'rb')); T=np.diag([-1.,1,-1]); P,F,C=[],[],[]; at=0; bf=tri(p.quads)
    for k,who in enumerate(('south','north')):
        V=p.verts(d['seqG'][who][-1].astype(float),d['seqo'][who][-1].astype(float)) ; P.append(V); F.append(bf+at); C.append(np.tile([.35,.48,.70],(len(bf),1))); at+=len(V)
    n,m=d['n'],d['m']
    for X,G,cut in ((d['X'],d['T'],n),(d['Y'],d['J'],m)):
        for k,(t,cuv,pid,nm) in enumerate(G):
            x=X[:cut] if k==0 else X[cut:]; P.append(x); F.append(t+at); C.append(np.tile([.30,.45,.42] if k==0 else [.42,.58,.70],(len(t),1))); at+=len(x)
    P=np.concatenate(P); F=np.concatenate(F); C=np.concatenate(C); zc=(P[:,2].min()+P[:,2].max())/2
    L=[shade(P,F,C,az,el,c=(0,.55,zc),span=1.40) for az,el in ((60,12),(-60,12),(120,12),(-120,12),(90,8),(-90,8))]
    I=np.vstack([np.hstack(L[:3]),np.hstack(L[3:])]); cv2.imwrite(sys.argv[2],(np.clip(I,0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
