"""Fit GNM head motion and expression to measured landmarks (Gauss-Newton, whole clip at once).

usage: perf_fit.py gnm_head.npz glr_metadata.json perf_dir W H f0 f1 out.npz
The result drives a fictional face: only expression, head pose and gaze are kept.
"""
import sys, os, json, time, glob, numpy as np
from scipy.linalg import cho_factor, cho_solve


def rodr(w):
    t = np.sqrt(np.maximum((w ** 2).sum(-1), 1e-16)); k = w / t[..., None]; K = np.zeros(w.shape[:-1] + (3, 3)); K[..., 0, 1], K[..., 0, 2], K[..., 1, 0], K[..., 1, 2], K[..., 2, 0], K[..., 2, 1] = -k[..., 2], k[..., 1], k[..., 2], -k[..., 0], -k[..., 1], k[..., 0]
    s, c = np.sin(t)[..., None, None], np.cos(t)[..., None, None]; return np.eye(3) + s * K + (1 - c) * (K @ K)


def rlog(R):
    c = np.clip((np.trace(R, axis1=-2, axis2=-1) - 1) / 2, -1, 1); a = np.arccos(c); v = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1); s = 2 * np.sin(a)[..., None]; return np.where(np.abs(s) > 1e-6, v / np.where(np.abs(s) > 1e-6, s, 1) * a[..., None], v / 2)


class Model:
    """GNM head restricted to a set of vertices."""
    def __init__(s, npz, idx):
        d = np.load(npz, allow_pickle=True) if isinstance(npz, str) else npz; s.idx = np.asarray(idx); s.T = d['template_vertex_positions'][s.idx].astype(np.float64); s.I = d['vertex_identity_basis'][:, s.idx].astype(np.float64); s.E = d['expression_basis'][:, s.idx].astype(np.float64)
        s.J, s.JI, s.par, s.w = d['template_joint_positions'].astype(np.float64), d['joint_identity_basis'].astype(np.float64), d['joint_parent_indices'], d['skinning_weights'][:, s.idx].astype(np.float64); s.PC = d['pose_correctives_regressor'].reshape(36, -1, 3)[:, s.idx].astype(np.float64)
    def world(s, id_, R, t):
        J = s.J + np.einsum('i,ijk->jk', id_, s.JI); G, o = [], []
        for j in range(4):
            p = s.par[j]
            if p < 0: G.append(R[j]); o.append(J[j] + t)
            else: G.append(G[p] @ R[j]); o.append(G[p] @ (J[j] - J[p]) + o[p])
        return J, np.array(G), np.array(o)
    def verts(s, id_, ex, R, t, parts=False):
        J, G, o = s.world(id_, R, t); P = s.T + np.tensordot(id_, s.I, 1) + np.tensordot(ex, s.E, 1) + np.tensordot((R - np.eye(3)).ravel(), s.PC, 1); A = np.einsum('jv,jab->vab', s.w, G); off = np.einsum('jv,ja->va', s.w, o - np.einsum('jab,jb->ja', G, J)); X = np.einsum('vab,vb->va', A, P) + off; return (X, A) if parts else X


