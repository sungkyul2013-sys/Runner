"""Shut the eyes of the face model: the upper lid sweeps down over the eyeball until it meets the lower one. Saves faces for the soldiers."""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts')
from faces import *
d = np.load(P['gnm'], allow_pickle=True); nm = d['expression_names']; fr = list(f['frames'])
def rim(sd): k = np.nonzero((g['eyelid_shrinkwrap'] > .5) & ((V0[:, 0] > 0) == (eyes[sd][0][0] > 0)))[0]; p = V0[k]; a, b = p[p[:, 0].argmin()], p[p[:, 0].argmax()]; ln = a[1] + (p[:, 0] - a[0]) / (b[0] - a[0]) * (b[1] - a[1]); return k, k[p[:, 1] > ln + .0004], k[p[:, 1] < ln - .0004]
RIM = {sd: rim(sd) for sd in eyes}; EC = {sd: np.array([i for i, n in enumerate(nm) if str(n).startswith(sd + '_eye_region')]) for sd in eyes}
def shut(e, squeeze=.0009, lam=.00045, it=5):
    e = e.copy()
    for _ in range(it):
        V = M.verts(idm, e, I4, np.zeros(3))
        for sd in eyes:
            k, up, lo = RIM[sd]; c, a, r = eyes[sd]; B = M.E[EC[sd]]; o = np.argsort(V[lo][:, 0]); yl = np.interp(V[up][:, 0], V[lo][o, 0], V[lo][o, 1]); zl = np.interp(V[up][:, 0], V[lo][o, 0], V[lo][o, 2]); du = np.stack([0 * yl, yl + .00025 - V[up][:, 1], zl + .0004 - V[up][:, 2]], 1); base = M.verts(idm, E0, I4, np.zeros(3)); dl = base[lo] + [0, squeeze, 0] - V[lo]; J = np.concatenate([(B[:, up] * [.5, 1, .8]).reshape(len(B), -1), (B[:, lo] * [.6, .8, .6]).reshape(len(B), -1)], 1).T; y = np.r_[(du * [.5, 1, .8]).ravel(), (dl * [.6, .8, .6]).ravel()]; x = np.linalg.solve(J.T @ J + lam ** 2 * np.eye(J.shape[1]), J.T @ y); e[EC[sd]] += x
    return e
E0 = ex[0] * 0
if __name__ == '__main__':
    q = b['quads'][b['tile'] == 1001]; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; T = []; out = {}
    for name, n, gain in (('north', 574, 1.15), ('south', 156, 1.0), ('plain', 0, 0.)):
        E0 = ex[fr.index(n)] * gain if gain else ex[0] * 0; e = shut(E0); V = M.verts(idm, e, I4, np.zeros(3)); out[name] = V; k = [len(RIM[s][1]) for s in eyes]; gap = [np.abs(np.interp(V[RIM[s][1]][:, 0], *V[RIM[s][2]][np.argsort(V[RIM[s][2]][:, 0])][:, :2].T) - V[RIM[s][1]][:, 1]).max() * 1000 for s in eyes]; print(name, 'lid gap mm', np.round(gap, 2), 'size of change', [round(float(np.linalg.norm((e - E0)[EC[s]])), 1) for s in eyes], k)
        for av in (-25, 10): T.append(cv.shade(V, F, np.tile([.35, .48, .70], (len(F), 1)), av, 0, W=420, H=420, c=tuple(V[sk].mean(0) + [0, .025, .02]), span=.15))
    np.savez(S + 'work/uni2/faces.npz', **out); im = np.vstack([np.hstack(T[:3]), np.hstack(T[3:6])]); cv2.imwrite(S + 'renders/check/closed.jpg', (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [1, 92])
