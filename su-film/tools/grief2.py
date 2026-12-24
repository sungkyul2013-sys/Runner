"""The teacher's face while the boy cannot see it: grief held back. Mouth from the recorded performance, brows solved inside the model's own expression space."""
import sys; sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
from faces import *
import closed as Cl
fr=list(f['frames']); q=b['quads'][b['tile']==1001]; FC=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; I0=np.zeros(3); nm=[str(n) for n in np.load(P['gnm'],allow_pickle=True)['expression_names']]; lowx=np.array([i for i,n in enumerate(nm) if n.startswith('lower_face')]); eyex=np.array([i for i,n in enumerate(nm) if 'eye_region' in n])
N0=M.verts(idm,ex[0]*0,I4,I0); _E=M.E.reshape(len(M.E),-1); fast=lambda e: N0+(e@_E).reshape(-1,3); _t=ex[3]*1.; print('linear?', np.abs(fast(_t)-M.verts(idm,_t,I4,I0)).max());  L=np.nonzero((g['upper_lip']>.5)|(g['lower_lip']>.5))[0]; L=L[np.isin(L,sk)]; UL,LL=(np.nonzero((g[k]>.5))[0] for k in ('upper_lip','lower_lip')); UL,LL=UL[np.isin(UL,sk)],LL[np.isin(LL,sk)]
br=np.nonzero(((g['left_brow_region']>.5)|(g['right_brow_region']>.5)|(g['middle_brow_region']>.5)))[0]; br=br[np.isin(br,sk)]; ax=np.abs(N0[br,0]); inn=br[(ax>.008)&(ax<.018)]; mid=br[(ax>.020)&(ax<.030)]; out=br[(ax>.034)&(ax<.046)]; glab=br[ax<.005]
def solve(e,idx,rows,lam):
    """rows: list of (vertices, target displacement in metres from neutral, weight xyz)"""
    B=M.E[idx]; V=fast(e); J=[];y=[]
    for k,t,w in rows: w=np.asarray(w,float)/math.sqrt(len(k)); J.append((B[:,k]*w).reshape(len(B),-1)); y.append(((N0[k]+t-V[k])*w).ravel())
    J=np.concatenate(J,1).T; y=np.concatenate(y); x=np.linalg.solve(J.T@J+lam**2*np.eye(J.shape[1]),J.T@y); e=e.copy(); e[idx]+=x; return e
import math
def lids(e,brow,squeeze=.0014,lam=.00030,it=7):
    """Close the eyes and hold the brows where they should be, in one solution."""
    base=M.verts(idm,ex[0]*0,I4,I0)
    for _ in range(it):
        for sd in eyes:
            V=fast(e); k,up,lo=Cl.RIM[sd]; o=np.argsort(V[lo][:,0]); yl=np.interp(V[up][:,0],V[lo][o,0],V[lo][o,1]); zl=np.interp(V[up][:,0],V[lo][o,0],V[lo][o,2]); tu=V[up]-N0[up]+np.stack([0*yl,yl+.00025-V[up][:,1],zl+.0004-V[up][:,2]],1); tl=np.tile([0,squeeze,0.],(len(lo),1)); side=np.sign(Cl.eyes[sd][0][0]); w=3.
            rows=[(up,tu,(.5*w*2.2,1*w*2.2,.8*w*2.2)),(lo,tl,(.6*w,.8*w,.6*w))]+[(k_[np.sign(N0[k_,0])==side],t_[np.sign(N0[k_,0])==side],w_) for k_,t_,w_ in brow]; e=solve(e,Cl.EC[sd],rows,lam)
    return e
def grief(a,c,frame=42,gm=1.05,lam=.00016,squeeze=.0014):
    """a: how far the inner ends of the brows rise (m); c: extra pull at the corners of the mouth."""
    e=ex[fr.index(265)].copy(); e[lowx]=ex[fr.index(frame)][lowx]*gm; sg=np.sign(N0[:,0])
    t=lambda k,dy,dx,dz: np.stack([-sg[k]*dx,np.full(len(k),dy),np.full(len(k),dz)],1); brow=[(inn,t(inn,a,a*.60,.0006),(1.2,1.2,.5)),(glab,t(glab,a*.40,0,.0010),(1,.8,.6)),(mid,t(mid,a*.30,a*.38,0),(1.,1.1,.4)),(out,t(out,-a*.32,a*.1,0),(1.,1.1,.4))]
    V=fast(e); lo=np.nonzero(g['chin_region']>.5)[0]; lo=lo[np.isin(lo,sk)&(np.abs(N0[lo,0])<.014)]; cl,cr=N0[L,0].argmin(),N0[L,0].argmax(); C=np.r_[L[np.linalg.norm(N0[L]-N0[L[cl]],axis=1)<.0045],L[np.linalg.norm(N0[L]-N0[L[cr]],axis=1)<.0045]]
    e=solve(e,lowx,[(C,V[C]-N0[C]+np.stack([sg[C]*c*.55,np.full(len(C),-c),np.zeros(len(C))],1),(1,1.2,.6)),(lo,V[lo]-N0[lo]+[0,c*.55,c*.45],(1,1,1)),(UL[np.abs(N0[UL,0])<.008],(V-N0)[UL[np.abs(N0[UL,0])<.008]]+[0,c*.25,0],(1,1,1)),(LL[np.abs(N0[LL,0])<.008],(V-N0)[LL[np.abs(N0[LL,0])<.008]]+[0,c*.42,0],(1,1,1))],lam)
    return lids(e,brow,squeeze)
def gaps(V): return [float(np.abs(np.interp(V[Cl.RIM[s][1]][:,0],*V[Cl.RIM[s][2]][np.argsort(V[Cl.RIM[s][2]][:,0])][:,:2].T)-V[Cl.RIM[s][1]][:,1]).max()*1000) for s in eyes]
def feat(V): d=(V-N0)*1000; sg=np.sign(N0[:,0]); return dict(inner=d[inn,1].mean().round(1),outer=d[out,1].mean().round(1),pinch=(-sg[inn]*d[inn,0]).mean().round(1))
if __name__=='__main__':
    T=[]; keep={}
    for name,a,c in (('now',None,0),('soft',.0026,.0014),('mid',.0038,.0022),('strong',.0050,.0030)):
        e=ex[fr.index(574)]*1.15 if a is None else grief(a,c); V=fast(e); keep[name]=np.load(S+"work/uni2/faces.npz")["north"].astype(float) if a is None else V; V=keep[name]; print(name,'lid gap',np.round(gaps(V),2),{k:float(v) for k,v in feat(V).items()},'size',round(float(np.linalg.norm(e[eyex])),1),round(float(np.linalg.norm(e[lowx])),1),'largest',round(float(np.abs(e).max()),1)); T.append([cv.shade(V,FC,np.tile([.35,.48,.70],(len(FC),1)),av,el,W=430,H=470,c=tuple(V[sk].mean(0)+[0,.015,0]),span=.155) for av,el in ((0,0),(-38,4))])
    im=np.vstack([np.hstack([t[k] for t in T]) for k in (0,1)]); cv2.imwrite(S+'renders/check/grief2.jpg',(np.clip(im,0,1)**(1/2.2)*255).astype(np.uint8),[1,92]); np.savez(S+'work/uni2/grief.npz',**keep)
