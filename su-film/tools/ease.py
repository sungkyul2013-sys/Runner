"""ease.py in.npz out.npz who cx,cy,cz radius [share]   lets a stiff corner of the jacket fall back onto the shoulder: the cloth near the point comes closer to the skin and is smoothed, never through it"""
import sys, numpy as np
from scipy.spatial import cKDTree
import scipy.sparse as sp
a=sys.argv[1:]; d=dict(np.load(a[0])); who=a[2]; oth='north' if who=='south' else 'south'; c=np.array(list(map(float,a[3].split(',')))); r=float(a[4]); share=float(a[5]) if len(a)>5 else .65; ss=lambda e0,e1,x: (lambda t: t*t*(3-2*t))(np.clip((x-e0)/(e1-e0),0,1))
X=d[who+'_jacket_X'].astype(float); T=d[who+'_jacket_T'].astype(int); V=d[who+'_V'].astype(float); O=np.concatenate([d[oth+'_jacket_X'],d[oth+'_V']]).astype(float); t=cKDTree(V); w=ss(r,r*.35,np.linalg.norm(X-c,axis=1))*ss(.006,.022,cKDTree(O).query(X)[0]); n=len(X); e=np.unique(np.sort(np.concatenate([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1),axis=0); A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); deg=np.asarray(A.sum(1)).ravel(); Y=X.copy()
def skin(P): q,i=t.query(P,k=6); g=1/np.maximum(q,1e-4)**2; g/=g.sum(1,keepdims=True); return (V[i]*g[...,None]).sum(1)
for k in range(60):
    S_=skin(Y); u=Y-S_; q=np.linalg.norm(u,axis=1); q0=.0075+.0035*np.sin(Y[:,1]*90+Y[:,2]*40); Y=Y-(u/np.maximum(q,1e-6)[:,None])*(np.maximum(q-q0,0)*w*share*.06)[:,None]; Y=Y+((A@Y)/deg[:,None]-Y)*(w*.35)[:,None]; q,_=t.query(Y); low=q<.0045; u=Y-skin(Y); Y=np.where(low[:,None],Y+u/np.maximum(np.linalg.norm(u,axis=1),1e-6)[:,None]*(.0045-q)[:,None],Y)
m=np.linalg.norm(Y-X,axis=1); print('moved',(m>.001).sum(),'points, most',round(m.max()*1000,1),'mm; stand-off there before',(np.percentile(t.query(X[w>.5])[0],[50,95])*100).round(1),'after',(np.percentile(t.query(Y[w>.5])[0],[50,95])*100).round(1)); d[who+'_jacket_X']=Y.astype(d[who+'_jacket_X'].dtype); np.savez(a[1],**d)
