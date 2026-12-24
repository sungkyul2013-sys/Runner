"""dressview.py dressed.npz out.jpg [az,el ...]   the two dressed men in clay, clothes and skin, standing"""
import sys, json, numpy as np, cv2; sys.argv, a = ['x'], sys.argv; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); sys.path.insert(0, '/home/user/Runner/su-film/src'); import os; os.environ['TWIST'] = '1'; os.environ['BUILD'] = 'soldier'
import clothview as cv, body
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); d = np.load(a[1]); q = p.quads; FB = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; V, F, C, n = [], [], [], 0
for w, cs in (('south', ((.10, .17, .14), (.13, .22, .19), (.40, .52, .72))), ('north', ((.24, .38, .48), (.30, .47, .60), (.36, .48, .68)))):
    for X, T, c in ((d[w + '_trousers_X'], d[w + '_trousers_T'], cs[0]), (d[w + '_jacket_X'], d[w + '_jacket_T'], cs[1]), (d[w + '_V'], FB, cs[2])): V.append(X.astype(float)); F.append(T.astype(int) + n); C.append(np.tile(c, (len(T), 1))); n += len(X)
V, F, C = np.concatenate(V), np.concatenate(F), np.concatenate(C).astype(float); I = [cv.shade(V, F, C, *map(float, v.split(',')), W=620, H=860, c=(0, .93, 0), span=1.95) for v in (a[3:] or ['180,2', '215,2', '150,2'])]
cv2.imwrite(a[2], (np.clip(np.hstack(I), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [1, 92]); print('ok')
