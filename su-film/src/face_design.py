"""Design an appealing fictional face: population average + a little individuality + measured proportions."""
import sys, json, numpy as np

L68 = '/home/user/google/gnm/gnm/shape/data/landmarks/head_sparse_68.txt'


def landmarks(path=L68):
    a = np.loadtxt(path); return a[:, ::2].astype(int), a[:, 1::2]


def extra(d):
    """Extra measuring points: neck sides, jaw corners, temples (vertex ids, right then left)."""
    T = d['template_vertex_positions'] * 1000; sk = d['vertex_groups'][list(d['vertex_group_names']).index('skin_exterior')] > .5; out = []
    for y, z0, z1 in ((178, -40, 30), (160, -40, 30), (222, 10, 60), (322, 20, 70), (243, 55, 95)):
        for sg in (-1, 1): k = np.nonzero(sk & (np.abs(T[:, 1] - y) < 5) & (T[:, 2] > z0) & (T[:, 2] < z1) & (T[:, 0] * sg > 0) & (np.abs(T[:, 0]) < 82))[0]; out.append(k[np.argmax(np.abs(T[k, 0]))])
    return np.array(out)


def features(p):
    """p: 68 landmarks + extra points, in mm (subject's right side has indices 36-41, x<0)."""
    q = np.moveaxis(p, -2, 0); d = lambda a, b: np.linalg.norm(q[a] - q[b], axis=-1); m = lambda *k: q[list(k)].mean(0); up = lambda a, b: q[a][..., 1] - q[b][..., 1]
    return dict(eye_w=(d(36, 39) + d(42, 45)) / 2, eye_h=(d(37, 41) + d(38, 40) + d(43, 47) + d(44, 46)) / 4, eye_tilt=(up(36, 39) + up(45, 42)) / 2, eye_gap=d(39, 42), brow_eye=(m(18, 19, 20)[..., 1] - m(37, 38)[..., 1] + m(23, 24, 25)[..., 1] - m(43, 44)[..., 1]) / 2,
                nose_w=d(31, 35), nose_l=up(27, 33), nose_tip=q[30][..., 2] - m(31, 35)[..., 2], bridge=q[27][..., 2] - m(39, 42)[..., 2], mouth_w=d(48, 54), lip_up=up(51, 62), lip_lo=up(66, 57), cheek=d(1, 15), jaw=d(4, 12), jaw_low=d(6, 10), chin=up(57, 8), philtrum=up(33, 51), face_l=up(27, 8), corner=(q[48][..., 1] + q[54][..., 1]) / 2 - q[62][..., 1], neck=d(68, 69), neck_lo=d(70, 71), gonion=d(72, 73), temple=d(74, 75), buccal=d(76, 77))


def design(d, base, target, tol=.35, lam=1.0, it=12):
    """Move identity `base` until the measured proportions hit base * target, staying as close as possible to it."""
    idx, w = landmarks(); ex = extra(d); idx = np.r_[idx, np.tile(ex[:, None], (1, idx.shape[1]))]; w = np.r_[w, np.tile(np.eye(1, w.shape[1]), (len(ex), 1))]; T = d['template_vertex_positions'].astype(np.float64); B = d['vertex_identity_basis'].astype(np.float64); BL = np.einsum('ilkc,lk->ilc', B[:, idx], w) * 1000; TL = np.einsum('lkc,lk->lc', T[idx], w) * 1000
    P = lambda x: TL + np.tensordot(x, BL, 1); f0 = features(P(base)); goal = {k: (f0[k] * v if not isinstance(v, tuple) else f0[k] + v[0]) for k, v in target.items()}; K = list(goal); x = base.copy()
    for _ in range(it):
        q = P(x); f = features(q); r = np.array([f[k] - goal[k] for k in K]); n = len(q); h = np.zeros((n * 3, n, 3)); i = np.arange(n * 3); h[i, i // 3, i % 3] = 1e-3; g = features(q[None] + h); J = np.array([(g[k] - f[k]) / 1e-3 for k in K]) @ BL.reshape(len(x), -1).T
        A = J.T @ J / tol ** 2 + lam * np.eye(len(x)); x = x + np.linalg.solve(A, -J.T @ r / tol ** 2 - lam * (x - base))
    return x, {k: (round(f0[k], 1), round(features(P(x))[k], 1), round(goal[k], 1)) for k in K}


if __name__ == '__main__':
    sys.path.insert(0, '/home/user/google/gnm'); from gnm.shape import gnm_numpy, semantic_sampler as ss
    raw, out = sys.argv[1:3]; z = np.load(raw + '/gnm_head.npz', allow_pickle=True); d = {k: z[k] for k in ('template_vertex_positions', 'vertex_identity_basis', 'vertex_groups', 'vertex_group_names', 'quads')}; s = ss.IdentitySampler(); rng = np.random.default_rng(11); X = {}
    for nm, gd in (('f', ss.Gender.FEMALE), ('m', ss.Gender.MALE)): X[nm] = np.asarray(s.sample_identity(gd, ss.Ethnicity.ASIAN, num_samples=400, rng=rng)).astype(np.float64)
    mu = {k: v.mean(0) for k, v in X.items()}; print({k: (np.linalg.norm(v), np.linalg.norm(X[k] - v, axis=1).mean().round(2)) for k, v in mu.items()})
    F = dict(eye_w=1.10, eye_h=1.22, eye_tilt=(.9,), eye_gap=.97, nose_w=.87, nose_tip=1.06, bridge=(1.6,), mouth_w=.96, lip_up=1.16, lip_lo=1.16, cheek=.955, jaw=.90, jaw_low=.84, chin=.93, philtrum=.88, face_l=.975, corner=(.9,), brow_eye=1.02, neck=.80, neck_lo=.82, gonion=.90, temple=.975, buccal=.94)
    Mm = dict(eye_w=1.09, eye_h=1.20, eye_tilt=(.8,), eye_gap=.97, nose_w=.87, nose_tip=1.07, bridge=(2.0,), mouth_w=.96, lip_up=1.10, lip_lo=1.10, cheek=.94, jaw=.90, jaw_low=.88, chin=.92, philtrum=.88, face_l=.95, corner=(.7,), brow_eye=.92, neck=.80, neck_lo=.80, gonion=.90, temple=.97, buccal=.93)
    ids, tag = [mu['f'], mu['m']], ['mean_f', 'mean_m']
    for nm, tg in (('f', F), ('m', Mm)):
        dev = X[nm] - mu[nm]; o = np.argsort(np.linalg.norm(dev, axis=1)); pick = o[40:200][rng.permutation(160)[:7]]
        for j, k in enumerate(np.r_[-1, pick]): b = mu[nm] + (0 if k < 0 else .55 * dev[k]); x, rep = design(d, b, tg); ids.append(x); tag.append(f'{nm}{j}'); print(tag[-1], rep if k < 0 else '')
    ids = np.array(ids); B = d['vertex_identity_basis']; V = d['template_vertex_positions'] + np.tensordot(ids, B, 1); np.savez(out, V=V.astype(np.float32), quads=d['quads'], ids=ids.astype(np.float32), tag=tag)
