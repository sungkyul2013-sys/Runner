"""readers.py   two real soldiers in profile, heads bent over the letter between them -> work/readers.png (white = body)"""
import sys, json, numpy as np, cv2; sys.path.insert(0,'/home/user/Runner/su-film/src'); import bpy, body, headmesh as hm
from body import rot, ex, ey, ez
S='/tmp/claude-0/s/673020358756/scratchpad/'; P=json.load(open(S+'paths.json')); p=body.Person(P['body'],P['h2b'],P['actors']+'/son/base.npz'); b=np.load(P['actors']+'/son/base.npz',allow_pickle=True); FC=np.load(S+'work/uni2/faces.npz')
import soldiers, subdiv
bpy.ops.wm.read_factory_settings(use_empty=True)
def tris(o): me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); return v.reshape(-1,3),t.reshape(-1,3)
parts,new,pm,st=soldiers.helmet(); q=max((q for q in parts if 'patrone' not in q[3] and 'band' not in q[3]),key=lambda q:q[2].prod()); sh=q[1]; k=.242/np.ptp(sh[:,0]); c0=np.array([(sh[:,0].max()+sh[:,0].min())/2,(sh[:,1].max()+sh[:,1].min())/2,sh[:,2].min()]); hv=(sh-c0)*k; ht=tris(q[0])[1]; print('helmet',np.ptp(hv,axis=0).round(3), 'names',[x for x in p.names if 'shoulder' in x or 'arm' in x or 'elbow' in x][:8])
cz=dict(np.load(S+'work/uni2/cap3.npz',allow_pickle=True)); M=rot(ex,-9.); pv=np.array([0,cz['ring'][:,1].mean(),-.060]); cz['X']=(cz['X']-pv)@M.T+pv; cz['ring']=(cz['ring']-pv)@M.T+pv; cz['n']=M@cz['n']; zr=cz['ring'][:,2].max(); q_=cz['X'][:,2]; cz['X'][:,2]=np.where(q_>zr-.004,zr-.004+(q_-zr+.004)*.22,q_); ry=cz['ring'][:,1].mean(); f_=np.clip((cz['X'][:,2]+.035)/(zr+.035),0,1)**1.2; hgt=cz['X'][:,1]-ry; cz['X'][:,1]=np.where(hgt>0,ry+hgt*(1-.42*f_),cz['X'][:,1]); cz['X'][:,2]-=np.clip(hgt,0,1)*.45*f_
W,H=2400,1000; out=np.zeros((H,W),np.uint8)
def draw(V,F,cx,cy,sc,flip,I):
    t=(np.stack([cx+V[:,2]*flip*sc, cy-V[:,1]*sc],-1)[F]*16).round().astype(np.int32)
    for f in t: cv2.fillConvexPoly(I,f,255,cv2.LINE_AA,4)
def one(cx,cy,sc,flip,lean,bow,nod,hat,who):
    global out
    R={'spine_1':rot(ex,lean),'spine_2':rot(ex,lean),'spine_3':rot(ex,lean),'neck':rot(ex,bow*.45),'head':rot(ex,bow*.55+nod)}
    for sd,g in (('left',1),('right',-1)):
        for n,m in ((sd+'_arm',rot(ez,-74.*g)),(sd+'_elbow',rot(ex,-70.))):
            if n in p.names: R[n]=m
    G,o=p.fk(R,np.zeros(3)); V=p.verts(G,o); N=hm.normals(V,p.quads); h=p.j('head'); A,a=G[h],o[h]; base=V-a; Y=V[:,1]; hd=p.isHead; nj=p.J[p.j('neck')][1]; cloth=(~hd)&(p.V[:,1]<nj+.035); wid=.016+.014*np.clip((nj-p.V[:,1])/.25,0,1); X=V.copy(); X[cloth]+=N[cloth]*wid[cloth][:,None]; X=X-a; T=p.quads; m=np.zeros_like(out); arm=np.array(['arm' in n or 'elbow' in n or 'hand' in n or 'wrist' in n for n in p.names])[p.w.argmax(0)]
    draw(X,T[~hd[T].any(1)&~arm[T].any(1)],cx,cy,sc,flip,m); kk=int(.30*sc)|1; pad=np.zeros((H+2*kk,W+2*kk),np.uint8); pad[kk:-kk,kk:-kk]=m; pad[H+kk-1:]=pad[H+kk-1]; lo_=int(cy-(-.075)*sc)+kk; q=pad.copy(); q[:lo_]=0; q=cv2.morphologyEx(q,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(kk//2|1,kk))); m=np.maximum(m,q[kk:-kk,kk:-kk]); draw(X,T[arm[T].any(1)&(p.V[T][:,:,1].mean(1)>1.20)],cx,cy,sc,flip,m)
    # a stand-up collar behind the neck
    ck=np.nonzero(cloth&(p.V[:,1]>nj+.005)&(np.abs(p.V[:,0])<.085))[0]; print(who,'neck joint',round(float(nj),3),'collar points',len(ck)); up=np.r_[X[ck]+[0,.0,0],X[ck]+[0,.032,-.004]]; hp=(np.stack([cx+up[:,2]*flip*sc,cy-up[:,1]*sc],-1)*16).round().astype(np.int32); from scipy.spatial import ConvexHull; hull=hp[ConvexHull(hp).vertices].reshape(-1,1,2) if len(hp)>8 else hp.reshape(-1,1,2); len(hp)>8 and cv2.fillPoly(m,[hull],255,cv2.LINE_AA,4)
    draw(p.head(FC[who].astype(float),G,o)-a,b['quads'],cx,cy,sc,flip,m); draw(X,T[hd[T].any(1)],cx,cy,sc,flip,m) if False else None
    if hat=='cap':
        Q=cz['X']@A.T; draw(Q,cz['T'].astype(int),cx,cy,sc,flip,m); Rg,n=cz['ring'],cz['n']; an=np.arctan2(Rg[:,0],Rg[:,2]); g=np.abs(an)<1.05; Rg,an=Rg[g],an[g]; u=np.linspace(0,1,16); f=np.stack([np.sin(an)*.75,0*an,np.cos(an)],1); f/=np.linalg.norm(f,axis=1,keepdims=True); w=.068*np.clip(np.cos(an/1.05*np.pi/2),0,1)**.55; B=Rg[None]+(f[None]*u[:,None,None]-n[None,None]*(.30*u**1.4+.10*u)[:,None,None])*w[None,:,None]-n*.001; i=np.arange(B.shape[0]*B.shape[1]).reshape(B.shape[:2]); F=np.stack([i[:-1,:-1],i[:-1,1:],i[1:,1:],i[1:,:-1]],-1).reshape(-1,4); draw(B.reshape(-1,3)@A.T,F,cx,cy,sc,flip,m)
    else: Hm=np.stack([hv[:,0],hv[:,2],-hv[:,1]],1); Hm=Hm@rot(ex,-4.).T+[0,.094,.006]; draw(Hm@A.T,ht,cx,cy,sc,flip,m)
    out=np.maximum(out,m)
one(660,400,1500,1,5,17,9,'cap','north'); one(1740,430,1460,-1,6,20,10,'helmet','south')
cv2.imwrite(S+'work/readers.png',out); cv2.imwrite(S+'renders/check/readers.jpg',cv2.resize(255-out,(1200,500),interpolation=cv2.INTER_AREA)); print(out.mean())
