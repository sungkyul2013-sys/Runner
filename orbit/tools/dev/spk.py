import numpy as np
d=np.load('/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/src/net.npz'); co,off,A=d['co'],d['off'],d['A']; n=len(A)
ix=np.repeat(np.arange(n),np.diff(off)); i=np.arange(1,len(co)-1); i=i[(ix[i-1]==ix[i])&(ix[i+1]==ix[i])]; a=co[i]-co[i-1]; b=co[i+1]-co[i]; la=np.hypot(*a.T); lb=np.hypot(*b.T); c=(a*b).sum(1)/np.maximum(la*lb,1e-9); t=np.degrees(np.arccos(np.clip(c,-1,1)))
for lim in (45,60,90,120,150,170): 
    m=t>lim; print('turn over',lim,int(m.sum()),'shorter side pct',np.round(np.percentile(np.minimum(la,lb)[m],[5,25,50,75,95]),1).tolist() if m.any() else '', 'by class',np.bincount(A[ix[i[m]],0],minlength=7).tolist())
m=np.nonzero((t>150))[0]; 
for q in m[:12]: print(np.round(co[i[q]]).tolist(), 'class',A[ix[i[q]]].tolist(),'sides',round(la[q],1),round(lb[q],1),'turn',round(t[q]))
print('zero length',int((la<.05).sum()),'segments under 1 m',int((la<1).sum()))
