"""cryfaces.py out.jpg   which frames of the recorded performance cry hardest, on the teacher's own head"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); _a, sys.argv = sys.argv, ['x']
import grief2 as G
from grief2 import *
sys.argv = _a; ID = np.load(S + 'work/uni2/ids.npz'); idn = ID['north'].astype(float); G.N0 = M.verts(idn, ex[0] * 0, I4, I0); N0 = G.N0; R = []
for i, n in enumerate(fr):
    V = N0 + (ex[i] @ G._E).reshape(-1, 3); d = (V - N0) * 1000; sg = np.sign(N0[:, 0]); cl, cr = N0[L, 0].argmin(), N0[L, 0].argmax(); gp = np.mean(G.gaps(V)); lipgap = (V[UL[np.abs(N0[UL, 0]) < .006], 1].min() - V[LL[np.abs(N0[LL, 0]) < .006], 1].max()) * 1000; R.append((n, d[inn, 1].mean(), d[out, 1].mean(), (-sg[inn] * d[inn, 0]).mean(), gp, d[L[[cl, cr]], 1].mean(), lipgap, np.linalg.norm(ex[i])))
R = np.array(R); np.set_printoptions(suppress=True, precision=2, linewidth=160); print('frame, inner brow up, outer up, pinch, lid gap, corners up, lips apart, size'); score = R[:, 1] - .6 * R[:, 2] + 1.2 * R[:, 3] - .8 * np.clip(R[:, 4], 0, 6) - .8 * R[:, 5]; o = np.argsort(-score)[:60]; pick = []
for k in o:
    if all(abs(R[k, 0] - R[j, 0]) > 9 for j in pick): pick.append(k)
    if len(pick) == 10: break
print(R[pick]); T = []
for k in pick: V = N0 + (ex[k] @ G._E).reshape(-1, 3); im = cv.shade(V, FC, np.tile([.35, .48, .70], (len(FC), 1)), 0, 0, W=300, H=360, c=tuple(V[sk].mean(0) + [0, .015, 0]), span=.150); im = np.ascontiguousarray((np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)); cv2.putText(im, str(int(R[k, 0])), (8, 26), 0, .8, (0, 0, 255), 2); T.append(im)
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[:5]), np.hstack(T[5:10])]), [1, 90])
