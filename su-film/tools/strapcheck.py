"""strapcheck.py dressed.npz   where the boy's braces run: points in the pair frame and distance above (+) or under (-) the cloth"""
import sys, json, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); f=sys.argv[1]; sys.argv=['x']
import stitch, uniform2
from scipy.spatial import cKDTree
d=np.load(f); T,uv,pid,X,nm=(d['south_jacket_'+k] for k in ('T','uv','pid','X','names')); fl=stitch.Flat(T.astype(np.int64),uv.astype(float),pid.astype(int),nm,X); print('panels',list(nm))
for q in ('back','frontL','frontR','yoke'):
    if q in list(fl.names): w=fl.uv[np.isin(fl.pid,[list(fl.names).index(q)])]; print(q,'uv x',w[...,0].min().round(3),w[...,0].max().round(3),'y',w[...,1].min().round(3),w[...,1].max().round(3)); b=w.reshape(-1,2); [print('   top at x',x,b[np.abs(b[:,0]-x)<.01][:,1].max().round(3)) for x in (-.15,-.11,-.05,.05,.11,.15) if (np.abs(b[:,0]-x)<.01).any()]
y0=uniform2.WEAR['south']['belt']+.022
for sg in (1,-1):
    a=np.linspace(0,1,12); xy=np.c_[sg*(-.045+.155*np.clip((a)/.95,0,1)),y0+(1.440-y0)*a]; P,N=fl('back',xy); print('strap',sg); print(np.c_[xy,P].round(3))
    xf=np.c_[sg*np.linspace(.112,.090,8),np.linspace(1.445,y0+.02,8)]; P,N=fl('frontL' if sg>0 else 'frontR',xf); print(' front'); print(np.c_[xf,P].round(3))
