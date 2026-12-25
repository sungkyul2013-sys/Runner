import sys, json, time, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src')
import inkman, acts, mocap
S='/tmp/claude-0/s/673020358756/scratchpad/'; a=json.loads(sys.argv[-1]); t=time.time()
m=inkman.Man(S+'paths.json'); c=mocap.Clip(S+f"assets/mocap/bvh/{a.get('clip','105_10')}.bvh").bind(m.p)
P=acts.walk(m.p,c,a.get('t0',6.),a.get('n',1),1.,lantern='left' if a.get('lan',1) else None)
if a.get('sal'): P=[(acts.salute(m.p,R,r,a['sal']),r) for R,r in P]
X,fk=m.run(P,pre=a.get('pre',36),sub=a.get('sub',30)); print('sim',round(time.time()-t,1),'s',X.shape, X[-1].min(0).round(2), X[-1].max(0).round(2))
np.savez(a['out'],X=X,G=np.array([g for g,_ in fk]),o=np.array([o for _,o in fk]))
