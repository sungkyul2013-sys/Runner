# measure an actor's performance: dense face landmarks + first mesh estimate per frame (resumable)
import sys,time,os; sys.path.insert(0,'/home/user/google/gnm')
import numpy as np, cv2
from scipy.ndimage import gaussian_filter1d
from gnm.prediction.predictors import landmarks, gmr
from gnm.prediction.predictors.core import rectangle, camera
raw,vid,outdir,W,H,x0,y0,x1,y1,f0,f1,mode=sys.argv[1:13]; W,H,f0,f1=map(int,(W,H,f0,f1)); b0=np.array(list(map(float,(x0,y0,x1,y1))))
os.makedirs(outdir,exist_ok=True)
def frames():
    c=cv2.VideoCapture(vid); c.set(cv2.CAP_PROP_POS_FRAMES,f0)
    for f in range(f0,f1):
        ok,fr=c.read()
        if not ok: return
        if fr.shape[1]!=W: fr=cv2.resize(fr,(W,H),interpolation=cv2.INTER_AREA)
        yield f,cv2.cvtColor(fr,cv2.COLOR_BGR2RGB)
def R(b): return rectangle.Rectangle(top_left=np.asarray(b[:2],np.float32),size=np.asarray(b[2:]-b[:2],np.float32))
def bb(p): return np.r_[p.min(0),p.max(0)]
if mode=='box':      # pass 1: small model follows the face
    m=landmarks.LandmarkModel.from_custom_dir(raw+'/glr_small'); b=b0; B=[]; t=time.time()
    for f,im in frames():
        for _ in range(3 if f==f0 else 1):
            p=m.predict_from_image(im,roi=m.roi_from_box(R(b))); q=np.asarray(p.image_coordinates[0])[:663]; b=bb(q)
        B.append(b)
    np.save(outdir+'/boxes.npy',np.array(B)); print('boxes',len(B),round(time.time()-t,1),'s',np.array(B)[::60].round())
else:                # pass 2: large models on smoothed boxes
    B=np.load(outdir+'/boxes.npy'); B=gaussian_filter1d(B,2.0,axis=0,mode='nearest'); fo=int(np.load(outdir+'/f0.npy')) if os.path.exists(outdir+'/f0.npy') else 0
    m=landmarks.LandmarkModel.from_custom_dir(raw+'/glr') if mode=='lm' else None; g=gmr.GMRModel.from_custom_dir(raw+'/gmr',signature='inference_with_camera_to_image') if mode=='gmr' else None
    K=camera.PinholeIntrinsics.from_image_sizes([(W,H)]); t=time.time(); n=0
    for f,im in frames():
        o=f'{outdir}/{mode}{f:04d}.npz'
        if os.path.exists(o) or (mode=='lm' and os.path.exists(f'{outdir}/f{f:04d}.npz')): continue
        r=R(B[f-fo])
        if mode=='lm': p=m.predict_from_image(im,roi=m.roi_from_box(r)); np.savez(o,lm=np.asarray(p.image_coordinates[0]),sig=np.asarray(p.image_sigmas[0]))
        else: roi=g.roi_from_box(r); q=g.predict_from_rois([im],[roi],camera_to_image=K.crop([roi])); np.savez(o,identity=q.identity[0],expression=q.expression[0],rotations=q.rotations[0],translation=q.translation[0])
        n+=1
        if n in (1,3) or n%25==0: print(f,n,round((time.time()-t)/n,2),'s/frame',flush=True)
    print('PASS2_DONE',f0,f1,flush=True)
