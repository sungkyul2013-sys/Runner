"""Two soldiers in profile, heads bent over the letter between them -> mask png and the glowing paper sky"""
import sys, json, numpy as np, cv2; sys.path.insert(0,'/home/user/Runner/su-film/src'); import body, bpy
from body import rot, ex, ey, ez
S='/tmp/claude-0/s/673020358756/scratchpad/'; P=json.load(open(S+'paths.json')); p=body.Person(P['body'],P['h2b'],P['actors']+'/son/base.npz')
import soldiers
bpy.ops.wm.read_factory_settings(use_empty=True)
def tris(o, M=np.eye(4)): me=o.data; v=np.empty(len(me.vertices)*3); me.vertices.foreach_get('co',v); v=v.reshape(-1,3)@M[:3,:3].T+M[:3,3]; me.calc_loop_triangles(); t=np.empty(len(me.loop_triangles)*3,np.int32); me.loop_triangles.foreach_get('vertices',t); return v,t.reshape(-1,3)
parts,new,pm,st=soldiers.helmet(); L=[q for q in parts if not any(w in q[3] for w in ('patrone','bullet','ammo','strap'))]; b=max((q for q in parts if 'patrone' not in q[3] and 'band' not in q[3]),key=lambda q:q[2].prod()); sh=b[1]; k=.240/np.ptp(sh[:,0]); c0=np.array([(sh[:,0].max()+sh[:,0].min())/2,(sh[:,1].max()+sh[:,1].min())/2,sh[:,2].min()]); _,tt=tris(b[0]); STEEL=[((sh-c0)*k,tt)]; print('helmet',np.ptp(STEEL[0][0],axis=0).round(3))
CAP=[tris(o) for o in soldiers.field_cap(soldiers.cloth('x',(.2,.2,.1),None))]; print('cap',[np.ptp(v,axis=0).round(3) for v,_ in CAP])
def man(bow, nod, hat, lean=5, shrug=0):
    R={}; 
    for k,a in (('spine_1',lean),('spine_2',lean),('spine_3',lean),('neck',bow*.45),('head',bow*.55+nod)):
        if k in p.names: R[k]=rot(ex,a)
    G,o=p.fk(R,np.zeros(3)); V=p.verts(G,o); global POSE; POSE=(G,o); h=p.j('head'); return V,G[h],o[h]
W,HH=2400,1100; mask=np.zeros((HH,W),np.uint8)
def draw(V,F,cx,cy,sc,flip,out):
    x=V[:,2]*flip; y=V[:,1]; q=np.stack([cx+x*sc, cy-y*sc],-1); t=(q[F]*8).round().astype(np.int32)
    for f in t: cv2.fillConvexPoly(out,f,255,cv2.LINE_AA,3)
HB=np.load(P['actors']+'/son/base.npz')
def person(cx,cy,sc,flip,bow,nod,hat):
    global GG,OO
    m=np.zeros_like(mask); V,Gh,oh=man(bow,nod,hat); GG,OO=POSE; y0=oh[1]; oh0=oh[2]; V=V-[0,y0,oh[2]]; body_=np.zeros_like(mask); low0=(V[:,1]<-.10)&~p.isHead; V[:,2]=np.where(low0&(V[:,2]>-.02), -.02+(V[:,2]+.02)*.62, V[:,2]); col=np.zeros_like(mask); T=p.quads; hd=p.isHead[T].any(1); low=(V[T][:,:,1].mean(1)<-.045)&~hd; draw(V,T[low],cx,cy,sc,flip,body_); body_=cv2.dilate(body_,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(.055*sc)|1,)*2)); nk=(V[T][:,:,1].mean(1)<.012)&~low&~hd; draw(V,T[nk],cx,cy,sc,flip,m); cn=nk&(V[T][:,:,1].mean(1)<-.028); draw(V,T[cn],cx,cy,sc,flip,col); col=cv2.dilate(col,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(.034*sc)|1,int(.012*sc)|1))); m=np.maximum(np.maximum(m,body_),col)
    loc=lambda a: (np.array(a)@Gh.T)                       # head frame: z forward, y up
    from scipy.interpolate import splprep, splev
    def shape(q, smooth=True):
        q=np.array(q,float)
        if smooth: t,_=splprep(np.r_[q,q[:1]].T,s=0,per=True); q=np.stack(splev(np.linspace(0,1,160),t),-1)
        q3=np.c_[np.zeros(len(q)),q[:,1],q[:,0]]@Gh.T; pts=np.stack([cx+q3[:,2]*flip*sc, cy-q3[:,1]*sc],-1); cv2.fillPoly(m,[(pts*8).round().astype(np.int32)],255,cv2.LINE_AA,3)
    Vh=p.head(HB['V'].astype(float), GG, OO)-[0,y0,oh0]; draw(Vh,HB['quads'],cx,cy,sc,flip,m)       # his real head, eyes on the page
    parts=STEEL if hat=='steel' else CAP; at,pitch,sc_=((0,.074,.010),-2.,1.) if hat=='steel' else ((0,.110,.006),-8.,1.0); R=Gh@rot(ex,pitch)
    for v,t in parts: v=v.copy(); draw((np.stack([v[:,0],v[:,2],-v[:,1]],1)*sc_)@R.T+Gh@np.array(at),t,cx,cy,sc,flip,m)
    return m
sc=1950; A=person(500,600,sc,1,7,2,'cap'); B=person(1900,620,sc,-1,9,3,'steel'); mask=np.maximum(A,B); cv2.imwrite(S+'work/shadowmen.png',mask)
import props, sheet as Sh; sh=Sh.Sheet(S+'assets/paper/world',S+'assets/pulp'); out=props.veil_image(S+'work/veil.hdr',mask/255.,sh,glow=(.5,.60),spread=.26,blur=3.2); cv2.imwrite(S+'renders/check/veil.jpg',(np.clip(cv2.resize(out,None,fx=.5,fy=.5),0,1)**(1/2.2)*255)[...,::-1].astype(np.uint8))
