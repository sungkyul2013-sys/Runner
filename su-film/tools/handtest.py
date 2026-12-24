import sys, numpy as np, cv2
sys.path.insert(0,'/home/user/Runner/su-film/src'); sys.path.insert(0,'/tmp/claude-0/s/673020358756/scratchpad/scripts')
import clothview as cv, scanhand as H
def draw(h, X, views, W=330, span=.24, C=None, marks=None):
    Y=np.c_[X[:,0],X[:,2],-X[:,1]]; F=h.F; I=[]; C=np.tile([.50,.56,.68],(len(F),1)) if C is None else C
    if marks is not None:
        import props_ico as pi
    for a in views: I.append((np.clip(cv.shade(Y,F,C,a[0],a[1],W=W,H=W,c=tuple(a[2]) if len(a)>2 else tuple((Y.min(0)+Y.max(0))/2),span=a[3] if len(a)>3 else span),0,1)**(1/2.2)*255).astype(np.uint8))
    return I
if __name__=='__main__':
    out=[]
    for w in ('open','grip'):
        h=H.Hand(w,cache=False); V=[(0,10),(90,10)] if w=='open' else [(120,20),(240,20)]
        for test in ({f:(45,0,30,20) for f in H.FINGERS[1:]}, {'thumb':(30,0,0,0)}, {'thumb':(0,25,15,20),'index':(20,0,20,10)}): out+=draw(h,h.pose(test),V)
    cv2.imwrite('/tmp/claude-0/s/673020358756/scratchpad/renders/check/ht.jpg',np.vstack([np.hstack(out[:6]),np.hstack(out[6:])]),[1,90])
