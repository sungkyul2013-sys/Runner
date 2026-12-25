"""hitbody.py npz ex,ey,ez ax,ay,az lens W H px,py ...   which part of either body the ray through a picture position meets (camera in the trench's coordinates)"""
import sys, json, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import body
S='/tmp/claude-0/s/673020358756/scratchpad/'; a=sys.argv[1:]; d=np.load(a[0],allow_pickle=True); P=json.load(open(S+'paths.json')); p=body.Person(P['body'],P['h2b'],P['actors']+'/son/base.npz')
e,t=(np.array(list(map(float,k.split(',')))) for k in a[1:3]); lens,W,H=float(a[3]),float(a[4]),float(a[5]); f=t-e; f/=np.linalg.norm(f); r=np.cross(f,[0,0,1.]); r/=np.linalg.norm(r); u=np.cross(r,f); back=lambda q: np.array([.15-q[0],q[2]-.015,q[1]]); bd=lambda q: np.array([-q[0],q[2],q[1]]); q_=p.quads; T=np.r_[q_[:,[0,1,2]],q_[:,[0,2,3]]]
for k in a[6].split(';'):
    x,y=map(float,k.split(',')); D=f+r*(x-W/2)/W*36/lens-u*(y-H/2)/W*36/lens; D/=np.linalg.norm(D); o,D=back(e),bd(D); print('pixel',k); hits=[]
    for n in ('south','north'):
        for tag in ('_V','_jacket_X','_trousers_X'):
            X=d[n+tag].astype(float); t_=T if tag=='_V' else d[n+tag[:-2]+'_T']; A,B,C=X[t_[:,0]],X[t_[:,1]],X[t_[:,2]]; e1,e2=B-A,C-A; pp=np.cross(D,e2); det=(e1*pp).sum(1); ok=np.abs(det)>1e-14; s=o-A; uu=np.where(ok,(s*pp).sum(1)/np.where(ok,det,1),-1); qq=np.cross(s,e1); vv=np.where(ok,(qq@D)/np.where(ok,det,1),-1); tt=np.where(ok,(e2*qq).sum(1)/np.where(ok,det,1),-1); h=np.nonzero((uu>=0)&(vv>=0)&(uu+vv<=1)&(tt>0))[0]
            for j in h[np.argsort(tt[h])][:3]: hits.append((round(float(tt[j]),4),n+tag,p.own[t_[j,0]] if tag=='_V' else ''))
    [print('   ',*h) for h in sorted(hits)[:6]]
