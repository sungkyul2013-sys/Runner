import sys,numpy as np,collections
R=np.load(sys.argv[2]); Z=np.load(sys.argv[1]); A=Z['A']; co,off,h,g=Z['co'],Z['off'],Z['h'],Z['g']
a=R[:,0].astype(int); o=R[:,1].astype(int); near=R[:,7]>0; ac=R[:,5]<.85
def pairs(m,n=14,by=None):
    P={}
    for i in np.nonzero(m)[0]: P.setdefault((a[i],o[i]),[]).append(i)
    L=[(k,min(R[v,4]),max(R[v,4]),v[len(v)//2]) for k,v in P.items()]; print('  pairs',len(L)); c=collections.Counter((int(A[k[0],0]),int(A[k[1],0]),int(A[k[1],1])) for k,_,_,_ in L); print('  classes (under, over, over is ramp)',c.most_common(10)); L.sort(key=lambda q:-len(P[q[0]]))
    for k,lo,hi,i in L[:n]:
        s=R[i,8:10]; e=k[1]; u=k[0]; q=lambda e: (round(float(np.hypot(*np.diff(co[off[e]:off[e+1]],axis=0).T).sum())), [round(float(v),1) for v in h[[off[e],off[e+1]-1]]], [round(float(v),1) for v in g[[off[e],off[e+1]-1]]])
        print('   ',np.round(s).astype(int).tolist(),'dy',round(lo,2),round(hi,2),'n',len(P[k]),'under c%d L%d len %d h %s g %s'%(A[u,0],A[u,1],*q(u)),'| over c%d L%d f%d lev%d len %d h %s g %s'%(A[e,0],A[e,1],A[e,3],A[e,4],*q(e)))
fa,fo=A[a,3],A[o,3]
print('ACROSS under a deck'); pairs(~near&ac&(fa==0)&(fo==1)&(R[:,4]>.3))
print('ALONG ground-ground'); pairs(~near&~ac&(fa==0)&(fo==0)&(R[:,4]>.3))
print('ALONG under a deck'); pairs(~near&~ac&(fa==0)&(fo==1)&(R[:,4]>.3))
print('DECK deck'); pairs(~near&(fa==1)&(fo==1)&(R[:,4]>.3))
print('NEAR big'); pairs(near&(R[:,4]>1.2))
