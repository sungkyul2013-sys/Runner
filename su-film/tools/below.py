"""below.py two.npz   where hands lie under the other man's cloth, and through which side they got there"""
import sys, os, json, numpy as np
sys.path.insert(0,'/home/user/Runner/su-film/src'); import body, uniform, tunic
Q=json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p=body.Person(Q['body'],Q['h2b'],Q['actors']+'/son/base.npz'); d=np.load(sys.argv[1]); own=np.array(p.names)[p.w.argmax(0)]
for k,o in (('south','north'),('north','south')):
    X,T=d[k+'_X'],d[k+'_T']; V=d[o+'_V']
    for sd in ('left','right'):
        m=np.array([n.startswith(sd) and 'hand' in n for n in own]); h=uniform.against(V[m],X,T); print(f"{o}'s {sd} hand on {k}'s jacket: {int((h>1).sum())}/{int(m.sum())} points below, median {np.median(h[h>1]) if (h>1).any() else 0:.1f} mm, max {max(0,h.max()):.1f}; height y {V[m][:,1].min():.2f}..{V[m][:,1].max():.2f}; jacket y {X[:,1].min():.2f}..{X[:,1].max():.2f}")
