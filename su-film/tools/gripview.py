"""gripview.py out.jpg [json]   writing hand alone, every digit in its own colour, pencil as a rod"""
import sys, numpy as np, cv2, json, math; sys.path.insert(0,'/home/user/Runner/su-film/src')
import clothview as cv, scanhand as H
nrm=H.nrm; c=json.loads(sys.argv[2]) if len(sys.argv)>2 else {}
import types; sys.modules.setdefault('bpy',types.ModuleType('bpy'))
h=H.Hand(c.get('scan','grip')); base=c.get('base') or dict(thumb=[25,5,-16,-22],index=[42,-9,34,1],middle=[43,9,43,-3],ring=[54,4,62,22],little=[56,6,64,24]); P=h.pinch(base,fingers=tuple(c.get('fingers',['thumb','index','middle'])),gap=c.get('gap',.0068)) if c.get('pinch',1) else {k:list(map(float,v)) for k,v in base.items()}; T=None
import os; K='/tmp/claude-0/s/673020358756/scratchpad/work/tripod.json'
if T is None and c.get('tripod'):
    if os.path.exists(K) and not c.get('new'): z=json.load(open(K)); P,TC,Tu=z['P'],np.array(z['C']),np.array(z['u'])
    else: P,TC,Tu=h.tripod({k:base[k] for k in ('ring','little')}); json.dump(dict(P=P,C=TC.tolist(),u=Tu.tolist()),open(K,'w'))
    T=1; P={**P,**{k:list(map(float,base[k])) for k in ('ring','little')}}; P=h.tuck(P,TC,Tu,**({'want':c['want']} if 'want' in c else {})) if c.get('tuck') else P
X=h.pose(P); lat,fw,up=h.frame; W=h.joints[1,3]
pads=[h.pad(f,X)[0] for f in ('thumb','index','middle')]; C0=np.mean(pads,0); web=h.joints[1,3]+lat*.012+up*.004; ax=nrm(web-C0)
if T: C0,ax=TC,Tu
print('pads->web axis in hand frame (lat, fwd, palm):',np.round([ax@lat,ax@fw,ax@up],2)); t=np.linspace(0,2*np.pi,13)[:-1]; e1=nrm(np.cross(ax,fw)); e2=np.cross(ax,e1); L0,L1=-.030,.100; ring=lambda s,r:C0+ax*s+(np.cos(t)[:,None]*e1+np.sin(t)[:,None]*e2)*r; R=np.r_[ring(L0,.0003),ring(L0+.012,.0037),ring(L1,.0037)]; RF=[]; 
for k in range(2):
    for i in range(12): a,b=k*12+i,k*12+(i+1)%12; RF+=[[a,b,b+12],[a,b+12,a+12]]
col=np.array([[.25,.35,.95],[.3,.8,.35],[.95,.55,.2],[.3,.85,.95],[.85,.35,.85]]); K=np.tile([.45,.55,.70],(len(h.F),1)); own=h.own[h.F[:,0]]; D=h.D.min(0)[h.F[:,0]]; near=D<np.array([h.reach[j][1] for j in range(5)])[own]; K[near]=col[own[near]]
V=np.r_[X,R]; F=np.r_[h.F,np.array(RF)+len(X)]; K=np.r_[K,np.tile([.1,.35,.6],(len(RF),1))]; Q=(V-C0)@np.stack([lat,fw,up],1); Q=np.c_[Q[:,0],Q[:,1],Q[:,2]]          # x thumb side, y fingers, z out of the palm
I=[cv.shade(Q,F,K,az,el,W=520,H=520,c=(-.02,-.03,-.01),span=.20) for az,el in ((0,0),(180,0),(90,0),(-90,0),(40,-30),(0,-80))]; cv2.imwrite(sys.argv[1],(np.clip(np.vstack([np.hstack(I[:3]),np.hstack(I[3:])]),0,1)**(1/2.2)*255).astype(np.uint8),[1,91])
