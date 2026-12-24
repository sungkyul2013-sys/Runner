"""closetest.py out.jpg   letter + two hands + sleeves seen by the software viewer"""
import sys, numpy as np, cv2, json, math; sys.path.insert(0,'/home/user/Runner/su-film/src'); sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
import clothview as cv, closeup as C, sheet as S, scanhand as H
R=C.R0; C.true_size(); sh=S.Sheet(R+'/assets/paper/world', R+'/assets/pulp', crumple=.6)
def pm(center,tau,yaw=0,roll=0):
    t,y,r=map(math.radians,(tau,yaw,roll)); X=np.array([math.cos(r),0,0])+0; Rt=np.array([[1,0,0],[0,math.cos(t),-math.sin(t)],[0,math.sin(t),math.cos(t)]]); Rz=np.array([[math.cos(y),-math.sin(y),0],[math.sin(y),math.cos(y),0],[0,0,1]]); Rr=np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]]); A=np.eye(4); A[:3,:3]=Rz@Rt@Rr; pc=C.Page(sh,np.eye(4)); c=np.array([(pc.x0+pc.x1)/2,(pc.y0+pc.y1)/2,0]); A[:3,3]=np.array(center)-A[:3,:3]@c; return A
pg=C.Page(sh, pm((0,0,1.),58)); step=.0016; xs,ys=np.arange(pg.x0,pg.x1,step),np.arange(pg.y0,pg.y1,step); X,Y=np.meshgrid(xs,ys); z=sh.hill(X,Y); P=np.stack(pg(X,Y,z),-1).reshape(-1,3).astype(float); ny,nx=X.shape; i=np.arange(nx*ny).reshape(ny,nx); F=np.r_[np.c_[i[:-1,:-1].ravel(),i[:-1,1:].ravel(),i[1:,1:].ravel()],np.c_[i[:-1,:-1].ravel(),i[1:,1:].ravel(),i[1:,:-1].ravel()]]; ink=sh.ink(X,Y).ravel()[F].mean(1); CP=np.where(ink[:,None]>-.15,[[.10,.08,.08]],[[.62,.74,.80]])
def paper_d(Q):
    # signed distance to the bent sheet (front = positive) and its normal
    from scipy.spatial import cKDTree
    t=cKDTree(P); d,j=t.query(Q); N=np.zeros_like(P); f=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); [np.add.at(N,F[:,k],f) for k in range(3)]; N=H.nrm(N); n=N[j]; h=((Q-P[j])*n).sum(1); lat=np.linalg.norm(Q-P[j]-h[:,None]*n,axis=1); h=np.where(lat<.0022,h,9.); return h,n
Pd=[P];Fd=[F];Cd=[CP];n=len(P); poses={}
for right in (False,True):
    h=C.Held('grip',right=right,name='R' if right else 'L',base=dict(middle=[-6,0,-4,0],ring=[-16,0,-16,-8],little=[-22,0,-18,-12])); x=pg.x1-.015 if right else pg.x0+.015; y=pg.y0+(.070 if right else .060); p,B=pg.at(x,y); a=math.radians(155 if right else 25); d=B[:,0]*math.cos(a)+B[:,1]*math.sin(a); h.put(p,B[:,2],d,tilt=float(sys.argv[2]) if len(sys.argv)>2 else 0.,swing=float(sys.argv[3]) if len(sys.argv)>3 else 0.); q,_=paper_d(h.W); ow=h.h.own; print(h.name,'fingers in front of the page: ',[int(((ow==j)&(q<9)&(q>.0006)).sum()) for j in range(1,5)],'thumb behind',int(((ow==0)&(q<9)&(q<-.0006)).sum())); h.press(paper_d); Pd.append(h.W);Fd.append(h.F+n);Cd.append(np.tile([.42,.52,.70],(len(h.F),1)));n+=len(h.W); s=C.sleeve(h,side='left'); Pd.append(s[0]);Fd.append(s[1]+n);Cd.append(np.tile([.42,.58,.66],(len(s[1]),1)));n+=len(s[0])
V=np.vstack(Pd);F=np.vstack(Fd);K=np.vstack(Cd).astype(float); V=np.c_[V[:,0],V[:,2],-V[:,1]]; I=[cv.shade(V,F,K,az,el,W=560,H=560,c=(0,.97,0),span=.42) for az,el in ((0,25),(0,58),(-30,-15),(180,10),(20,75),(90,0))]
cv2.imwrite(sys.argv[1],(np.clip(np.vstack([np.hstack(I[:3]),np.hstack(I[3:])]),0,1)**(1/2.2)*255).astype(np.uint8),[1,91])
