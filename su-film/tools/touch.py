"""touch.py pose.npz   where the teacher's right arm rests on the boy: points along the arm with their gap and what lies under them"""
import sys, os, json, numpy as np; sys.path[:0] = ['/home/user/Runner/su-film/src']; os.environ['BUILD'] = 'soldier'; os.environ['TWIST'] = '1'; import body, hold, hug, headmesh as hm
from scipy.spatial import cKDTree
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[1]); own = p.own
P = {k: ({n: r for n, r in zip(p.names, H[k + '_R'])}, H[k + '_root']) for k in ('south', 'north')}; W = {k: hold.world(p, k, *P[k]) for k in P}
for me, sd in (('north', 'right'), ('south', 'right')):
    ot = 'south' if me == 'north' else 'north'; V, o = W[me]; U, q = W[ot]; N = hm.normals(U, p.quads); a, e, h = (o[p.j(sd + n)] for n in ('_arm', '_elbow', '_hand')); print(me, sd, 'shoulder', a.round(3), 'elbow', e.round(3), 'wrist', h.round(3), '| other: left shoulder', q[p.j('left_arm')].round(3), 'neck', q[p.j('neck')].round(3), 'head', q[p.j('head')].round(3)); t = cKDTree(U)
    for nm, A, B, ow in (('upper', a, e, sd + '_arm'), ('fore', e, h, sd + '_elbow')):
        m = np.nonzero(own == ow)[0]; s = (V[m] - A) @ (B - A) / ((B - A) @ (B - A)); d = hug.Field.exact(U, N, V[m]) * 1000
        for lo in np.arange(0, 1, .2):
            k = (s >= lo) & (s < lo + .2)
            if k.any(): i = m[k][d[k].argmin()]; j = t.query(V[i])[1]; print(f'   {nm} {lo:.1f}-{lo + .2:.1f}: gap {d[k].min():5.1f} mm at', V[i].round(3), 'over', own[j], U[j].round(3))
print('heads', {k: W[k][0][p.isHead].mean(0).round(3).tolist() for k in W})
