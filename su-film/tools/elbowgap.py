"""elbowgap.py pose.npz   plain numbers for the sheet: penetration, how near each elbow is to a body, joint angles"""
import sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src'); import body, hug, hold, headmesh as hm
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[1]); own = p.own; P = {k: ({n: r for n, r in zip(p.names, H[k + '_R'])}, H[k + '_root']) for k in ('south', 'north')}; V = {k: H[k + '_V'].astype(float) for k in P}
print('height', round(float(np.ptp(p.V[:, 1])), 3)); trunk = np.isin(own, ['hips', 'spine_1', 'spine_2', 'spine_3', 'left_shoulder', 'right_shoulder', 'neck', 'left_leg', 'right_leg']) & ~p.isHead
for k in P:
    o = 'south' if k == 'north' else 'north'; d = hug.Field.exact(V[o], hm.normals(V[o], p.quads), V[k]) * 1000; print(k, 'deepest inside the other', round(max(0, -float(d.min())), 1), 'mm')
    for sd in ('left', 'right'):
        el = np.isin(own, [sd + '_elbow', sd + '_arm']) & (np.linalg.norm(p.V - p.J[p.j(sd + '_elbow')], axis=1) < .055); me = hug.Field.exact(V[k][trunk], hm.normals(V[k], p.quads)[trunk], V[k][el]) * 1000; print('  ', sd, 'elbow: from the other body', round(float(d[el].min())), 'mm, from own trunk', round(float(me.min())), 'mm')
print(hold.angles(p, P))
