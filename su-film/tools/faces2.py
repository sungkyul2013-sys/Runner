import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts')
from faces import *
q = b['quads'][b['tile'] == 1001]; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; T = []; fr = list(f['frames']); av = float(sys.argv[2])
for a in sys.argv[3:]:
    n, gain = a.split('x'); V = M.verts(idm, ex[fr.index(int(n))] * float(gain), I4, np.zeros(3)); T.append(cv.shade(V, F, np.tile([.35, .48, .70], (len(F), 1)), av, 0, W=360, H=400, c=tuple(V[sk].mean(0) + [0, .03, 0]), span=.22)); print(a, np.round(opening(V), 1))
m = (len(T) + 1) // 2; im = np.vstack([np.hstack(T[:m]), np.hstack(T[m:2 * m])]); cv2.imwrite(sys.argv[1], (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [1, 92])
