import cv2,numpy as np
S='/tmp/claude-0/s/673020358756/scratchpad/work/l53new/'
a=cv2.imread(S+'l53_ink.png',0).astype(np.float32)/255; b=cv2.imread(S+'l53_pencil.png',0).astype(np.float32)/255; l=cv2.imread(S+'l53_load.png',0).astype(np.float32)/255
m=a>.5; d=cv2.distanceTransform(m.astype(np.uint8),cv2.DIST_L2,5)/40; print('stroke width', np.percentile(d[d>.2],[50,80,95]).round(2)*2)
im=np.ones(a.shape+(3,),np.float32)*np.array([186,212,226])/255; ink=np.array([52,34,30])/255; k=(a*(.35+.65*l))[...,None]; im=im*(1-k)+ink*k; pc=np.array([92,90,88])/255; im=im*(1-.85*b[...,None])+pc*.85*b[...,None]
im=cv2.resize(im,None,fx=.17,fy=.17,interpolation=cv2.INTER_AREA); cv2.imwrite('/tmp/claude-0/s/673020358756/scratchpad/renders/check/l53new.jpg',(im*255).astype(np.uint8),[1,92]); print(im.shape)
