"""Find open-arm poses from which both men can close the embrace without an arm passing through the other. opensearch.py pose.npz out.npz"""
import sys, json, time, itertools, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src'); import body, uniform, hug, headmesh as hm
Q = json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[1]); T = np.diag([-1., 1., -1.]); own = np.array(p.names)[p.w.argmax(0)]
R = {k: {n: r for n, r in zip(p.names, H[k + '_R'])} for k in ('south', 'north')}; root = {k: H[k + '_root'] for k in R}; fr = list(range(22, 60, 3)) + [59]
arm = {sd: np.nonzero(np.array([n.startswith(sd) and any(q in n for q in ('arm', 'elbow', 'hand')) for n in own]) & ~p.isHead)[0][::9] for sd in ('left', 'right')}
def verts(k, op):
    out = []
    A = uniform.approach(p, k, R[k], root[k], (22, 14, 26), op=op)
    for f in fr: G, o = p.fk(*A[f]); out.append((G, o))
    return out
def full(k, op): return [p.verts(*a) @ (T if k == 'north' else np.eye(3)) for a in verts(k, op)]
def armv(k, op): return [{sd: p.skin(p.V[i], p.w[:, i].astype(float), *a) @ (T if k == 'north' else np.eye(3)) for sd, i in arm.items()} for a in verts(k, op)]
base = {k: json.loads(json.dumps(uniform.OPEN[k])) for k in R}; t = time.time()
if 'open' in H: base = json.loads(str(H['open']))
for rnd in range(2):
    for me, ot in (('north', 'south'), ('south', 'north')):
        B = full(ot, base[ot]); N = [hm.normals(v, p.quads) for v in B]; best = {}
        for x, y, z, lag in itertools.product((.42, .54, .64), (.62, .85, 1.08, 1.30), (.20, .36), (.15, .40)):
            op = dict(left=(x, y, z, .60), right=(x, y, z, .60), lag=lag, hold=base[me]['hold']); A = armv(me, op)
            for sd in arm:
                d = min(float(hug.Field.exact(b[::3], n[::3], a[sd]).min()) for a, b, n in zip(A, B, N)); best.setdefault((sd, lag), []).append((d, (x, y, z, .60)))
            if time.time() - t > 250: break
        s = {lag: min(max(best[(sd, lag)])[0] for sd in arm) for lag in (.15, .40) if all((sd, lag) in best for sd in arm)}; lag = max(s, key=s.get); base[me] = dict(left=max(best[('left', lag)])[1], right=max(best[('right', lag)])[1], lag=lag, hold=base[me]['hold']); print(rnd, me, 'closest', {sd: round(max(best[(sd, lag)])[0] * 1000, 1) for sd in arm}, base[me], round(time.time() - t), 's', flush=True)
np.savez(sys.argv[2], **{k: H[k] for k in H.files if k != 'open'}, open=json.dumps(base))
