import sys; sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts'); sys.path.insert(0,'/home/user/Runner/su-film/src')
import numpy as np, cv2, json, body, uniform2 as U, clothview as cv
S='/tmp/claude-0/s/673020358756/scratchpad'; Q=json.load(open(S+'/paths.json')); p=body.Person(Q['body'],Q['h2b'],f"{Q['actors']}/son/base.npz"); L=[]
for w in ('south','north'):
    g=U.jacket(w,.0115); (e,l),(h,lh)=g.rest(); d=np.linalg.norm(g.X0[e[:,0]]-g.X0[e[:,1]],axis=1); k=g.names.index('collar'); cv_=np.zeros(g.n,bool); cv_[np.unique(g.T[g.pid==k])]=True; q=cv_[e].all(1); print(w,g.n,'collar start stretch',np.percentile((d/l)[q],[1,50,99]).round(2),'all',np.percentile(d/l,[1,50,99]).round(2),'neck',round(g.edge_len['back','neck']+2*g.edge_len['frontL','neck'],3))
    P=np.r_[p.V,g.X0]; F=np.r_[cv.tri(p.quads),g.T+len(p.V)]; C=np.r_[np.tile([.35,.48,.70],(2*len(p.quads),1)),np.tile([.42,.58,.70],(len(g.T),1))]; L.append(np.hstack([cv.shade(P,F,C,az,el,W=420,H=420,c=(0,1.36,0),span=.62) for az,el in ((0,5),(180,15),(70,20))]))
I=np.vstack(L); cv2.imwrite(S+'/renders/check/z3.jpg',(np.clip(I,0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
