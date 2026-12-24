"""plain.py out.jpg   the bare body in simple poses, old skinning above, the model's own twist bones below"""
import sys, json, os, numpy as np, cv2; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, clothview as cv
from body import rot, ex, ey, ez
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); rows = []
def poses(p):
    down = {'left_arm': rot(ez, -36), 'right_arm': rot(ez, 36)}; I = {}
    fwd = p.reach(p.reach(I, 'left', np.array([.12, 1.36, .50]), np.array([.45, 1.0, .2])), 'right', np.array([-.12, 1.20, .42]), np.array([-.45, .9, .1])); G = np.load(S + 'work/pair/T2.npz'); bad = {n: r.astype(float) for n, r in zip(p.names[:64], G['south_R'])}; bad2 = {n: r.astype(float) for n, r in zip(p.names[:64], G['north_R'])}; return [('A', I), ('down', down), ('forward', fwd), ('T2 boy', bad), ('T2 teacher', bad2)]
for t in ('0', '1'):
    os.environ['TWIST'] = t; p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); F = cv.tri(p.quads); r = []
    for n, R in poses(p):
        V = p.verts(*p.fk(R)); C = np.tile([.42, .58, .70], (len(F), 1))
        for az in ((0, 180) if n in ('A', 'down') else (180, 215)): I = cv.shade(V, F, C, az, 4, W=230, H=420, c=(0, 1.05 if n in ('A', 'down') else 1.25, 0), span=1.45 if n in ('A', 'down') else .95); r.append((np.clip(I, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    rows.append(np.hstack(r)); print(t, len(p.names), p.w.shape)
cv2.imwrite(sys.argv[1], np.vstack(rows), [1, 92])
