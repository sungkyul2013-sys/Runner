"""clothzoom.py coarse.pkl out.jpg who parts(t|j|tj) cx,cy,cz span az,el az,el ...   one man only"""
import sys, pickle, json, numpy as np, cv2
sys.path.insert(0,'/home/user/Runner/su-film/src'); sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
import body, clothview as cv
def scene(pk, who, parts, fr=None):
    Q=json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p=body.Person(Q['body'],Q['h2b'],f"{Q['actors']}/son/base.npz"); d=pickle.load(open(pk,'rb')); P,F,C=[],[],[]; at=0; bf=cv.tri(p.quads)
    for w in who.split(','):
        k=('south','north').index(w); V=p.verts(d['seqG'][w][-1 if fr is None else fr].astype(float),d['seqo'][w][-1 if fr is None else fr].astype(float)); P.append(V); F.append(bf+at); C.append(np.tile([.35,.48,.70],(len(bf),1))); at+=len(V)
        for q,X,G,cut,fl in (('t',d['X'],d['T'],d['n'],d['ft']),('j',d['Y'],d['J'],d['m'],d['fj'])):
            if q not in parts: continue
            x=X if fr is None else fl[fr]; x=x[:cut] if k==0 else x[cut:]; t=G[k][0]; P.append(x); F.append(t+at); C.append(np.tile([.30,.45,.42] if k==0 else [.42,.58,.70],(len(t),1))); at+=len(x)
    return np.concatenate(P),np.concatenate(F),np.concatenate(C)
if __name__=='__main__':
    a=sys.argv[1:]; P,F,C=scene(a[0],a[2],a[3]); c=tuple(map(float,a[4].split(','))); L=[cv.shade(P,F,C,*map(float,v.split(',')),W=560,H=560,c=c,span=float(a[5])) for v in a[6:]]; I=np.hstack(L) if len(L)<4 else np.vstack([np.hstack(L[:len(L)//2]),np.hstack(L[len(L)//2:])]); cv2.imwrite(a[1],(np.clip(I,0,1)**(1/2.2)*255).astype(np.uint8),[1,92])
