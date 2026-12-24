"""hugshow.py out.jpg id:frame...   recorded embraces on our bodies, seen from four sides, close"""
import sys, json, numpy as np, cv2; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, duet, ihload, clothview as cv
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); q = p.quads; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; hd = p.isHead[F].all(1); rows = []
for a in sys.argv[2:]:
    k, f = a.split(':'); D = duet.Duet(p, ihload.load(f'{S}assets/mocap/interhuman/motions_{k}.pkl')); A, B = D.world(0, int(f)), D.world(1, int(f)); V = np.r_[A[0], B[0]]; T = np.r_[F, F + len(p.V)]; C = np.r_[np.where(hd[:, None], [.62, .50, .40], [.30, .50, .34]), np.where(hd[:, None], [.45, .52, .72], [.30, .42, .60])]; j = p.j('head'); c = (A[2][j] + B[2][j]) / 2; c[1] -= .10; u = B[2][0] - A[2][0]; az = np.degrees(np.arctan2(u[2], u[0])); I = []
    for e in (0, 60, 90, 120, 180, 240, 270, 300): im = (np.clip(cv.shade(V, T, C, -az + e, 8, W=240, H=270, c=c, span=.80), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, f'{k}:{f} {e}', (5, 14), 0, .42, (0, 0, 0), 1, cv2.LINE_AA); I.append(im)
    rows.append(np.hstack(I))
cv2.imwrite(sys.argv[1], np.vstack(rows), [1, 88])
