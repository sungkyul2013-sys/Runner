import sys; sys.path.insert(0,'/home/user/google/gnm'); import numpy as np, cv2, json
from gnm.prediction.predictors import landmarks; from gnm.prediction.predictors.core import rectangle
S='/tmp/claude-0/s/673020358756/scratchpad/'; A=S+'work/ava/'; m=landmarks.LandmarkModel.from_custom_dir(S+'assets/gnm/raw/glr'); out={}
for i in sys.argv[1:]:
    im=cv2.cvtColor(cv2.imread(f'{A}front_{i}.png'),cv2.COLOR_BGR2RGB); b=np.array([200,380,740,1000.])
    for _ in range(3): p=m.predict_from_image(im,roi=m.roi_from_box(rectangle.Rectangle(top_left=np.float32(b[:2]),size=np.float32(b[2:]-b[:2])))); q=np.asarray(p.image_coordinates[0]); f=q[:663]; b=np.r_[f.min(0),f.max(0)]
    out[i]=q; print(i,q.shape,b.round(),'sigma',np.median(np.asarray(p.image_sigmas[0])).round(2)); v=im[...,::-1].copy()
    for x,y in q: cv2.circle(v,(int(x),int(y)),1,(0,255,0),-1)
    cv2.imwrite(f'{S}renders/check/lm_{i}.jpg',v[60:1060,60:840],[1,88])
np.savez(A+'lm_LPS.npz',**out)
