"""Two soldiers standing in each other's arms, arranged after the photograph the director chose, with the bodies of two real people
(InterHuman recording) underneath: the southerner has his back to us, the northerner's face looks at us over his right shoulder; one hand
lies high on the back, one at the waist. Chests touch, a chin rests on a shoulder, and no surface is inside another.
python stand.py paths.json recording.pkl frame person_with_his_back_to_us out.npz [preview.jpg]   STAND='{json}' changes CFG"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, duet, hug, pair, hold, headmesh as hm
from scipy.optimize import least_squares
from body import rot, ex, ey, ez, rodr
from acts import leg, basis, hand_rest
TURN = pair.TURN
# spots of the hands: part of the other's spine, metres beside and above it, direction of the fingers, elbow from the shoulder, cloth under the palm (all as their owner sees them)
CFG = dict(keep=dict(south=.55, north=.45), lean=dict(south=5., north=5.), aside=.115, apart=.400, gap=.014, bow=dict(south=12., north=9.), neckp=dict(south=8., north=9.), helmet=dict(south=.036, north=.012), chin=.012, heads=.012,
           face=dict(south=(7., 5., -12.), north=(8., -12., 1.)), feet=dict(north=((.120, .05), (-.115, -.07)), south=((.120, -.06), (-.115, .05))), toe=dict(north=(16, -14), south=(18, -15)), bend=dict(south=.036, north=.008), rise=dict(north=.012, south=0.),
           curl=dict(north=(9, 12, 15, 20), south=(16, 18, 22, 26)),
           hands=dict(north=dict(right=('spine_3', -.080, .100, [.80, -.60, 0], [-.25, .02, .12], .034), left=('spine_2', .030, -.010, [-.92, .38, 0], [.14, -.24, .08], .034)), south=dict(right=('spine_3', -.080, .085, [.84, -.54, 0], [-.25, .02, .12], .034), left=('spine_2', .050, -.010, [-.94, .34, 0], [.14, -.24, .08], .034))),
           stiff=1., grid=.020, neck=(6., 7.), torso=(3., 3., 3.), ease=2.5, aim=dict(north=None, south=None))


def cfg(): c = {k: (dict(v) if isinstance(v, dict) else v) for k, v in CFG.items()}; [c[k].update(v) if isinstance(c.get(k), dict) else c.__setitem__(k, v) for k, v in json.loads(os.environ.get('STAND', '{}')).items()]; return c


def stance(p, R, root, who, c):
    """Both feet flat on the ground, one a little before the other, knees not quite straight."""
    J, j = p.J, p.j; out = dict(R)
    for i, sd in enumerate(('left', 'right')):
        dx, dz = c['feet'][who][i]; a = J[j(sd + '_foot')]; t = J[j(sd + '_toe_base')] - a; y = np.radians(c['toe'][who][i]); d = np.array([t[0] * np.cos(y) + t[2] * np.sin(y), t[1], t[2] * np.cos(y) - t[0] * np.sin(y)]); h = root + J[0]; A = np.array([h[0] + dx, a[1] + c['rise'][who], h[2] + dz]); out = leg(p, out, root, sd, A, A + [dx * .6, .5, .6], d)
    return out


def ease(R, k): t = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1)); w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / max(2 * np.sin(t), 1e-9); return rodr(w * t * k + 1e-12)
facing = lambda a: rot(ey, a[2] + 1e-6) @ rot(ez, -a[1] + 1e-6) @ rot(ex, a[0] + 1e-6)          # bent forward, tipped toward the left shoulder, turned to the left


def heads(p, R, root, face, share=.45):
    """The head looks where it should in the world; neck and head share the turn from the chest."""
    R = dict(R); G, _ = p.fk(R, root); c = G[p.j('spine_3')]; M = c.T @ facing(face); R['neck'] = ease(M, share); G, _ = p.fk(R, root); R['head'] = G[p.j('neck')].T @ facing(face); return R


def start(p, D, f, A, c):
    who = dict(south=A, north=1 - A); P = {k: D.pose(w, f) for k, w in who.items()}; w = [D.world(i, f, False)[2][p.j('spine_3')] for i in (A, 1 - A)]; u = (w[1] - w[0]) * [1, 0, 1]; Y = rot(ey, -np.degrees(np.arctan2(u[0], u[2])) + c.get('turn', 0.) + 1e-6); J = p.J; out = {}
    for k in P:
        R = dict(P[k][0]); h = Y @ R['hips']; h = TURN @ h if k == 'north' else h; yaw = np.degrees(np.arctan2(h[0, 2], h[2, 2])); q = c['keep'][k]
        for n in ('left_leg', 'right_leg', 'left_knee', 'right_knee', 'left_foot', 'right_foot', 'left_toe_base', 'right_toe_base'): R.pop(n, None)
        R['hips'] = rot(ey, np.clip(yaw, -14, 14) * q + 1e-6) @ rot(ex, c['lean'][k] + 1e-6)
        for n in ('spine_1', 'spine_2', 'spine_3'): R[n] = ease(R.get(n, np.eye(3)), q) @ rot(ex, (c['bow'][k] / 3 if k == 'south' else 0.) + 1e-6)
        x = np.array([c['aside'] * (.35 if k == 'south' else .65), J[0][1] - c['bend'][k] + c['rise'][k], -c['apart'] / 2]); root = x - J[0]; R = hold.relaxed(p, R, c['curl'][k]); R = heads(p, R, root, c['face'][k]); out[k] = (stance(p, R, root, k, c), root)
    return out


def swapped(p, path, c):
    """The pose the director picked: the one whose back we saw becomes the boy, the one whose face we saw the teacher. Spines keep a part of their bend, heads look where they should."""
    H = np.load(path); P = {}
    for k, o in (('south', 'north'), ('north', 'south')):
        R = {n: r.astype(float) for n, r in zip(p.names, H[o + '_R'])}; root = H[o + '_root'].astype(float); q = c['keep'][k]
        for n in ('spine_1', 'spine_2', 'spine_3'): R[n] = ease(R[n], q)
        R = hold.relaxed(p, R, c['curl'][k]); R = heads(p, R, root, c['face'][k]); P[k] = (stance(p, R, root, k, c) if c.get('feetnew') else R, root)
    return P


def shell(p, k, c): h = c['helmet'].get(k, 0.); y = p.V[:, 1] - p.V[p.isHead][:, 1].max(); return np.where(p.isHead, h * np.clip((y + .128) / .012, 0, 1), 0.)


class Rest:
    """The elder leans in until the chests meet and his chin lies on the other's shoulder; the boy stays as he is."""
    def __init__(s, p, c):
        s.p, s.c = p, c; n = p.own; s.own = n; V = p.V; s.N0 = hm.normals(V, p.quads); arm = np.array(['shoulder' in x for x in n]); far = np.array([any(q in x for q in ('_arm', 'elbow', 'hand')) for x in n]); s.trunk = np.nonzero(~arm & ~far & ~p.isHead & (V[:, 2] > -.02) & (V[:, 1] > .70))[0][::3]; s.arm = np.nonzero(arm & ~p.isHead)[0][::3]; hd = np.nonzero(p.isHead & (np.linalg.norm(V - V[p.isHead].mean(0), axis=1) < .16))[0]; h = V[hd]; zf = h[:, 2].max(); fr = (h[:, 2] > zf - .050) & (np.abs(h[:, 0]) < .022); lowest = np.sort(h[fr, 1])[:12].mean(); s.chin = hd[fr & (h[:, 1] < lowest + .022)]; s.head = hd[::4]; s.jaw = hd[(h[:, 1] < lowest + .040)][::2]
    def solve(s, P, me='north', log=print, arms=False, n=40):
        """Hips, back, neck and head of one man settle against the other: the chests meet, the head finds room beside the other's, the neck stays a neck."""
        p, c = s.p, s.c; ot = 'south' if me == 'north' else 'north'; T = TURN if me == 'north' else np.eye(3); Vo = hold.world(p, ot, *P[ot])[0]; No = hm.normals(Vo, p.quads); m = np.ones(len(Vo), bool) if arms else ~np.array([any(q in x for q in ('_arm', 'elbow', 'hand')) for x in s.own]); F = hug.Field((Vo + No * shell(p, ot, c)[:, None])[m], No[m], (-.36, .74, -.38), (.36, 1.88, .38), .011); R0, r0 = P[me]; ids = np.concatenate([s.trunk, s.arm, s.head, s.jaw, s.chin]); cut = np.cumsum([0, len(s.trunk), len(s.arm), len(s.head), len(s.jaw), len(s.chin)]); w = p.w[:, ids].astype(float); off = s.N0[ids] * shell(p, me, c)[ids, None]; D = np.degrees; goal = facing(c['face'][me])
        turn3 = lambda a: rot(ey, a[2] + 1e-6) @ rot(ez, -a[1] + 1e-6) @ rot(ex, a[0] + 1e-6)
        prior = np.r_[0, 0, 0, 0, 0, c['bow'][me], 0, 0, c['neckp'][me], 0, 0, 5, 0, 0]; sig = np.array(c.get('sig', [.03, .08, 3, 3, 4, 6, 4, 4, 6, 6, 9, 5, 5, 9]), float)      # x, z (m); hips lean, side, turn; back bend, side, twist; neck; head (degrees)
        def pose(x):
            R = dict(R0); root = r0 + [x[0], 0, x[1]]; R['hips'] = R0['hips'] @ turn3(x[2:5]); q = turn3(x[5:8] / 3)
            for a in ('spine_1', 'spine_2', 'spine_3'): R[a] = R0[a] @ q
            R['neck'], R['head'] = turn3(x[8:11]), turn3(x[11:14]); return R, root
        def res(x, full=False):
            R, root = pose(x); G, o = p.fk(R, root); V = p.skin(p.V[ids] + off, w, G, o) @ T; d = F(V); t, a, h, j, k = (d[cut[i]:cut[i + 1]] for i in range(5)); e = D(hold.carriage(goal.T @ G[p.j('head')]))
            if full: return dict(trunk=t, arm=a, head=h, jaw=j, chin=k, car=D(hold.carriage(G[p.j('spine_3')].T @ G[p.j('head')])), off=e, chest=D(hold.carriage(G[p.j('spine_3')])))
            z = np.sort(t)[:60]; q = np.sort(k)[:12]
            return np.concatenate([(x - prior) / sig * .8, np.maximum(c['gap'] - t, 0) / .002 * .3, (z - c['gap']) / .005 * .25, np.maximum(.010 - a, 0) / .003 * .2, np.maximum(c['heads'] - h, 0) / .0015 * .5, np.maximum(.010 - j, 0) / .0015 * .4, np.maximum(q - c['chin'] - c.get('chinup', .020), 0) / .010 * c.get('chinw', .4) * (me == 'north'), e / 6.])
        X = least_squares(res, prior, method='trf', x_scale=sig, max_nfev=n, diff_step=1e-3); r = res(X.x, True); R, root = pose(X.x); P = dict(P); P[me] = (stance(p, R, root, me, c), root); log(me, 'settled: cost', round(X.cost, 1), 'moved cm', (X.x[:2] * 100).round(1), 'hips', X.x[2:5].round(0), 'back', X.x[5:8].round(0), 'neck', X.x[8:11].round(0), 'head', X.x[11:14].round(0), '| nearest mm', {k: round(float(v.min()) * 1000, 1) for k, v in r.items() if k not in ('car', 'off', 'chest')}, 'chest', r['chest'].round(0), 'head on chest', r['car'].round(0), 'off target', r['off'].round(0)); return P


