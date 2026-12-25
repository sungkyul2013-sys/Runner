# at.py x,z [r] ... : what roads are at a place: class, kind, height, slope, distance, half width
import sys, numpy as np
sys.path.insert(0,'/home/user/Runner/orbit/tools')
from roads_pack import half
d=np.load('/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/src/net.npz'); co,off,A,h,g,vid=d['co'],d['off'],d['A'],d['h'],d['g'],d['vid']; own=np.repeat(np.arange(len(A)),np.diff(off))
for a in sys.argv[1:]:
    v=a.split(','); x,z=float(v[0]),float(v[1]); r=float(v[2]) if len(v)>2 else 22
    m=np.nonzero((np.abs(co[:,0]-x)<r+45)&(np.abs(co[:,1]-z)<r+45))[0]; E=np.unique(own[m]); print('==',a)
    R=[]
    for e in E:
        p=co[off[e]:off[e+1]]; y=h[off[e]:off[e+1]]; gg=g[off[e]:off[e+1]]
        ab=p[1:]-p[:-1]; t=np.clip((((x,z)-p[:-1])*ab).sum(1)/((ab**2).sum(1)+1e-9),0,1); q=p[:-1]+ab*t[:,None]; D=np.hypot(q[:,0]-x,q[:,1]-z); i=int(D.argmin())
        if D[i]>r: continue
        Y=y[i]+(y[i+1]-y[i])*t[i]; L=np.hypot(*ab[i])+1e-9; c,li,on,f,lv,pc=A[e].tolist(); n=ab[i]/L; side=n[0]*(z-q[i][1])-n[1]*(x-q[i][0])
        R.append((D[i],f"e{e} c{c}{'L' if li else ' '}{'1' if on else '2'} f{f} lev{lv} y {Y:6.2f} land {gg[i]:6.2f} slope {(y[i+1]-y[i])/L*100:+5.1f}% d {D[i]:5.1f} side {side:+.1f} hw {half(c,on,li):.1f} dir {np.degrees(np.arctan2(n[0],-n[1])):.0f} len {np.hypot(*ab.T).sum():.0f} ends v{vid[off[e]]}({y[0]:.1f}) v{vid[off[e+1]-1]}({y[-1]:.1f})"))
    for _,s in sorted(R)[:12]: print('  ',s)
