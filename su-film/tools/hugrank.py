"""Rank every recorded moment by how completely two people hold each other."""
import sys, glob, json, re, numpy as np; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import ihload, body, duet
from multiprocessing import Pool
S = '/tmp/claude-0/s/673020358756/scratchpad/'; P = json.load(open(S + 'paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); j = p.j
def seg(x, a, b): d = b - a; t = np.clip((x - a) @ d / (d @ d), 0, 1); return np.linalg.norm(x - a - t * d)
def one(f):
    try: D = duet.Duet(p, ihload.load(f))
    except Exception as e: return []
    out = []
    for t in range(0, D.n, 6):
        W = [D.world(w, t, False)[1:] for w in (0, 1)]; fw = [G[j('spine_3')][:, 2] for G, _ in W]; h = []; beh = []
        for a, b in ((0, 1), (1, 0)):
            G, o = W[b]; off = -.115 * fw[b]; A, B = o[j('spine_1')] + off, o[j('neck')] + off
            for sd in ('left', 'right'): x = W[a][1][j(sd + '_hand_middle_1')]; h.append(seg(x, A, B)); beh.append((x - o[j('spine_3')]) @ -fw[b])
        c = np.linalg.norm(W[0][1][j('spine_3')] - W[1][1][j('spine_3')]); hd = np.linalg.norm(W[0][1][j('head')] - W[1][1][j('head')]); face = fw[0] @ fw[1]; s = np.mean(np.minimum(h, .5)) + 1.2 * abs(c - .27) + .35 * hd + .10 * max(0, face + .75) + .12 * sum(b < .02 for b in beh); out.append((round(float(s), 3), re.findall(r'(\d+)\.pkl', f)[0], t, round(float(c), 2), round(float(hd), 2), [round(float(q), 2) for q in h], round(float(W[0][1][0][1]), 2), round(float(W[1][1][0][1]), 2)))
    return sorted(out)[:1]
if __name__ == '__main__':
    F = sorted(glob.glob(S + 'assets/mocap/interhuman/*.pkl'))
    with Pool(4) as q: R = sorted(sum(q.map(one, F, chunksize=4), []))
    print(len(F), 'recordings'); [print(*r) for r in R[:26]]
