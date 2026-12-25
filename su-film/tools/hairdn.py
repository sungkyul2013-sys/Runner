import sys; sys.path.insert(0,'/home/user/Runner/su-film/src'); import finish as F, numpy as np, cv2
S='/tmp/claude-0/s/673020358756/scratchpad/'; b=F.load(S+'work/exr/s3_C2_0000.exr'); x0,x1,y0,y1=800,1440,0,420
al=b['alb'][y0:y1,x0:x1]; print('albedo hair', np.median(al[60:160,200:400].reshape(-1,3),0), 'skin', np.median(al[330:400,150:400].reshape(-1,3),0))
c={k:v[y0:y1,x0:x1] for k,v in b.items()}; R=[]
for dn in (0., .8): R.append(F.finish(c, exposure=.7, white=9, contrast=1.1, dn=dn, vignette=0, grain=0.))
cv2.imwrite(S+'renders/check/hdn.jpg', np.vstack([cv2.resize((r[...,::-1]*255).astype(np.uint8),None,fx=2,fy=2,interpolation=cv2.INTER_NEAREST) for r in R]),[1,92])
cv2.imwrite(S+'renders/check/halb.jpg', np.clip(np.sqrt(al[...,::-1])*255,0,255).astype(np.uint8),[1,92])
