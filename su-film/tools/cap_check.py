import sys,time; sys.path.insert(0,'/home/user/google/gnm')
import numpy as np, cv2
from gnm.prediction.predictors import landmarks, gmr
from gnm.prediction.predictors.core import rectangle, camera
raw,vid,out=sys.argv[1:4]
c=cv2.VideoCapture(vid); W,H=1080,2048; outs=[]
m=landmarks.LandmarkModel.from_custom_dir(raw+'/glr'); 
for f,b in ((0,(60,560,1010,1750)),(330,(60,560,1010,1750))):
    c.set(cv2.CAP_PROP_POS_FRAMES,f); ok,fr=c.read(); im=cv2.cvtColor(cv2.resize(fr,(W,H),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB)
    vis=im.copy(); b=np.array(b,float)
    for k in range(2):
        r=m.roi_from_box(rectangle.Rectangle(top_left=np.asarray(b[:2],np.float32),size=np.asarray(b[2:]-b[:2],np.float32)))
        t=time.time(); p=m.predict_from_image(im,roi=r); dt=time.time()-t
        q=np.asarray(p.image_coordinates[0]); s=np.asarray(p.image_sigmas[0]); print(f,k,'time',round(dt,2),'box',b.round(),'range',q[:663].min(0).round(),q[:663].max(0).round(),'sigma',np.median(s).round(2),s[:663].max().round(1))
        for (x,y),sg in zip(q,s[:,0]): cv2.circle(vis,(int(x),int(y)),4,(0,255,0) if k else (255,80,0),-1)
        b=np.r_[q[:663].min(0),q[:663].max(0)]
    outs.append(vis)
cv2.imwrite(out,cv2.cvtColor(cv2.resize(np.hstack(outs),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2BGR))
g=gmr.GMRModel.from_custom_dir(raw+'/gmr',signature='inference_with_camera_to_image'); K=camera.PinholeIntrinsics.from_image_sizes([(W,H)]); r=rectangle.Rectangle(top_left=np.asarray(b[:2],np.float32),size=np.asarray(b[2:]-b[:2],np.float32)); roi=g.roi_from_box(r)
t=time.time(); q=g.predict_from_rois([im],[roi],camera_to_image=K.crop([roi])); print('gmr',round(time.time()-t,2),'s',q.rotations[0].round(2).tolist(),q.translation[0])
