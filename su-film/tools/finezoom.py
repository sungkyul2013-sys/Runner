"""finezoom.py fine.npz out.jpg who[,who] cx,cy,cz span az,el ...  shaded view of the fine garments"""
import sys, json, numpy as np, cv2
sys.path.insert(0,'/home/user/Runner/su-film/src'); sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
import body, clothview as cv
a=sys.argv[1:]; Q=json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p=body.Person(Q['body'],Q['h2b'],f"{Q['actors']}/son/base.npz"); d=np.load(a[0]); P,F,C=[],[],[]; at=0; bf=cv.tri(p.quads)
for w in a[2].split(','):
    V=d[w+'_V']; P.append(V); F.append(bf+at); C.append(np.tile([.35,.48,.70],(len(bf),1))); at+=len(V)
    for q in ('trousers','jacket'): x,t=d[f'{w}_{q}_X'].astype(float),d[f'{w}_{q}_T'].astype(int); P.append(x); F.append(t+at); C.append(np.tile([.30,.45,.42] if w=='south' else [.42,.58,.70],(len(t),1))); at+=len(x)
P=np.concatenate(P); F=np.concatenate(F); C=np.concatenate(C); c=tuple(map(float,a[3].split(','))); L=[cv.shade(P,F,C,*map(float,v.split(',')),W=760,H=760,c=c,span=float(a[4])) for v in a[5:]]; I=np.hstack(L) if len(L)<3 else np.vstack([np.hstack(L[:len(L)//2]),np.hstack(L[len(L)//2:])]); cv2.imwrite(a[1],(np.clip(I,0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
