"""faces4.py out.jpg   the two faces of the embrace on their own heads: the teacher (his own features) holding his grief back, the boy crying. Saves ids.npz and faces4.npz"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); _a, sys.argv = sys.argv, ['x']
import grief2 as G
from grief2 import *
sys.argv = _a
D2 = np.load(S + 'assets/gnm/design2.npz')['ids'].astype(float); ID = dict(south=idm, north=D2[12] + .55 * (D2[12] - idm)); np.savez(S + 'work/uni2/ids.npz', **ID)
G.N0 = M.verts(ID['north'], ex[0] * 0, I4, I0); en = G.grief(.0036, .0020); Vn = G.fast(en); print('lid gaps mm: teacher', np.round(G.gaps(Vn), 2)); old = np.load(S + 'work/uni2/faces.npz'); np.savez(S + 'work/uni2/faces4.npz', north=Vn.astype(np.float32), south=old['south'])
T = [np.hstack([cv.shade(V, FC, np.tile([.35, .48, .70], (len(FC), 1)), av, el, W=360, H=440, c=tuple(V[sk].mean(0) + [0, .015, 0]), span=.165) for av, el in ((0, 0), (-38, 4), (60, 0))]) for V in (Vn,)]
cv2.imwrite(sys.argv[1], (np.clip(np.vstack(T), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [1, 92])
