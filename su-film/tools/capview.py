import sys, json, numpy as np, cv2
sys.path.insert(0,'/home/user/Runner/su-film/src'); sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
import body, clothview as cv
Q=json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p=body.Person(Q['body'],Q['h2b'],f"{Q['actors']}/son/base.npz"); d=np.load(sys.argv[1]); k=p.j('head'); V=p.V-p.J[k]; f=cv.tri(p.quads[p.isHead[p.quads].all(1)]); P=np.r_[V,d['X']]; F=np.r_[f,d['T']+len(V)]; C=np.r_[np.tile([.35,.48,.70],(len(f),1)),np.tile([.40,.55,.66],(len(d['T']),1))]
I=np.hstack([cv.shade(P,F,C,az,el,W=430,H=430,c=(0,.10,.01),span=.36) for az,el in ((25,8),(90,5),(180,15),(45,45))]); cv2.imwrite(sys.argv[2],(np.clip(I,0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