def solve(npz, meta, pdir, W, H, f0, f1, out):
    T0 = time.time(); log = lambda *a: print(f'[{time.time()-T0:5.1f}s]', *a, flush=True); d = np.load(npz, allow_pickle=True); idx = np.array(json.load(open(meta))['signatures'][0]['tasks'][0]['landmarks']['landmark_indices']); M = Model(d, idx)
    frames, Y, S = [], [], []
    for f in range(f0, f1):
        p = next((q for q in (f'{pdir}/lm{f:04d}.npz', f'{pdir}/f{f:04d}.npz') if os.path.exists(q)), None)
        if p: q = np.load(p); frames.append(f); Y.append(q['lm']); S.append(q['sig'])
    Y, S = np.array(Y, np.float64), np.array(S, np.float64); S = np.broadcast_to(S if S.ndim == 3 else S[..., None], Y.shape); n = len(frames); seeds = [np.load(p) for p in sorted(glob.glob(pdir + '/f0*.npz') + glob.glob(pdir + '/gmr*.npz')) if 'identity' in np.load(p).files]; log('frames', n, 'seed frames', len(seeds), 'sigma px median', np.median(S).round(2))
    fl = np.hypot(W, H) / (2 * np.tan(np.radians(30))); c = np.array([W / 2, H / 2]); id_ = np.mean([s['identity'] for s in seeds], 0).astype(np.float64); e0, r0, t0 = (np.mean([s[k] for s in seeds], 0).astype(np.float64) for k in ('expression', 'rotations', 'translation'))
    g = dict(zip(d['vertex_group_names'], d['vertex_groups'])); eye = (g['left_eye'][idx] + g['right_eye'][idx]) > .5 if 'left_eye' in g else np.zeros(len(idx), bool); log('landmarks on eyeballs', int(eye.sum()))
    ex, R, t = np.tile(e0 * .5, (n, 1)), np.tile(rodr(r0), (n, 1, 1, 1)), np.tile(t0, (n, 1)); nE = 383; k_lm = 1 / 5.; dof = nE + 15          # neighbouring landmarks are correlated: count about one in five
    prior = np.r_[np.full(nE, 1.), np.array([.15] * 3 + [.35] * 3 + [.25] * 6) ** -2. * np.r_[np.zeros(3), np.ones(9)], np.zeros(3)]
    def project(X, fl): return fl * X[:, :2] / X[:, 2:] + c
    def lin(i, id_, fl, want_id=False):
        X, A = M.verts(id_, ex[i], R[i], t[i], True); p = project(X, fl); r = (p - Y[i]) / S[i]; q = np.minimum(1, 3 / np.maximum(np.linalg.norm(r, axis=1), 1e-9)); w = np.sqrt(k_lm * q)[:, None] / S[i]; D = np.zeros((len(X), 2, 3)); D[:, 0, 0] = D[:, 1, 1] = fl / X[:, 2]; D[:, :, 2] = -fl * X[:, :2] / X[:, 2:] ** 2; DA = np.einsum('vab,vbc->vac', D, A)
        Je = np.einsum('vab,evb->vae', DA, M.E); Jp = np.zeros((len(X), 2, 15)); h = 1e-4
        for j in range(4):
            for a in range(3): v = np.zeros(3); v[a] = h; R2 = R[i].copy(); R2[j] = R2[j] @ rodr(v); Jp[:, :, j * 3 + a] = np.einsum('vab,vb->va', D, (M.verts(id_, ex[i], R2, t[i]) - X) / h)
        Jp[:, :, 12:] = D; J = np.concatenate([Je, Jp], 2) * w[..., None]; res = ((p - Y[i]) * w).reshape(-1); J = J.reshape(-1, dof)
        if not want_id: return J, res
        Ji = np.einsum('vab,ivb->vai', DA, M.I); hh = 1e-3
        dj = np.einsum('vab,ivb->vai', D, np.stack([0 * X] * 0 + [(M.verts(id_ * 0 + id_, ex[i], R[i], t[i]) * 0)] * 1)) if False else 0
        Jf = ((p - c) / fl)[..., None]; return J, res, np.concatenate([Ji, Jf], 2).reshape(len(X), 2, -1) * w[..., None]
    def step(i, dx): ex[i] += dx[:nE]; t[i] += dx[nE + 12:]; R[i] = R[i] @ rodr(dx[nE:nE + 12].reshape(4, 3))
    def pr_res(i): return np.r_[ex[i], rlog(R[i]).reshape(-1), np.zeros(3)]
    def rms(sel, fl): return np.mean([np.sqrt(np.mean((project(M.verts(id_, ex[i], R[i], t[i]), fl)[~eye] - Y[i][~eye]) ** 2)) for i in sel])
    key = np.unique(np.linspace(0, n - 1, min(n, 28)).astype(int))
    # rigid pose first, then everything on key frames with a shared face and lens
    for it in range(6):
        for i in key: J, r = lin(i, id_, fl); a = slice(nE, dof); step(i, np.r_[np.zeros(nE), np.linalg.solve(J[:, a].T @ J[:, a] + np.diag(prior[a]) + 1e-6 * np.eye(15), -J[:, a].T @ r - prior[a] * pr_res(i)[a])])
    log('rigid rms px', rms(key, fl).round(2)); lam_id = 1.
    for it in range(9):
        Hii, bi, st = np.diag(np.r_[np.full(253, lam_id), (1 / (.25 * fl)) ** 2]), np.r_[-lam_id * id_, 0.], []
        for i in key:
            J, r, Ji = lin(i, id_, fl, True); Ji = Ji.reshape(len(r), -1); Hh = J.T @ J + np.diag(prior + 1e-6); b = -J.T @ r - prior * pr_res(i); F = cho_factor(Hh); C = J.T @ Ji; X = cho_solve(F, C); Hii += Ji.T @ Ji - C.T @ X; bi += -Ji.T @ r - X.T @ b; st.append((i, F, b, C))
        di = np.linalg.solve(Hii, bi)
        for i, F, b, C in st: step(i, cho_solve(F, b - C @ di))
        id_ = id_ + di[:-1]; fl = fl + float(np.clip(di[-1], -.15 * fl, .15 * fl))
    log('key frames rms px', rms(key, fl).round(2), 'lens px', round(fl), 'fov', round(np.degrees(2 * np.arctan(np.hypot(W, H) / 2 / fl)), 1))
    for i in range(n): j = key[np.argmin(abs(key - i))]; ex[i], R[i], t[i] = ex[j].copy(), R[j].copy(), t[j].copy()
    # full clip: temporal acceleration penalty measured on the visible surface
    sub = np.unique(idx[::2]); Es = M.E[:, ::2].reshape(nE, -1); K = Es @ Es.T
    def accel(sig): wE = K / sig ** 2 / len(sub) * 3 + np.eye(nE) * .02; W_ = np.zeros((dof, dof)); W_[:nE, :nE] = wE; W_[range(nE, dof), range(nE, dof)] = np.r_[np.full(6, (1 / .0028) ** 2), np.full(6, (1 / .02) ** 2), np.full(3, (1 / .0006) ** 2)]; return W_
    L = np.array([frames[i + 1] - frames[i] == 1 and frames[i] - frames[i - 1] == 1 if 0 < i < n - 1 else False for i in range(n)])
    for it, sg in enumerate((.0012, .0008, .0006, .0006, .0006)):
        Wa = accel(sg); Dg = np.zeros((n, dof, dof)); O1, O2 = np.zeros((n, dof, dof), np.float32), np.zeros((n, dof, dof), np.float32); B = np.zeros((n, dof))
        for i in range(n): J, r = lin(i, id_, fl); Dg[i] = J.T @ J + np.diag(prior + 1e-5); B[i] = -J.T @ r - prior * pr_res(i)
        for i in np.nonzero(L)[0]:
            ra = np.r_[ex[i - 1] - 2 * ex[i] + ex[i + 1], (rlog(R[i].transpose(0, 2, 1) @ R[i - 1]) + rlog(R[i].transpose(0, 2, 1) @ R[i + 1])).reshape(-1), t[i - 1] - 2 * t[i] + t[i + 1]]; g_ = Wa @ ra
            for a, ca in ((-1, 1.), (0, -2.), (1, 1.)): B[i + a] -= ca * g_; Dg[i + a] += ca * ca * Wa
            O1[i - 1] += (-2 * Wa).astype(np.float32); O1[i] += (-2 * Wa).astype(np.float32); O2[i - 1] += Wa.astype(np.float32)
        # block penta-diagonal Cholesky elimination
        F, U1, U2 = [], [], []
        for i in range(n):
            F_ = cho_factor(Dg[i], overwrite_a=False, check_finite=False); F.append(F_); u1 = cho_solve(F_, O1[i].astype(np.float64)) if i + 1 < n else None; u2 = cho_solve(F_, O2[i].astype(np.float64)) if i + 2 < n else None; U1.append(u1); U2.append(u2); y = cho_solve(F_, B[i]); B[i] = y
            if i + 1 < n: Dg[i + 1] -= O1[i].T @ u1; B[i + 1] -= O1[i].T @ y
            if i + 2 < n: Dg[i + 2] -= O2[i].T @ u2; B[i + 2] -= O2[i].T @ y; O1[i + 1] -= (O1[i].T @ u2).astype(np.float32)
        x = np.zeros((n, dof))
        for i in range(n - 1, -1, -1):
            x[i] = B[i] - (U1[i] @ x[i + 1] if i + 1 < n else 0) - (U2[i] @ x[i + 2] if i + 2 < n else 0)
        for i in range(n): step(i, x[i])
        log('clip pass', it, 'rms px', rms(range(0, n, 4), fl).round(2), 'step', np.abs(x[:, :nE]).max().round(3))
        if np.abs(x[:, :nE]).max() < .02: break
    np.savez_compressed(out, frames=frames, expression=ex.astype(np.float32), R=R.astype(np.float32), translation=t.astype(np.float32), identity=id_.astype(np.float32), focal=fl, size=(W, H)); log('saved', out)


if __name__ == '__main__': a = sys.argv[1:]; solve(a[0], a[1], a[2], int(a[3]), int(a[4]), int(a[5]), int(a[6]), a[7])
