"""manflat.py out.jpg cols size take:frame,az,el[,span] ...   the cloaked man without Blender: cloak, tunic, scarf, body (work/man4)"""
import sys, os, json, numpy as np, cv2
sys.path.insert(0,'/home/user/Runner/su-film/src'); sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
import clothview as cv, inkman, tunic, scarf
DIR=os.environ.get('DIR','work/man4'); R='/tmp/claude-0/s/673020358756/scratchpad/'; m=inkman.Man(R+'paths.json'); p=m.p; tn=tunic.Tunic(p); sc=scarf.Scarf(p,R+'actors/son/base.npz'); sq=cv.tri(sc.quads); D={}
bq=p.quads; bt=cv.tri(bq[~p.isHead[bq].any(1)])
def load(k):
    q=lambda e,n:(np.load(f'{R}{DIR}/{k}_{e}.npz')['X'] if os.path.exists(f'{R}{DIR}/{k}_{e}.npz') and e not in os.environ.get('SKIP','') else np.zeros((999,n,3))+np.load(f'{R}{DIR}/{k}.npz')['o'][0][0])
    if k not in D: D[k]=(np.load(f'{R}{DIR}/{k}.npz'),q('tunic',len(tn.P)),q('scarf',int(sq.max())+1))
    return D[k]
out,cols,W=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); I=[]
for a in sys.argv[4:]:
    k,v=a.split(':'); v=v.split(','); f=int(v[0]); az,el=float(v[1]),float(v[2]); span=float(v[3]) if len(v)>3 else 2.25; z,t,s=load(k); X,G,o=z['X'][f].astype(float),z['G'][f].astype(float),z['o'][f].astype(float)
    try: B=p.skin(p.V0 if hasattr(p,'V0') else p.V,p.w,G,o)
    except Exception as e: B=None
    P=[X,t[f].astype(float),s[f].astype(float)]; F=[m.T,tn.T,sq]; C=[(.36,.35,.34),(.46,.50,.56),(.45,.62,.70)]
    if B is not None: P.append(B); F.append(bt); C.append((.35,.48,.70))
    n=0; FF=[]; CC=[]
    for a_,b_,c_ in zip(P,F,C): FF.append(np.asarray(b_)+n); CC.append(np.tile(c_,(len(b_),1))); n+=len(a_)
    A=np.vstack(P); lo=A[:,1].min(); c=(o[0][0],lo+.92,o[0][2]); H=int(W*1.18); im=cv.shade(A,np.vstack(FF),np.vstack(CC).astype(float),az,el,W=W,H=H,c=c,span=span); im=(np.clip(im,0,1)**(1/2.2)*255).astype(np.uint8); cv2.putText(im,a,(6,16),0,.42,(0,0,200),1,cv2.LINE_AA); I.append(im)
while len(I)%cols: I.append(np.zeros_like(I[0]))
cv2.imwrite(out,np.vstack([np.hstack(I[j:j+cols]) for j in range(0,len(I),cols)]),[1,90]); print(len(I))
