import sys; sys.path.insert(0,'/home/user/Runner/su-film/src'); import realskin as R, numpy as np, cv2
L,D,ok=R.average(5); f=lambda X: np.clip(R.srgb(np.array([.36,.198,.124])*np.exp(X))*255,0,255).astype(np.uint8)[...,::-1]
t=R.table(); w=np.clip(t['wt']/10*255,0,255).astype(np.uint8); cv2.imwrite(R.R0+'/renders/check/rsv.jpg',np.hstack([cv2.resize(x,(600,600),interpolation=cv2.INTER_AREA) for x in (f(L),f(D),cv2.cvtColor((w*ok).astype(np.uint8),cv2.COLOR_GRAY2BGR))]),[1,90])
