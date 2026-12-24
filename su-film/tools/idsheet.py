"""idsheet.py out.jpg   every designed face, neutral, seen from the front and three quarters"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts')
from faces import *
q = b['quads'][b['tile'] == 1001]; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; T = []; Z0 = ex[0] * 0
for fn in ('design2', 'design1'):
    d = np.load(S + f'assets/gnm/{fn}.npz', allow_pickle=True)
    for i, t in enumerate(d['tag']):
        if not str(t).startswith('m'): continue
        V = d['V'][i].astype(float); im = [cv.shade(V, F, np.tile([.35, .48, .70], (len(F), 1)), av, 0, W=250, H=300, c=tuple(V[sk].mean(0) + [0, .02, 0]), span=.24) for av in (0, 35)]; im = np.hstack(im).astype(np.float32).copy(); im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, f'{fn[-1]}:{i} {t}', (6, 22), 0, .6, (255, 255, 255), 1); T.append(im)
V = M.verts(idm, Z0, I4, np.zeros(3)); im = np.hstack([cv.shade(V, F, np.tile([.35, .48, .70], (len(F), 1)), av, 0, W=250, H=300, c=tuple(V[sk].mean(0) + [0, .02, 0]), span=.24) for av in (0, 35)]); im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, 'son', (6, 22), 0, .6, (255, 255, 255), 1); T.append(im)
while len(T) % 4: T.append(T[-1] * 0)
im = np.vstack([np.hstack(T[i:i + 4]) for i in range(0, len(T), 4)]); print(im.shape); cv2.imwrite(sys.argv[1], im, [1, 90])
