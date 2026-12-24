"""loose.py dressed.npz who   how far each part of the jacket stands off the skin, and the point that sticks out most at the shoulders"""
import sys, json, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); f,who=sys.argv[1:3]; sys.argv=['x']
from scipy.spatial import cKDTree
d=np.load(f); X=d[who+'_jacket_X'].astype(float); pid=d[who+'_jacket_pid']; T=d[who+'_jacket_T']; nm=list(d[who+'_jacket_names']); V=d[who+'_V'].astype(float); t=cKDTree(V); q,_=t.query(X)
for i,n in enumerate(nm): v=np.unique(T[pid==i]); print(n,'stand-off 50/90/99/max cm',(np.percentile(q[v],[50,90,99,100])*100).round(1))
for i,n in enumerate(nm):
    if 'sleeve' in n: v=np.unique(T[pid==i]); k=v[np.argsort(-q[v])[:400]]; print(n,'loosest around',X[k].mean(0).round(3),'nearest skin',V[t.query(X[k].mean(0))[1]].round(3),q[k].mean().round(3))
