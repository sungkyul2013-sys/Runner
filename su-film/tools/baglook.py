import sys, glob, numpy as np, cv2; sys.path[:0]=['/tmp/claude-0/s/673020358756/scratchpad/scripts','/home/user/Runner/su-film/src']; import clothview as cv
I=[]
for f in sorted(glob.glob('/tmp/claude-0/s/673020358756/scratchpad/work/bags/*.npz')):
    z=np.load(f); V,F=z['V'].astype(float),z['F'].astype(int); V=V*[.80,.84,1.18]; P=np.c_[V[:,0],V[:,2],-V[:,1]]; T=np.r_[F[:,[0,1,2]],F[:,[0,2,3]]]; c=((P.min(0)+P.max(0))/2).tolist(); C=np.tile([.42,.55,.66],(len(T),1))
    I.append(np.vstack([(np.clip(cv.shade(P,T,C,a,e,W=560,H=300,c=c,span=.32),0,1)**(1/2.2)*255).astype(np.uint8) for a,e in ((25,28),(0,4))]))
cv2.imwrite('/tmp/claude-0/s/673020358756/scratchpad/renders/check/bags.jpg',np.vstack([np.hstack(I[:3]),np.hstack(I[3:])]),[1,90])
