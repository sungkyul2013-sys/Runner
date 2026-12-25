"""handmask.py out.jpg   the scanned hands, open, seen from the back and the side"""
import sys, numpy as np, cv2; sys.path.insert(0,'/home/user/Runner/su-film/src'); import types; sys.modules.setdefault('bpy',types.ModuleType('bpy'))
import clothview as cv, scanhand as H
out=[]
for k in ('open','grip'):
    try: h=H.Hand(k)
    except Exception as e: print(k,e); continue
    X=h.pose(dict(index=[4,4,6,4],middle=[4,0,6,4],ring=[4,-3,8,5],little=[6,-8,10,6],thumb=[0,6,0,6])); lat,fw,up=h.frame; C=h.joints[1:5,1].mean(0) if h.joints.ndim==3 else X.mean(0); Q=(X-C)@np.stack([lat,fw,up],1); print(k,len(X),np.ptp(Q,axis=0).round(3),Q.min(0).round(3),Q.max(0).round(3)); K=np.tile([.45,.55,.70],(len(h.F),1)); out.append(np.hstack([cv.shade(Q,h.F,K,az,el,W=420,H=420,c=(0,0,0),span=.24) for az,el in ((0,0),(180,0),(90,0),(0,-80))]))
cv2.imwrite(sys.argv[1],(np.clip(np.vstack(out),0,1)**(1/2.2)*255).astype(np.uint8),[1,91])
