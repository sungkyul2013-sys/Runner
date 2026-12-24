import sys; sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
from faces import *
import closed as Cl
fr=list(f['frames']); q=b['quads'][b['tile']==1001]; FC=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; I0=np.zeros(3)
N0=M.verts(idm,ex[0]*0,I4,I0); L=np.nonzero((g['upper_lip']>.5)|(g['lower_lip']>.5))[0]; L=L[np.isin(L,sk)]; 
br=np.nonzero(((g['left_brow_region']>.5)|(g['right_brow_region']>.5)|(g['middle_brow_region']>.5)))[0]; ax=np.abs(N0[br,0]); inn=br[(ax>.007)&(ax<.017)]; out=br[(ax>.032)&(ax<.045)]; mid=br[(ax>.018)&(ax<.03)]
cl,cr=L[N0[L,0].argmin()],L[N0[L,0].argmax()]; ce=L[np.abs(N0[L,0])<.004]
def feat(V):
    d=(V-N0)*1000; ib=d[inn,1].mean(); ob=d[out,1].mean(); pinch=(-np.sign(N0[inn,0])*d[inn,0]).mean(); cor=(d[cl,1]+d[cr,1])/2-d[ce,1].mean(); wid=np.linalg.norm(V[cl]-V[cr])*1000-np.linalg.norm(N0[cl]-N0[cr])*1000; up=V[L][np.isin(L,np.nonzero(g['upper_lip']>.5)[0])&(np.abs(N0[L,0])<.004)][:,1].min(); lo=V[L][np.isin(L,np.nonzero(g['lower_lip']>.5)[0])&(np.abs(N0[L,0])<.004)][:,1].max(); return [ib,ob,ib-ob,pinch,cor,wid,(up-lo)*1000]
if __name__=='__main__':
    A=np.array([feat(M.verts(idm,e,I4,I0)) for e in ex[::4]]).repeat(4,0)[:len(ex)]; np.set_printoptions(precision=1,suppress=True); print('now north',A[fr.index(574)],'south',A[fr.index(156)]); print('range',A.min(0),A.max(0))
    sc=1.0*A[:,2]+.6*A[:,3]-1.2*A[:,4]-.35*np.abs(A[:,5])-.25*np.clip(A[:,6]-1,0,99); o=np.argsort(-sc); pick=[]
    for i in o:
        if all(abs(fr[i]-fr[j])>9 for j in pick): pick.append(i)
        if len(pick)==11: break
    T=[]
    for i in [fr.index(574)]+pick:
        Cl.E0=ex[i]*1.15; e=Cl.shut(Cl.E0); V=M.verts(idm,e,I4,I0); im=cv.shade(V,FC,np.tile([.35,.48,.70],(len(FC),1)),-18,0,W=330,H=380,c=tuple(V[sk].mean(0)+[0,.02,0]),span=.11); im=(np.clip(im,0,1)**(1/2.2)*255).astype(np.uint8); cv2.putText(im,f'{fr[i]}',(8,24),0,.7,(0,0,200),2); T.append(im); print(fr[i],A[i])
    cv2.imwrite(S+'renders/check/grief.jpg',np.vstack([np.hstack(T[k:k+6]) for k in (0,6)]),[1,92])