def lay(p, P, k, sd, c, n=40, log=print):
    """One hand laid on the other's back: arm, wrist and every finger are solved so that palm and pads rest on the cloth and nothing sinks in."""
    q = c['hands'][k][sd]; o_ = 'south' if k == 'north' else 'north'; sg = 1 if sd == 'left' else -1; w0, e0, f0, n0 = hold.targets(p, P, c)[k][sd]; R0, root = P[k]; T = TURN if k == 'north' else np.eye(3); rest = hand_rest(p, sd); B0 = basis(f0, n0) @ rest.T; own = p.own; N0 = hm.normals(p.V, p.quads); Vo = hold.world(p, o_, *P[o_])[0]; No = hm.normals(Vo, p.quads); hand = np.array([x.startswith(sd + '_hand') for x in own]); fore = np.nonzero(own == sd + '_elbow')[0][::3]; uppr = np.nonzero(own == sd + '_arm')[0][::4]; hi = np.nonzero(hand)[0]; u = rest[:, 1]; soft = N0[hi] @ -u
    G, o = p.fk(R0, root); a = (o[p.j(sd + '_arm')] @ T); m = w0 @ T; lo, up = np.minimum(a, m) - .30, np.maximum(a, m) + .30; F = hug.Field(Vo + No * shell(p, o_, c)[:, None], No, lo, up, .008); bone = own[hi]; palm = (bone == sd + '_hand') & (soft > .55); pads = {(f, j): (bone == f'{sd}_hand_{f}_{j}') & (soft > .35) for f in hug.FING for j in (1, 2, 3)}; th = [np.array([b == f'{sd}_hand_thumb_{j}' for b in bone]) for j in (1, 2, 3)]; ax = np.array([.70, 0, .71 * sg]); off = c.get('cloth', .0115)
    tj = p.J[p.j(f'{sd}_hand_thumb_2')] - p.J[p.j(f'{sd}_hand_thumb_1')]; tj /= np.linalg.norm(tj); mj = p.J[p.j(f'{sd}_hand_middle_2')] - p.J[p.j(f'{sd}_hand_middle_1')]; mj /= np.linalg.norm(mj); tax = np.cross(tj, mj); tax /= np.linalg.norm(tax); PR = np.radians(np.array(c['curl'][k], float) * .8); sh0 = R0.get(sd + '_shoulder', np.eye(3))
    def pose(x):
        B = rodr(x[3:6] + 1e-12) @ B0; R = dict(R0); R[sd + '_shoulder'] = sh0 @ rodr(x[23:26] + 1e-12); R = p.reach(R, sd, w0 + x[:3], e0 + x[6:9], root, B)
        for i, f in enumerate(hug.FING):
            a, b, s_ = x[9 + 3 * i:12 + 3 * i]
            for j, v in ((1, a), (2, b), (3, .62 * b)): R[f'{sd}_hand_{f}_{j}'] = rot(ax, np.degrees(v) + 1e-6) @ (rot(u, np.degrees(s_) + 1e-6) if j == 1 else np.eye(3))
        R[f'{sd}_hand_thumb_1'] = rot(tax, np.degrees(x[21]) + 1e-6); R[f'{sd}_hand_thumb_2'] = rot(np.cross(tj, u), np.degrees(x[22]) + 1e-6); return R
    def res(x, full=False):
        R = pose(x); G, o = p.fk(R, root); sk = lambda i: p.skin(p.V[i], p.w[:, i].astype(float), G, o) @ T; d, df, du = F(sk(hi)), F(sk(fore)), F(sk(uppr)); a, b, w = (o[p.j(sd + n_)] for n_ in ('_arm', '_elbow', '_hand')); f = (w - b) / np.linalg.norm(w - b); m = o[p.j(sd + '_hand_middle_1')] - w; m = m / np.linalg.norm(m); wb = np.degrees(np.arccos(np.clip(f @ m, -1, 1)))
        if full: return dict(R=R, d=d, wrist=wb, elbow=np.degrees(np.arccos(np.clip((b - a) @ f / np.linalg.norm(b - a), -1, 1))), fore=df, upper=du, miss=np.linalg.norm(w - w0 - x[:3]))
        out = [x[:3] / .03 * .7, x[3:6] / .30 * .7, x[6:9] / .10 * .4, (x[9:21:3] - .3 * PR) / .5 * .5, (x[10:21:3] - PR) / .5 * .5, x[11:21:3] / .10 * .7, x[21:23] / .35 * .6, x[23:26] / np.radians(15) * .5, np.maximum(off - .0025 - d, 0) / .0012 * .45, np.maximum(.022 - df, 0) / .003 * .5, np.maximum(.020 - du, 0) / .003 * .5, np.maximum(np.sort(df)[: len(df) // 4] - .026, 0) / .014 * c.get('hug', .22), np.maximum(np.sort(du)[: len(du) // 5] - .030, 0) / .022 * c.get('hug', .22), [max(wb - 20., 0) / 4., np.linalg.norm(w - w0 - x[:3]) / .004]]
        out.append((np.sort(d[palm])[: palm.sum() * 2 // 3] - off) / .006 * (5. / np.sqrt(palm.sum())))
        for g in pads.values(): out.append((np.sort(d[g])[: max(g.sum() // 2, 3)] - off) / .004 * (1.6 / np.sqrt(max(g.sum() // 2, 3))))
        for g in th[1:]: t = np.sort(d[g])[: max(g.sum() // 5, 3)]; out.append((t - off) / .006 * (1. / np.sqrt(len(t))))
        return np.concatenate([np.ravel(t) for t in out])
    x = np.zeros(26); x[9:21:3], x[10:21:3] = .3 * PR, PR; S = least_squares(res, x, method='trf', x_scale=np.r_[[.02] * 3, [.2] * 3, [.05] * 3, [.3, .3, .08] * 4, [.2] * 2, [.1] * 3], max_nfev=n, diff_step=1e-4); r = res(S.x, True); d = r['d'] * 1000
    log(f'{k:5s} {sd:5s} cost {S.cost:7.1f} moved cm {(S.x[:3] * 100).round(1)} turned {np.degrees(S.x[3:6]).round(0)} deepest {d.min():.1f} palm {np.median(d[palm]):.1f} pads', [round(float(np.percentile(d[pads[(f, j)]], 20)), 1) for f in hug.FING for j in (1, 3)], f"wrist {r['wrist']:.0f} elbow {r['elbow']:.0f} forearm {r['fore'].min() * 1000:.0f} upper {r['upper'].min() * 1000:.0f} short {r['miss'] * 1000:.0f} mm"); P = dict(P); P[k] = (r['R'], root); return P


def save(p, P, path):
    out = {}
    for k in P: V, o = hold.world(p, k, *P[k])[:2]; G = p.fk(*P[k])[0]; out |= {k + '_R': np.array([P[k][0].get(n, np.eye(3)) for n in p.names]), k + '_root': P[k][1], k + '_V': V, k + '_G': np.einsum('ij,njk->nik', TURN, G) if k == 'north' else G, k + '_o': o}
    np.savez(path, **out); return {k: (out[k + '_V'],) for k in P}


if __name__ == '__main__':
    sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import ihload
    say = lambda *a: print(*a, flush=True); Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = cfg(); D = duet.Duet(p, ihload.load(sys.argv[2])); t = time.time(); P = start(p, D, int(sys.argv[3]), int(sys.argv[4]), c); rest = Rest(p, c); P = hold.hands(p, P, c)
    for me in c.get('order', ('north',)): P = rest.solve(P, me, say)
    say(round(time.time() - t), 's'); P = hold.hands(p, P, c)
    for rnd in range(int(os.environ.get('LAY', 2))):
        for k, sd in (('south', 'left'), ('north', 'right'), ('north', 'left'), ('south', 'right')): P = lay(p, P, k, sd, c, 26 if rnd else 34, say)
        if rnd == 0 and c.get('again'): P = rest.solve(P, 'north', say, True, 14)
        say(round(time.time() - t), 's')
    W_ = save(p, P, sys.argv[5]); say('angles', {k: {q: v[q] for q in ('head_on_chest', 'spine', 'elbow_l', 'elbow_r', 'knee_l', 'knee_r')} for k, v in hold.angles(p, P).items()})
    for a, b in (('south', 'north'), ('north', 'south')): d = hug.Field.exact(W_[b][0], hm.normals(W_[b][0], p.quads), W_[a][0]) * 1000; say(a, 'inside the other: deepest', round(max(0, -float(d.min())), 1), 'mm, points', int((d < -.3).sum()))
    if len(sys.argv) > 6: hold.picture(sys.argv[6], W_, p, views=((180, 2), (145, 6), (215, 6), (90, 6), (270, 6), (0, 6)), at=(0, 1.22, 0), span=1.25, size=(360, 460))
    say('FINISHED')
