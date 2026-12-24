"""exsheet.py out.jpg id|son columns frame[xgain] ...   the recorded performance on a chosen face, with eyes"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts')
from faces import *
q = b['quads'][(b['tile'] < 1006)]; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; C = np.tile([.35, .48, .70], (len(F), 1)); on = lambda n: (g[n] > .5)[F].all(1); C[on('scleras')] = (.80, .80, .82); C[on('irises')] = (.03, .05, .09); C[on('pupils')] = (.005, .005, .005); C[on('upper_lip') | on('lower_lip')] = (.28, .30, .58)
fr = list(f['frames']); T = []; ident = idm if sys.argv[2] == 'son' else np.load(S + 'assets/gnm/design2.npz')['ids'][int(sys.argv[2])].astype(float); cols = int(sys.argv[3])
for a in sys.argv[4:]:
    n, gain = (a.split('x') + ['1'])[:2]; i = int(np.argmin(np.abs(np.array(fr) - int(n)))); V = M.verts(ident, ex[i] * float(gain), I4, np.zeros(3)); im = cv.shade(V, F, C, 0, -6, W=300, H=360, c=tuple(V[sk].mean(0) + [0, .015, 0]), span=.20); im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, a, (6, 22), 0, .6, (255, 255, 255), 1); T.append(im)
while len(T) % cols: T.append(T[-1] * 0)
cv2.imwrite(sys.argv[1], np.vstack([np.hstack(T[i:i + cols]) for i in range(0, len(T), cols)]), [1, 90]); print(len(T))
