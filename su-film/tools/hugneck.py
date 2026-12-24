"""Rank the recorded embraces by how complete the hold is AND how comfortably both heads sit on their necks."""
import sys, glob, json, re, numpy as np; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import ihload, body, duet
from multiprocessing import Pool
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); j = p.j
def seg(x, a, b): d = b - a; t = np.clip((x - a) @ d / (d @ d), 0, 1); return np.linalg.norm(x - a - t * d)
def clin(M): u = M[:, 1]; bend = np.degrees(np.arctan2(u[2], u[1])); side = np.degrees(np.arctan2(u[0], np.hypot(u[1], u[2]))); r = body.between(np.array([0, 1., 0]), u).T @ M; return np.array([bend, side, np.degrees(np.arctan2(r[0, 2], r[0, 0]))])
C0 = p.V[p.isHead & (p.V[:, 1] > p.J[j('head')][1])].mean(0) - p.J[j('head')]        # middle of the skull
def one(f):
    try: D = duet.Duet(p, ihload.load(f))
    except Exception as e: return []
    out = []
    for t in range(0, D.n, 5):
        W = [D.world(w, t, False)[1:] for w in (0, 1)]; fw = [G[j('spine_3')][:, 2] for G, _ in W]; h = []; beh = []; nk = [clin(G[j('spine_3')].T @ G[j('head')]) for G, _ in W]; hc = [o[j('head')] + G[j('head')] @ C0 for G, o in W]; up = [np.degrees(np.arccos(G[j('head')][1, 1])) for G, _ in W]
        for a, b in ((0, 1), (1, 0)):
            G, o = W[b]; off = -.115 * fw[b]; A, B = o[j('spine_1')] + off, o[j('neck')] + off
            for sd in ('left', 'right'): x = W[a][1][j(sd + '_hand_middle_1')]; h.append(seg(x, A, B)); beh.append((x - o[j('spine_3')]) @ -fw[b])
        c = np.linalg.norm(W[0][1][j('spine_3')] - W[1][1][j('spine_3')]); hd = np.linalg.norm(hc[0] - hc[1]); face = fw[0] @ fw[1]; hold = np.mean(np.minimum(h, .5)) + 1.0 * abs(c - .27) + .10 * max(0, face + .75) + .12 * sum(b < .02 for b in beh) + 2.5 * max(0, .165 - hd) + .5 * max(0, hd - .24)
        neck = sum(max(abs(n[1]) - 10, 0) / 40 + max(abs(n[0] - 12) - 16, 0) / 50 + max(abs(n[2]) - 30, 0) / 60 for n in nk) + sum(max(u - 25, 0) for u in up) / 60; dy = hc[0][1] - hc[1][1]
        out.append((round(float(hold + .35 * neck), 3), re.findall(r'(\d+)\.pkl', f)[0], t, 'chests', round(float(c), 2), 'heads', round(float(hd), 2), 'higher', round(float(dy), 2), 'necks', *[tuple(int(x) for x in n.round()) for n in nk], 'off vertical', *[round(float(u)) for u in up], 'hands', [round(float(q), 2) for q in h]))
    return sorted(out, key=lambda r: r[0])[:1]
if __name__ == '__main__':
    F = sorted(glob.glob(S + 'assets/mocap/interhuman/*.pkl'))
    with Pool(3) as q: R = sorted(sum(q.map(one, F, chunksize=4), []), key=lambda r: r[0])
    json.dump(R, open(S + 'work/hugneck.json', 'w')); print(len(F), 'recordings'); [print(*r) for r in R[:int(sys.argv[1])]]
