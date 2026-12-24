import sys, json, os, numpy as np, cv2; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, clothview as cv
from body import rot, ez
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); z = np.load(Q['body'], allow_pickle=True); x = body.shape_solve(z, body.BUILD['soldier'], float(sys.argv[2]) if len(sys.argv) > 2 else 1.); print('identity', np.abs(x).max().round(2), np.linalg.norm(x).round(2)); np.save(S + 'actors/build_soldier.npy', x); rows = []
for b in ('', 'soldier'):
    os.environ['BUILD'] = b; p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); F = cv.tri(p.quads); R = {'left_shoulder': rot(ez, -7), 'right_shoulder': rot(ez, 7), 'left_arm': rot(ez, -31), 'right_arm': rot(ez, 31)}; V = p.verts(*p.fk(R)); print(b or 'template', 'height', np.ptp(p.V[:, 1]).round(3), 'shoulder joint', p.J[p.j('left_arm')].round(3), 'widths', {k: round(float(np.ptp(p.V[(np.abs(p.V[:, 1] - y) < .01) & np.isin(p.own, ['hips', 'spine_1', 'spine_2', 'spine_3', 'left_leg', 'right_leg'])][:, 0])), 3) for k, y in (('chest', 1.21), ('waist', 1.05), ('hips', .89))}); r = []
    for az in (0, 45, 90, 180, 215): I = cv.shade(V, F, np.tile([.42, .58, .70], (len(F), 1)), az, 3, W=300, H=620, c=(0, .84, 0), span=1.78); r.append((np.clip(I, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8))
    rows.append(np.hstack(r))
cv2.imwrite(sys.argv[1], np.vstack(rows), [1, 90])
