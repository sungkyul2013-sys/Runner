"""Two soldiers in profile, heads bent over the letter between them -> mask png and the glowing paper sky"""
import sys, json, numpy as np, cv2; sys.path.insert(0,'/home/user/Runner/su-film/src'); import body, bpy
from body import rot, ex, ey, ez
S='/tmp/claude-0/s/673020358756/scratchpad/'; P=json.load(open(S+'paths.json')); p=body.Person(P['body'],P['h2b'],P['actors']+'/son/base.npz')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=S+'assets/objaverse/04c818c79b6548e0aad6b41e34a6ada1.glb'); H=[]
for o in bpy.data.objects:
    if o.type=='MESH': v=np.empty(len(o.data.vertices)*3); o.data.vertices.foreach_get('co',v); v=v.reshape(-1,3); M=np.array(o.matrix_world); H.append(v@M[:3,:3].T+M[:3,3])
H=np.concatenate(H); print('helmet', H.min(0).round(2), H.max(0).round(2))
def man(bow, nod, hat, lean=5, shrug=0):
    R={}; 
    for k,a in (('spine_1',lean),('spine_2',lean),('spine_3',lean),('neck',bow*.45),('head',bow*.55+nod)):
        if k in p.names: R[k]=rot(ex,a)
    G,o=p.fk(R,np.zeros(3)); V=p.verts(G,o); h=p.j('head'); return V,G[h],o[h]
W,HH=2400,1100; mask=np.zeros((HH,W),np.uint8)
def draw(V,F,cx,cy,sc,flip,out):
    x=V[:,2]*flip; y=V[:,1]; q=np.stack([cx+x*sc, cy-y*sc],-1); t=(q[F]*8).round().astype(np.int32)
    for f in t: cv2.fillConvexPoly(out,f,255,cv2.LINE_AA,3)
def person(cx,cy,sc,flip,bow,nod,hat):
    m=np.zeros_like(mask); V,Gh,oh=man(bow,nod,hat); y0=oh[1]; V=V-[0,y0,oh[2]]; body_=np.zeros_like(mask); T=p.quads; low=(V[T][:,:,1].mean(1)<-.045); draw(V,T[low],cx,cy,sc,flip,body_); body_=cv2.dilate(body_,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(.055*sc)|1,)*2)); nk=(V[T][:,:,1].mean(1)<.012)&~low&(V[T][:,:,2].mean(1)<.045); draw(V,T[nk],cx,cy,sc,flip,m); m=np.maximum(m,body_)
    loc=lambda a: (np.array(a)@Gh.T)                       # head frame: z forward, y up
    from scipy.interpolate import splprep, splev
    def shape(q, smooth=True):
        q=np.array(q,float)
        if smooth: t,_=splprep(np.r_[q,q[:1]].T,s=0,per=True); q=np.stack(splev(np.linspace(0,1,160),t),-1)
        q3=np.c_[np.zeros(len(q)),q[:,1],q[:,0]]@Gh.T; pts=np.stack([cx+q3[:,2]*flip*sc, cy-q3[:,1]*sc],-1); cv2.fillPoly(m,[(pts*8).round().astype(np.int32)],255,cv2.LINE_AA,3)
    face=[(.040,.192),(.078,.172),(.099,.140),(.1045,.112),(.1035,.099),(.0975,.0885),(.1015,.077),(.1110,.0610),(.1205,.0500),(.1215,.0450),(.1145,.0400),(.1055,.0370),(.1062,.0310),(.1110,.0245),(.1098,.0195),(.1042,.0172),(.1072,.0125),(.1062,.0055),(.0985,-.0005),(.0965,-.0065),(.1005,-.0160),(.0985,-.0290),(.0870,-.0390),(.0620,-.0420),(.0400,-.0440),(.0280,-.0640),(-.0400,-.0800),(-.0780,-.0400),(-.0920,.0150),(-.1020,.0750),(-.0980,.1250),(-.0700,.1700),(-.0200,.1960)]
    q=np.array(face); t,_=splprep(np.r_[q,q[:1]].T,s=0,per=True,k=2); q=np.stack(splev(np.linspace(0,1,700),t),-1); shape(q,False)
    if hat=='steel': shape([(.158,.108),(.132,.140),(.124,.180),(.098,.222),(.050,.248),(-.005,.254),(-.062,.243),(-.112,.206),(-.136,.150),(-.150,.100),(-.160,.074),(-.120,.070),(-.040,.078),(.050,.090),(.120,.104)])
    else: shape([(.104,.120),(.116,.158),(.104,.196),(.060,.216),(.0,.226),(-.060,.212),(-.104,.184),(-.114,.140),(-.108,.096),(-.040,.094),(.040,.102)]); shape([(.098,.122),(.140,.112),(.168,.090),(.176,.076),(.168,.074),(.140,.086),(.100,.098)])
    return m
sc=1650; A=person(560,560,sc,1,13,3,'cap'); B=person(1860,590,sc,-1,17,4,'steel'); mask=np.maximum(A,B); cv2.imwrite(S+'work/shadowmen.png',mask)
import props, sheet as Sh; sh=Sh.Sheet(S+'assets/paper/world',S+'assets/pulp'); out=props.veil_image(S+'work/veil.hdr',mask/255.,sh,glow=(.5,.60),spread=.26,blur=6.5); cv2.imwrite(S+'renders/check/veil.jpg',(np.clip(cv2.resize(out,None,fx=.5,fy=.5),0,1)**(1/2.2)*255)[...,::-1].astype(np.uint8))
