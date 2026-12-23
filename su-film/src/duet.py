"""Two people recorded together (SMPL joint rotations), carried over to our own bodies. Common frame: metres, y up."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body
from body import rodr
NAMES = ['hips', 'left_leg', 'right_leg', 'spine_1', 'left_knee', 'right_knee', 'spine_2', 'left_foot', 'right_foot', 'spine_3', 'left_toe_base', 'right_toe_base', 'neck', 'left_shoulder', 'right_shoulder', 'head', 'left_arm', 'right_arm', 'left_elbow', 'right_elbow', 'left_hand', 'right_hand']
PAR = [-1, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 9, 12, 13, 14, 16, 17, 18, 19]
J0 = np.array([[-.0018, -.2233, .0282], [.0677, -.3147, .0214], [-.0695, -.3139, .0239], [-.0043, -.1144, .0015], [.1020, -.6899, .0169], [-.1078, -.6964, .0150], [.0012, .0208, .0026], [.0884, -1.0879, -.0268], [-.0920, -1.0948, -.0273], [.0026, .0737, .0280], [.1148, -1.1437, .0925], [-.1174, -1.1430, .0961], [-.0002, .2876, -.0148], [.0815, .1955, -.0060], [-.0791, .1926, -.0106], [.0050, .3526, .0365], [.1724, .2260, -.0149], [-.1752, .2251, -.0197], [.4320, .2132, -.0424], [-.4289, .2118, -.0411], [.6813, .2222, -.0435], [-.6842, .2196, -.0467]])
UP = np.array([[1., 0, 0], [0, 0, 1.], [0, -1., 0]])
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def swing(a, b):
    """Smallest rotation that turns direction a into b."""
    a, b = nrm(a), nrm(b); v = np.cross(a, b); s, c = np.linalg.norm(v), a @ b; return np.eye(3) if s < 1e-9 else rodr(v / s * np.arctan2(s, c))


class Duet:
    def __init__(s, p, rec, scale=.975):
        s.p, s.d, s.k = p, [rec['person1'], rec['person2']], scale; s.n = len(s.d[0]['trans']); s.fps = rec.get('mocap_framerate', 60.); J = {n: p.J[p.j(n)] for n in NAMES}; s.A = {}
        for i, n in enumerate(NAMES):          # our rest pose is not quite theirs: turn every bone from our direction into theirs first
            c = [k for k in range(len(NAMES)) if PAR[k] == i]; s.A[n] = np.eye(3) if (n in ('hips', 'spine_1', 'spine_2', 'spine_3', 'neck', 'head') or not c) else swing(J[NAMES[c[0]]] - J[n], J0[c[0]] - J0[i])
        for a, b in (('left_hand', 'left_elbow'), ('right_hand', 'right_elbow'), ('left_toe_base', 'left_foot'), ('right_toe_base', 'right_foot')): s.A[a] = s.A[b]
    def glob(s, who, f):
        d = s.d[who]; r = np.r_[d['root_orient'][f][None], np.asarray(d['pose_body'][f]).reshape(-1, 3)].astype(float); L = [rodr(q) if np.linalg.norm(q) > 1e-9 else np.eye(3) for q in r]; G = [None] * 22; G[0] = UP @ L[0]
        for i in range(1, 22): G[i] = G[PAR[i]] @ L[i]
        return {n: G[i] @ s.A[n] for i, n in enumerate(NAMES)}, UP @ (np.asarray(d['trans'][f], float) + J0[0])
    def pose(s, who, f):
        """Local rotations for body.Person and the pelvis position in the world."""
        G, x = s.glob(who, f); R = {n: (G[n] if PAR[i] < 0 else G[NAMES[PAR[i]]].T @ G[n]) for i, n in enumerate(NAMES)}; return R, x * s.k
    def world(s, who, f, V=True):
        R, x = s.pose(who, f); G, o = s.p.fk(R, x - s.p.J[0]); return (s.p.verts(G, o) if V else None), G, o
    def close(s): j = s.p.j('spine_3'); q = [[s.world(w, f, False)[2][j] for w in (0, 1)] for f in range(0, s.n, 3)]; d = np.linalg.norm(np.array(q)[:, 0] - np.array(q)[:, 1], axis=1); return int(d.argmin() * 3), float(d.min()), d


if __name__ == '__main__':
    sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import ihload, clothview as cv, cv2
    S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); q = p.quads; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; I = []
    for a in sys.argv[2:]:
        k, *fr = a.split(':'); D = Duet(p, ihload.load(f'{S}assets/mocap/interhuman/motions_{k}.pkl')); f, d, _ = D.close(); fs = [int(x) for x in fr[0].split(',')] if fr else [f]; print(k, 'frames', D.n, 'closest', f, round(d, 3), flush=True)
        for f in fs:
            A, B = D.world(0, f)[0], D.world(1, f)[0]; V = np.r_[A, B]; T = np.r_[F, F + len(A)]; C = np.r_[np.tile([.28, .42, .62], (len(F), 1)), np.tile([.40, .62, .40], (len(F), 1))]; c = (A[:, [0, 2]].mean(0) + B[:, [0, 2]].mean(0)) / 2; u = B[:, [0, 2]].mean(0) - A[:, [0, 2]].mean(0); az = np.degrees(np.arctan2(u[1], u[0]))
            for e in (0, 55): im = cv.shade(V, T, C, -az + e, 6, W=300, H=330, c=(c[0], V[:, 1].min() + 1.12, c[1]), span=1.35); im = (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).copy(); cv2.putText(im, f'{k} f{f}', (6, 18), 0, .5, (0, 0, 0), 1, cv2.LINE_AA); I.append(im)
    n = 6; I += [np.full_like(I[0], 255)] * (-len(I) % n); cv2.imwrite(sys.argv[1], np.vstack([np.hstack(I[i:i + n]) for i in range(0, len(I), n)]), [1, 86])
