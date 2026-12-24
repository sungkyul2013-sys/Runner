"""slim.py in.npz out.npz [share shoulder_cm]   a slimmer boy: space itself is narrowed around his spine up to the shoulders, for both men, their clothes and joints alike, so whatever touched still touches and nothing new can pass through anything"""
import sys, numpy as np
a=sys.argv[1:]; d=dict(np.load(a[0])); k=float(a[2]) if len(a)>2 else .06; e=float(a[3])/100 if len(a)>3 else .012; ss=lambda e0,e1,x: (lambda t: t*t*(3-2*t))(np.clip((x-e0)/(e1-e0),0,1))
def f(X): X=np.asarray(X); x,y=X[:,0].astype(float),X[:,1].astype(float); Y=X.astype(float).copy(); Y[:,0]=x-(x-.06)*k*(1-ss(1.33,1.42,y))-e*ss(.16,.28,x)*(1-ss(1.41,1.50,y)); return Y.astype(X.dtype)
back=lambda q: [np.ptp(q[np.abs(q[:,1]-y)<.012][:,0]).round(3) for y in (1.36,1.30,1.24,1.10,1.0)]; T,p=d['south_jacket_T'],d['south_jacket_pid']; b=np.unique(T[p==list(d['south_jacket_names']).index('back')]); print('back width before',back(d['south_jacket_X'][b]))
for n in list(d):
    if n.endswith(('_V','_o','_X')): d[n]=f(d[n])
print('back width after ',back(d['south_jacket_X'][b])); np.savez(a[1],**d)
