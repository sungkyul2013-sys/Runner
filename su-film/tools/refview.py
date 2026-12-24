"""refview.py out.jpg id:frame:A[:mir] ...   embraces seen the way the reference photograph sees them (behind A), then from both sides and from the front"""
import sys, json, numpy as np, cv2; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, duet, ihload, clothview as cv
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); q = p.quads; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; hd = p.isHead[F].all(1); rows = []
for a in sys.argv[2:]:
    k, f, A, *m = a.split(':'); D = duet.Duet(p, ihload.load(f'{S}assets/mocap/interhuman/motions_{k}.pkl')); w = [D.world(i, int(f)) for i in (int(A), 1 - int(A))]; V = np.r_[w[0][0], w[1][0]]; T = np.r_[F, F + len(p.V)]
    if m and m[0] == '1': V = V * [-1, 1, 1]; T = T[:, ::-1]
    s = -1 if m and m[0] == '1' else 1; C = np.r_[np.where(hd[:, None], [.62, .50, .40], [.30, .50, .34]), np.where(hd[:, None], [.45, .52, .72], [.30, .42, .60])]; j = p.j('spine_3'); o = [x[2] * [s, 1, 1] for x in w]; c = (o[0][j] + o[1][j]) / 2; c[1] -= .02; u = o[1][j] - o[0][j]; az = np.degrees(np.arctan2(-u[0], -u[2])); I = []
    for e, el in ((0, 4), (-35, 4), (35, 4), (90, 4), (180, 4)): im = (np.clip(cv.shade(V, T, C, az + e, el, W=300, H=400, c=c, span=1.15), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, f'{k}:{f}:{A} {e}', (5, 14), 0, .42, (0, 0, 0), 1, cv2.LINE_AA); I.append(im)
    rows.append(np.hstack(I))
cv2.imwrite(sys.argv[1], np.vstack(rows), [1, 88])
