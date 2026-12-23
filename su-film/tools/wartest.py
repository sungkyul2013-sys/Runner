import sys, time, numpy as np, cv2
sys.path.insert(0,'/home/user/Runner/su-film/src'); S='/tmp/claude-0/s/673020358756/scratchpad/'; t=time.time()
import sheet as SH, war; sh=SH.Sheet(S+'assets/paper/world', S+'assets/pulp'); print('sheet',round(time.time()-t,1), sh.dots.round(1).tolist(), sh.o); h=war.Hill(sh); print('hill',round(time.time()-t,1),h.H.shape,len(h.C),h.H.min(),h.H.max())
g=cv2.resize(h.H,None,fx=.25,fy=.25,interpolation=cv2.INTER_AREA); gy,gx=np.gradient(g,.5); n=np.clip(.5+.5*(-gx*.8+gy*.3)-.0,0,1); im=(n*255*.75+60*(1-cv2.resize(h.deep,g.shape[::-1]))).clip(0,255).astype(np.uint8)[::-1]; cv2.imwrite(S+'renders/check/war0.jpg',im); print(im.shape)
