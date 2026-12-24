"""cradle.py in.npz out.npz who side '{"spot":[dx,dy],"f":[..],"el":[..],"th":..}' [out.jpg]
One hand laid on the other man's head: arm, wrist and every finger are solved so that palm and pads rest on the hair and nothing sinks in."""
import os, sys, json, numpy as np; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, hold, hug, pair, headmesh as hm
from scipy.optimize import least_squares
from acts import basis, hand_rest
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = hold.cfg(); H = np.load(sys.argv[1]); P = {k: ({n: r for n, r in zip(p.names, H[k + '_R'])}, H[k + '_root'].astype(float)) for k in ('south', 'north')}; k, sd = sys.argv[3:5]; q = json.loads(sys.argv[5]); o_ = 'south' if k == 'north' else 'north'; sg = 1 if sd == 'left' else -1
hs = c['hands'][k]; hs[sd] = (q.get('part', 'head'), *q['spot'], q['f'], q['el'], q.get('th', .040)); w0, e0, f0, n0 = hold.targets(p, P, c)[k][sd]; R0, root = P[k]; T = hold.TURN if k == 'north' else np.eye(3); rest = hand_rest(p, sd); B0 = basis(f0, n0) @ rest.T
own = np.array(p.names)[p.w.argmax(0)]; N0 = hm.normals(p.V, p.quads); Vo = hold.world(p, o_, *P[o_])[0]; hand = np.array([x.startswith(sd + '_hand') for x in own]); fore = np.nonzero(own == sd + '_elbow')[0][::4]; hi = np.nonzero(hand)[0]; u = rest[:, 1]; soft = N0[hi] @ -u
lo, up = Vo[p.isHead].min(0) - .10, Vo[p.isHead].max(0) + .10; lo[1] -= .12; F = hug.Field(Vo, hm.normals(Vo, p.quads), lo, up, .005)
bone = own[hi]; palm = (bone == sd + '_hand') & (soft > .55); pads = {(f, j): (bone == f'{sd}_hand_{f}_{j}') & (soft > .35) for f in hug.FING for j in (1, 2, 3)}; th = [np.array([b == f'{sd}_hand_thumb_{j}' for b in bone]) for j in (1, 2, 3)]; ax = np.array([.70, 0, .71 * sg]); hair = q.get('hair', .0065); base = {n: R0[n] for n in R0 if n.startswith(sd + '_hand_')}
tj = p.J[p.j(f'{sd}_hand_thumb_2')] - p.J[p.j(f'{sd}_hand_thumb_1')]; tj /= np.linalg.norm(tj); mj = p.J[p.j(f'{sd}_hand_middle_2')] - p.J[p.j(f'{sd}_hand_middle_1')]; mj /= np.linalg.norm(mj); tax = np.cross(tj, mj); tax /= np.linalg.norm(tax)
PR = np.radians([10., 14., 18., 22.]); arms = [f'{sd}_{n}' for n in ('shoulder', 'arm', 'elbow', 'hand')]
def pose(x):
    B = body.rodr(x[3:6] + 1e-12) @ B0; R = p.reach(dict(R0), sd, w0 + x[:3], e0 + x[6:9], root, B)
    for i, f in enumerate(hug.FING):
        a, b, s = x[9 + 3 * i:12 + 3 * i]
        for j, v in ((1, a), (2, b), (3, .62 * b)): R[f'{sd}_hand_{f}_{j}'] = body.rot(ax, np.degrees(v) + 1e-6) @ (body.rot(u, np.degrees(s) + 1e-6) if j == 1 else np.eye(3))
    R[f'{sd}_hand_thumb_1'] = body.rot(tax, np.degrees(x[21]) + 1e-6); R[f'{sd}_hand_thumb_2'] = body.rot(np.cross(tj, u), np.degrees(x[22]) + 1e-6); return R
