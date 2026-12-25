"""where do roads still jump? python3 steep.py state.npz out.npz [n]"""
import sys, numpy as np
st=np.load(sys.argv[1]); h=np.load(sys.argv[2])['h']; n=int(sys.argv[3]) if len(sys.argv)>3 else 40
su,sv,sd,se,vf,vc,G,gs,X=(st[k] for k in ('su','sv','sd','se','vf','vc','G','gs','X')); fl=st['flag'][se]; cl=st['cls'][se]; lk=st['link'][se]>0; ss=st['ss']; fx=st['fixed']; h_=st['h']
smax=np.array([.065,.075,.09,.105,.12,.15,.17])[cl]+np.where(lk,.03,0.); nat=np.abs(gs[su]-gs[sv])/np.maximum(sd,.5)+.012; smax=np.where(fl==0,np.maximum(smax,np.minimum(nat,ss)),smax)
P=(X[su]+X[sv])/2
for nm,H in (('start',h_),('end',h)):
    ov=np.abs(H[su]-H[sv])-smax*sd; m=fl!=2; print(nm,'over .3 m',int((m&(ov>.3)).sum()),'over 1 m',int((m&(ov>1)).sum()),'over 3 m',int((m&(ov>3)).sum()),'by flag',[int((m&(ov>.3)&(fl==k)).sum()) for k in (0,1)])
o=np.argsort(-np.where(m,ov,-1)); seen=[]
for i in o[:8000]:
    if ov[i]<.3: break
    if any(np.hypot(*(P[i]-q))<250 for q in seen): continue
    seen.append(P[i])
    if len(seen)<=n: print(np.round(P[i]).astype(int).tolist(),'over %.1f'%ov[i],'len %.1f'%sd[i],'h %.1f %.1f'%(h[su[i]],h[sv[i]]),'start %.1f %.1f'%(h_[su[i]],h_[sv[i]]),'land %.1f %.1f'%(G[su[i]],G[sv[i]]),'c%d%s f%d'%(cl[i],'L' if lk[i] else '',fl[i]),'fixed',int(fx[su[i]]),int(fx[sv[i]]))
print('places with a jump over .3 m',len(seen))
