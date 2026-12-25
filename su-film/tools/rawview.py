"""rawview.py out.jpg size cols key:az,el[,zoom[,cx,cy]] ...   shaded views of work/raw_<key>.npz (z up; az 0 looks along +y from -y)"""
import sys, numpy as np, cv2
sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts'); import clothview as cv
S='/tmp/claude-0/s/673020358756/scratchpad/'; out,W,cols=sys.argv[1],int(sys.argv[2]),int(sys.argv[3]); I=[]; M={}
def load(k):
    if k in M: return M[k]
    z=np.load(S+f'work/raw_{k}.npz'); V,F=z['V'].astype(float),z['F']; q=np.round(V/np.ptp(V,axis=0).max()*4e5).astype(np.int64); _,i,inv=np.unique(q,axis=0,return_index=True,return_inverse=True); V=V[i]; F=inv.ravel()[F]; g=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); F=F[g]; K=z['K'][g]; Y=np.c_[V[:,0],V[:,2],-V[:,1]]; pal=np.array([[.50,.56,.68],[.45,.62,.50],[.60,.50,.66],[.42,.60,.66],[.66,.60,.42],[.5,.5,.5]]); M[k]=(Y,F,pal[K%6]); return M[k]
for a in sys.argv[4:]:
    k,v=a.split(':'); v=list(map(float,v.split(','))); P,F,C=load(k); c=(P.min(0)+P.max(0))/2; s=np.linalg.norm(np.ptp(P,axis=0))*.86; z=v[2] if len(v)>2 else 1.
    if len(v)>4:
        A,e=np.radians(v[0]),np.radians(v[1]); d=np.array([np.sin(A)*np.cos(e),np.sin(e),np.cos(A)*np.cos(e)]); r=np.array([np.cos(A),0,-np.sin(A)]); u=np.cross(d,r); c=c+r*v[3]*s+u*v[4]*s
    i=(np.clip(cv.shade(P,F,C,v[0],v[1],W=W,H=W,c=tuple(c),span=s/z),0,1)**(1/2.2)*255).astype(np.uint8); cv2.putText(i,a,(6,20),0,.5,(0,0,255),1,cv2.LINE_AA); I.append(i)
while len(I)%cols: I.append(np.zeros_like(I[0]))
cv2.imwrite(out,np.vstack([np.hstack(I[j:j+cols]) for j in range(0,len(I),cols)]),[1,92])
