"""strapview.py dressed.npz out.jpg   the boy's jacket and braces from behind, the other man's hands on them, in clay"""
import sys, json, types, numpy as np, cv2; a=sys.argv; sys.argv=['x']; S='/tmp/claude-0/s/673020358756/scratchpad/'; sys.path.insert(0,S+'scripts'); sys.path.insert(0,'/home/user/Runner/su-film/src')
import clothview as cv, stitch, body, kit
P=json.load(open(S+'paths.json')); p=body.Person(P['body'],P['h2b'],P['actors']+'/son/base.npz'); d=np.load(a[1]); T,uv,pid,X,nm=(d['south_jacket_'+k] for k in ('T','uv','pid','X','names')); s=types.SimpleNamespace(p=p,d=d,who='south',south=True,flat=dict(jacket=stitch.Flat(T.astype(np.int64),uv.astype(float),pid.astype(int),nm,X))); H=kit.hands_of(s); J=X.astype(float); q=p.quads; FB=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
V=[J,d['north_jacket_X'].astype(float),d['north_V'].astype(float),d['south_V'].astype(float)]; F=[T.astype(int),d['north_jacket_T'].astype(int),FB,FB]; C=[(.13,.22,.19),(.30,.47,.60),(.36,.48,.68),(.40,.52,.72)]; from scipy.spatial import cKDTree
for sg in (1,-1):
    Q,N=kit.brace_path(s,sg,J,H); t=kit.nrm(np.gradient(Q,axis=0)); B=np.cross(N,t); n=len(Q); W=np.r_[Q-B*.018+N*.0013,Q+B*.018+N*.0013]; i=np.arange(n-1); f=np.r_[np.c_[i,i+1,i+n],np.c_[i+1,i+n+1,i+n]]; V.append(W); F.append(f); C.append((.25,.25,.75) if sg>0 else (.2,.6,.8)); l=np.linalg.norm(np.diff(Q,axis=0),axis=1); r,_=cKDTree(J).query(Q); k=np.abs(np.gradient(kit.nrm(np.gradient(Q,axis=0)),axis=0)); print('strap',sg,'length',l.sum().round(3),'step',l.min().round(4),l.max().round(4),'nearest cloth mm 50/95/max',(np.percentile(r,[50,95,100])*1000).round(1))
o=0; FF=[]
for v,f in zip(V,F): FF.append(f+o); o+=len(v)
VV=np.concatenate(V); CC=np.concatenate([np.tile(c,(len(f),1)) for c,f in zip(C,F)]).astype(float); I=[cv.shade(VV,np.concatenate(FF),CC,az,el,W=820,H=900,c=(.06,1.24,-.3),span=.62) for az,el in ((180,2),(200,20))]; cv2.imwrite(a[2],(np.clip(np.hstack(I),0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
