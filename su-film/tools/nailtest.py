import sys; sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts'); from handtest import *
out=[]
for w in ('grip','open'):
    h=H.Hand(w); h.relief(); h.nails(); r=(np.abs(h.nuv[:,0])**4+np.abs(h.nuv[:,1]*2-1)**3.4)**.27; m=(r<1)&(h.nail>0); C=np.tile([.50,.56,.68],(len(h.F),1)); k=np.clip(.5+h.cav/.25,0,1)[h.F].mean(1)[:,None]; C=C*(.45+.75*k); C[m[h.F].all(1)]=[.35,.35,.95]; N=h.normals(h.smooth(h.V,12))
    for j in range(5): f=h.joints[j,0]-h.joints[j,1]; pad=H.nrm(np.cross(h.axes[j][2],H.nrm(f))); d=-pad; az=float(np.degrees(np.arctan2(d[0],-d[1])));  out.append((d,h,C,j))
I=[]
for d,h,C,j in out:
    Y=np.c_[h.V[:,0],h.V[:,2],-h.V[:,1]]; dy=np.array([d[0],d[2],-d[1]]); c=h.joints[j,0]*.6+h.joints[j,1]*.4; c=np.array([c[0],c[2],-c[1]]); az=float(np.degrees(np.arctan2(dy[0],dy[2]))); el=float(np.degrees(np.arcsin(np.clip(dy[1],-1,1)))); I.append((np.clip(cv.shade(Y,h.F,C,az,el,W=330,H=330,c=tuple(c),span=.05),0,1)**(1/2.2)*255).astype(np.uint8))
cv2.imwrite('/tmp/claude-0/s/673020358756/scratchpad/renders/check/nails.jpg',np.vstack([np.hstack(I[:5]),np.hstack(I[5:])]),[1,92])
