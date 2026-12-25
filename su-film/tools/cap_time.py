import sys,time; sys.path.insert(0,'/home/user/google/gnm')
import numpy as np, cv2
from gnm.prediction.predictors import landmarks, gmr
raw,vid=sys.argv[1:]
cap=cv2.VideoCapture(vid); ok,fr=cap.read(); fr=cv2.cvtColor(cv2.resize(fr,(1080,2048),interpolation=cv2.INTER_AREA),cv2.COLOR_BGR2RGB); print(fr.shape)
t=time.time(); lm=landmarks.LandmarkModel.from_custom_dir(raw+'/glr'); print('glr load',round(time.time()-t,1))
from gnm.prediction.predictors.core import rectangle
import inspect
print(inspect.signature(lm.roi_from_box), [n for n in dir(rectangle) if n[0].isupper()])
box=rectangle.Rectangle.from_xyxy((60,560,1000,1720)) if hasattr(rectangle.Rectangle,'from_xyxy') else None
print(inspect.signature(rectangle.Rectangle), box)
