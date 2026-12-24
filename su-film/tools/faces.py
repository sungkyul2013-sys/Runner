"""Pick two moments of the measured performance with the eyes shut and save them as faces for the two soldiers."""
import sys, json, numpy as np, cv2; sys.path.insert(0, '/home/user/Runner/su-film/src'); sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts')
import perf_fit as pf, clothview as cv
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); M = pf.Model(P['gnm'], np.arange(17821)); b = np.load(S + 'actors/son/base.npz', allow_pickle=True); idm = b['ids'].astype(np.float64); f = np.load(S + 'perf/fit_all.npz'); ex = f['expression'].astype(np.float64); g = dict(zip(b['names'], b['groups'])); V0 = b['V'].astype(float); I4 = np.stack([np.eye(3)] * 4); sk = np.unique(b['quads'][b['tile'] == 1001])
eyes = {}
for sd in ('left', 'right'):
    k = (g[sd + '_eye'] > .5) & (g['eye_exteriors'] > .5); p = V0[k]; c = np.linalg.lstsq(np.c_[2 * p, np.ones(len(p))], (p ** 2).sum(1), rcond=None)[0][:3]; ir = V0[(g[sd + '_eye'] > .5) & (g['irises'] > .5)].mean(0); eyes[sd] = (c, (ir - c) / np.linalg.norm(ir - c), np.linalg.norm(ir - c))
near = {sd: sk[(np.linalg.norm(V0[sk] - (c + a * r), axis=1) < .016)] for sd, (c, a, r) in eyes.items()}
def opening(V):
    o = []
    for sd, (c, a, r) in eyes.items(): d = V[near[sd]] - c; d /= np.linalg.norm(d, axis=1, keepdims=True); o.append(np.degrees(np.arccos(np.clip((d @ a).max(), -1, 1))))
    return o
if __name__ == '__main__':
    k = np.arange(0, len(ex), 6); A = [opening(M.verts(idm, ex[i], I4, np.zeros(3))) for i in k]; A = np.array(A); jaw = np.array([np.linalg.norm(M.verts(idm, ex[i], I4, np.zeros(3))[(g['lower_lip'] > .5)].mean(0) - V0[g['upper_lip'] > .5].mean(0)) for i in k]) * 1000; print('neutral', opening(V0)); o = np.argsort(A.max(1))[:14]; print([(int(f['frames'][k[i]]), A[i].round(1).tolist(), round(float(jaw[i]), 1), round(float(np.linalg.norm(ex[k[i]])), 1)) for i in o])
    q = b['quads'][b['tile'] == 1001]; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; T = []
    for i in o[:8]: V = M.verts(idm, ex[k[i]], I4, np.zeros(3)); T.append(cv.shade(V, F, np.tile([.35, .48, .70], (len(F), 1)), -90, 0, W=360, H=400, c=tuple(V[sk].mean(0) + [0, .02, 0]), span=.26))
    im = np.vstack([np.hstack(T[:4]), np.hstack(T[4:8])]); cv2.imwrite(S + 'renders/check/faces.jpg', (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [1, 92])