def res(x, full=False):
    R = pose(x); G, o = p.fk(R, root); v = p.skin(p.V[hi], p.w[:, hi].astype(float), G, o) @ T; d = F(v); a, b, w = (o[p.j(sd + n)] for n in ('_arm', '_elbow', '_hand')); f = (w - b) / np.linalg.norm(w - b); m = o[p.j(sd + '_hand_middle_1')] - w; m = m / np.linalg.norm(m); wb = np.degrees(np.arccos(np.clip(f @ m, -1, 1))); vf = p.skin(p.V[fore], p.w[:, fore].astype(float), G, o) @ T; df = F(vf)
    if full: return dict(R=R, d=d, wrist=wb, elbow=np.degrees(np.arccos(np.clip((b - a) @ f / np.linalg.norm(b - a), -1, 1))), fore=df)
    out = [x[:3] / .03 * .7, x[3:6] / .35 * .7, x[6:9] / .10 * .5, (x[9:21:3] - .3 * PR) / .5 * .5, (x[10:21:3] - PR) / .5 * .5, x[11:21:3] / .10 * .7, x[21:23] / .35 * .6, np.maximum(hair - .0025 - d, 0) / .0012 * .45, np.maximum(.024 - df, 0) / .004 * .5, [max(wb - 24., 0) / 5.]]
    out.append((np.sort(d[palm])[: palm.sum() * 2 // 3] - hair) / .006 * (5. / np.sqrt(palm.sum())))
    for z, g in pads.items(): out.append((np.sort(d[g])[: max(g.sum() // 2, 3)] - hair) / .004 * (1.6 / np.sqrt(max(g.sum() // 2, 3))))
    for g in th[1:]: t = np.sort(d[g])[: max(g.sum() // 5, 3)]; out.append((t - hair) / .006 * (1. / np.sqrt(len(t))))
    return np.concatenate([np.ravel(t) for t in out])
x = np.zeros(23); x[9:21:3], x[10:21:3] = .3 * PR, PR; S_ = least_squares(res, x, method='trf', x_scale=np.r_[[.02] * 3, [.2] * 3, [.05] * 3, [.3, .3, .08] * 4, [.2] * 2], max_nfev=int(q.get('n', 40)), diff_step=1e-4); r = res(S_.x, True)
print('cost', round(S_.cost, 1), 'moved cm', (S_.x[:3] * 100).round(1), 'turned', np.degrees(S_.x[3:6]).round(0), 'curls', np.degrees(S_.x[9:21]).round(0), 'thumb', np.degrees(S_.x[21:23]).round(0)); d = r['d'] * 1000
print('deepest', round(float(d.min()), 1), 'mm | palm', round(float(np.median(d[palm])), 1), '| pads', {f: [round(float(np.percentile(d[pads[(f, j)]], 20)), 1) for j in (1, 2, 3)] for f in hug.FING}, '| wrist', round(float(r['wrist'])), 'elbow', round(float(r['elbow'])), '| forearm nearest', round(float(r['fore'].min() * 1000), 1))
P[k] = (r['R'], root); W = {i: hold.world(p, i, *P[i]) for i in P}; G_ = {i: p.fk(*P[i])[0] for i in P}; out = {}
for i in P: out |= {i + '_R': np.array([P[i][0].get(n_, np.eye(3)) for n_ in p.names]), i + '_root': P[i][1], i + '_V': W[i][0], i + '_G': np.einsum('ij,njk->nik', hold.TURN, G_[i]) if i == 'north' else G_[i], i + '_o': W[i][1]}
np.savez(sys.argv[2], **out); print('unchanged other man', bool(np.allclose(out[o_ + '_V'], H[o_ + '_V'], atol=1e-4)))
if len(sys.argv) > 6: import pairview, cv2; I = pairview.look(out, ['222,8,.60,.10,.98,.04', '265,10,.60,.10,.98,.04', '180,10,.60,.10,.98,.04', '130,20,.60,.10,.98,.04'], (560, 600)); cv2.imwrite(sys.argv[6], np.vstack([np.hstack(I[:2]), np.hstack(I[2:])]), [1, 90])
