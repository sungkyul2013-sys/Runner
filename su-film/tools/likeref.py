"""likeref.py part parts out.json   which recorded embrace is closest to the reference photograph:
A has his back to us, B's face looks at us over A's right shoulder; B's right arm lies over A's left shoulder with the hand high on his back, B's left arm passes under A's right arm with the hand at his waist."""
import sys, json, glob, os, numpy as np; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, duet, ihload
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); a, n = int(sys.argv[1]), int(sys.argv[2]); L = sorted(glob.glob(S + 'assets/mocap/interhuman/motions_*.pkl'))[a::n]; out = []; j = p.j; up = np.array([0, 1., 0]); W = lambda v: v / (np.linalg.norm(v) + 1e-9)
for f_ in L:
    k = os.path.basename(f_)[8:-4]
    try: D = duet.Duet(p, ihload.load(f_))
    except Exception as e: print(k, e); continue
    for f in range(0, D.n, 4):
        w = [D.world(i, f, False) for i in (0, 1)]; o = [x[2] for x in w]; G = [x[1] for x in w]; u = o[1][j('spine_3')] - o[0][j('spine_3')]; d = np.linalg.norm(u * [1, 0, 1])
        if d > .44: continue
        for A in (0, 1):
            B = 1 - A; fw = W((o[B][j('spine_3')] - o[A][j('spine_3')]) * [1, 0, 1]); lf = np.cross(up, fw); c = o[A][j('spine_3')]
            for mir in (0, 1):
                sg = -1. if mir else 1.; R, Lh = ('left', 'right') if mir else ('right', 'left'); loc = lambda v: np.array([sg * (v - c) @ lf, (v - c)[1], (v - c) @ fw]); hB, hA = loc(o[B][j('head')]), loc(o[A][j('head')]); wr, wl, er, el = (loc(o[B][j(s + q)]) for s, q in ((R, '_hand'), (Lh, '_hand'), (R, '_elbow'), (Lh, '_elbow'))); face = G[B][j('head')][:, 2]; fa = -(face @ fw); sB, sA = W(o[B][j('neck')] - o[B][0]), W(o[A][j('neck')] - o[A][0]); q = lambda v, m, s: ((v - m) / s) ** 2; aw = loc(o[A][j(R + '_hand')]); ael = loc(o[A][j(R + '_elbow')])
                e = dict(head=q(hB[0] - hA[0], -.17, .05), dep=q(hB[2] - hA[2], .02, .07), hh=q(hB[1] - hA[1], -.02, .05), wrx=q(wr[0], .06, .09), wry=q(wr[1], .12, .08), wrz=max(0, (wr[2] + .10) / .05) ** 2, wlx=q(wl[0], -.10, .10), wly=q(wl[1], -.18, .09), wlz=max(0, (wl[2] + .09) / .05) ** 2, over=max(0, (.17 - er[1]) / .05) ** 2, under=max(0, (el[1] + .02) / .06) ** 2, face=max(0, (.90 - fa) / .10) ** 2, upB=max(0, (.965 - sB[1]) / .02) ** 2, upA=max(0, (.965 - sA[1]) / .02) ** 2, arm=max(0, (.06 - ael[1]) / .07) ** 2)
                out.append((round(float(sum(e.values())), 2), k, f, A, mir, {x: round(float(v), 1) for x, v in e.items() if v > .8}))
out.sort(key=lambda x: x[0]); json.dump(out[:400], open(sys.argv[3], 'w'))
