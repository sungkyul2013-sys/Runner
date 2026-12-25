import sys, numpy as np, shapely, time
sys.path.insert(0,'/home/user/Runner/orbit/tools')
from roads_pack import half
T0=time.time()
S='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/src/'
d=np.load(S+'net.npz',allow_pickle=True); co,off,h,g,A,vid=d['co'],d['off'],d['h'],d['g'],d['A'],d['vid']
ne=len(A); hw=np.array([half(c,o,l) for c,l,o in zip(A[:,0],A[:,1],A[:,2])])
T=np.where(A[:,3]==2)[0]; Gd=np.where(A[:,3]==0)[0]
# ground road segments
sg=np.concatenate([np.arange(off[i],off[i+1]-1) for i in Gd]); se=np.concatenate([np.full(off[i+1]-1-off[i],i) for i in Gd])
lines=shapely.linestrings(np.stack([co[sg],co[sg+1]],1)); tree=shapely.STRtree(lines); print('tree',time.time()-T0)
bad=0;tot=0;opn=0;cov=0;rows=[]
sampS=[];
for i in T:
    a,b=off[i],off[i+1]; P=co[a:b]; sl=np.hypot(*np.diff(P,axis=0).T); cs=np.r_[0,np.cumsum(sl)]; L=cs[-1]
    n=max(2,int(np.ceil(L/4))+1); s=np.linspace(0,L,n); x=np.interp(s,cs,P[:,0]); z=np.interp(s,cs,P[:,1]); y=np.interp(s,cs,h[a:b]); G=np.interp(s,cs,g[a:b])
    pts=shapely.points(x,z); q=tree.query(pts,predicate='dwithin',distance=hw[i]+13.5)
    over=np.full(n,1e9)
    if q.shape[1]:
        k=q[1]; j=se[k]; p0=co[sg[k]]; p1=co[sg[k]+1]; dd=p1-p0; l2=(dd**2).sum(1)+1e-9; t=np.clip(((x[q[0]]-p0[:,0])*dd[:,0]+(z[q[0]]-p0[:,1])*dd[:,1])/l2,0,1); dist=np.hypot(x[q[0]]-p0[:,0]-dd[:,0]*t,z[q[0]]-p0[:,1]-dd[:,1]*t); yy=h[sg[k]]+(h[sg[k]+1]-h[sg[k]])*t
        ok=(dist<hw[i]+hw[j]-.3)
        # the approach itself: shares the end node
        ends={vid[a],vid[b-1]}; app=np.array([vid[off[m]] in ends or vid[off[m+1]-1] in ends for m in j]); ok&=~app
        np.minimum.at(over,q[0][ok],yy[ok])
    must=over<1e8; clr=over-y; need=5.7 if A[i,0]<=3 else 4.9
    deep=(G-y)>=need
    tot+=n; cov+=(deep|must).sum(); 
    if (must&(clr<4.3)).any(): bad+=1; rows.append((float(clr[must].min()),i,int(A[i,0]),L,x[np.argmin(np.where(must,clr,1e9))],z[np.argmin(np.where(must,clr,1e9))],float((G-y).max())))
print('tunnels',len(T),'samples',tot,'covered',cov,'edges with a road too low above',bad)
rows.sort(); r=np.array([[q[0],q[2],q[3],q[6]] for q in rows]); print('clearance quantiles',np.quantile(r[:,0],[0,.1,.25,.5,.75,.9]).round(1)); 
for c in range(7): m=r[:,1]==c; print('class',c,m.sum(),np.quantile(r[m,0],[.25,.5,.75]).round(1) if m.any() else '')
for q in rows[::max(1,len(rows)//25)]: print([round(float(v),1) for v in q])
print(time.time()-T0)
