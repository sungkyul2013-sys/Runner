import sys,json,numpy as np,cv2; sys.path.insert(0,'/home/user/Runner/su-film/src'); import perf_fit as pf, os
S='/tmp/claude-0/s/673020358756/scratchpad'; fit,out=sys.argv[1:3]; fr=[int(x) for x in sys.argv[3].split(',')]
d=np.load(S+'/assets/gnm/raw/gnm_head.npz',allow_pickle=True); idx=np.array(json.load(open(S+'/assets/gnm/raw/glr/metadata.json'))['signatures'][0]['tasks'][0]['landmarks']['landmark_indices'])
g=dict(zip(d['vertex_group_names'],d['vertex_groups'])); g.update(dict(zip(d['mesh_component_names'],[None]*6)))
f=np.load(fit); F=list(f['frames']); W,H=f['size']; c=np.array([W/2,H/2]); M=pf.Model(d,idx); A=pf.Model(d,np.arange(17821))
reg={'lids':[k for k in g if 'eyelid' in k or 'eye_region' in k],'lips':['upper_lip','lower_lip'],'nose':[k for k in g if 'nose' in k],'eyeball':['left_eye','right_eye']}
print({k:v for k,v in reg.items()}); names=[k for k in g]; print(names)
for r,ks in reg.items():
    m=np.zeros(len(idx),bool)
    for k in ks:
        if g.get(k) is not None: m|=g[k][idx]>.5
    if not m.any(): continue
    e=[];s=[]
    for i,fi in enumerate(F[::4]):
        i=F.index(fi); q=np.load(next(p for p in (f'{S}/perf/cry/lm{fi:04d}.npz',f'{S}/perf/cry/f{fi:04d}.npz') if os.path.exists(p))); X=M.verts(f['identity'].astype(float),f['expression'][i].astype(float),f['R'][i].astype(float),f['translation'][i].astype(float)); p=f['focal']*X[:,:2]/X[:,2:]+c; e.append(p[m]-q['lm'][m]); s.append(q['sig'][m])
    print(r,int(m.sum()),'rms px',np.sqrt(np.mean(np.square(e))).round(2),'bias',np.mean(e,(0,1)).round(1),'sigma',np.median(s).round(2))
cap=cv2.VideoCapture(S+'/assets/pexels/src/6716513_4k.mp4'); T=[]
q=d['quads']; ed=np.unique(np.sort(np.r_[q[:,[0,1]],q[:,[1,2]]],1),axis=0); skin=(d['quad_uvs'].mean(1)//1)
for fi in fr:
    cap.set(cv2.CAP_PROP_POS_FRAMES,fi); im=cv2.resize(cap.read()[1],(int(W),int(H)),interpolation=cv2.INTER_AREA); i=F.index(fi); X=A.verts(f['identity'].astype(float),f['expression'][i].astype(float),f['R'][i].astype(float),f['translation'][i].astype(float)); p=f['focal']*X[:,:2]/X[:,2:]+c
    n=np.zeros_like(X); a,b,cc,dd=(X[q[:,k]] for k in range(4)); fn=np.cross(cc-a,dd-b); [np.add.at(n,q[:,k],fn) for k in range(4)]; vis=(n*X).sum(1)<0; o=im.copy(); z=(X[:,2]<X[:,2].min()+.10)&vis
    for a_,b_ in ed[z[ed].all(1)]: cv2.line(o,tuple(np.round(p[a_]*8).astype(int).tolist()),tuple(np.round(p[b_]*8).astype(int).tolist()),(90,255,120),1,cv2.LINE_AA,3)
    lm=np.load(next(p_ for p_ in (f'{S}/perf/cry/lm{fi:04d}.npz',f'{S}/perf/cry/f{fi:04d}.npz') if os.path.exists(p_)))['lm']; x0,y0=lm[:663].min(0); x1,y1=lm[:663].max(0); cx,cy,h=(x0+x1)/2,(y0+y1)/2+60,(y1-y0)*.62/2*1.05; b=[int(max(cy-h,0)),int(cy+h),int(max(cx-h*.8,0)),int(cx+h*.8)]; T.append(np.hstack([cv2.resize(k[b[0]:b[1],b[2]:b[3]],(560,700),interpolation=cv2.INTER_AREA) for k in (im,o)]))
cv2.imwrite(out,np.vstack(T),[1,88])
