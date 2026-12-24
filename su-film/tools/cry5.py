"""cry5.py out.jpg   the teacher crying for real: inner brows drawn up and together, lids pressed shut by the cheeks, nose drawn up, mouth pulled wide and down"""
import sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); _a, sys.argv = sys.argv, ['x']
import grief2 as G
from grief2 import *
sys.argv = _a; ID = np.load(S + 'work/uni2/ids.npz'); idn = ID['north'].astype(float); G.N0 = N0 = M.verts(idn, ex[0] * 0, I4, I0); fast = G.fast; sg = np.sign(N0[:, 0])
eyeC = {sd: N0[np.r_[Cl.RIM[sd][1], Cl.RIM[sd][2]]].mean(0) for sd in eyes}
def near(P, r, front=True): k = np.nonzero(np.isin(np.arange(len(N0)), sk))[0]; d = np.linalg.norm(N0[k] - P, axis=1); return k[d < r]
def cry(a, pinch, c, wide, cheek, squeeze, part=0., frame=42, gm=1.0, lam=.00016):
    e = ex[fr.index(265)].copy(); e[lowx] = ex[fr.index(frame)][lowx] * gm
    t = lambda k, dy, dx, dz: np.stack([-sg[k] * dx, np.full(len(k), dy), np.full(len(k), dz)], 1)
    brow = [(inn, t(inn, a, pinch, .0008), (1.3, 1.3, .5)), (glab, t(glab, a * .45, 0, .0014), (1, .8, .6)), (mid, t(mid, a * .30, pinch * .7, 0), (1., 1.1, .4)), (out, t(out, -a * .40, pinch * .2, 0), (1., 1.1, .4))]
    ch = np.nonzero(g['chin_region'] > .5)[0]; ch = ch[np.isin(ch, sk) & (np.abs(N0[ch, 0]) < .014)]; cl, cr = N0[L, 0].argmin(), N0[L, 0].argmax(); C = np.r_[L[np.linalg.norm(N0[L] - N0[L[cl]], axis=1) < .0045], L[np.linalg.norm(N0[L] - N0[L[cr]], axis=1) < .0045]]; cu, cd = UL[np.abs(N0[UL, 0]) < .008], LL[np.abs(N0[LL, 0]) < .008]; V = fast(e)
    ck = np.concatenate([near(eyeC[sd] + [np.sign(eyeC[sd][0]) * .006, -.030, .004], .011) for sd in eyes]); al = np.concatenate([near([s_ * .0145, np.mean([q[1] for q in eyeC.values()]) - .034, N0[sk][:, 2].max() - .020], .007) for s_ in (-1, 1)])
    e = G.solve(e, lowx, [(C, V[C] - N0[C] + np.stack([sg[C] * wide, np.full(len(C), -c), np.zeros(len(C))], 1), (1, 1.2, .5)), (ch, V[ch] - N0[ch] + [0, c * .7 - part * .5, c * .5], (1, 1, 1)), (cu, (V - N0)[cu] + [0, c * .3 + part * .3, 0], (1, 1, 1)), (cd, (V - N0)[cd] + [0, c * .5 - part * .7, 0], (1, 1, 1)), (ck, np.stack([sg[ck] * .0004, np.full(len(ck), cheek), np.full(len(ck), cheek * .45)], 1), (.5, 1.2, .8)), (al, np.stack([sg[al] * .0010, np.full(len(al), cheek * .55), np.zeros(len(al))], 1), (.5, 1., .5))], lam * 1.2)
    return G.lids(e, brow, squeeze)
if __name__ == '__main__':
    print([k for k in g.files if 'region' in k or 'nose' in k or 'cheek' in k][:40] if hasattr(g, 'files') else list(g.keys())[:60]); T = []; keep = {}
    for name, kw in (('now', None), ('A', dict(a=.0056, pinch=.0034, c=.0026, wide=.0020, cheek=.0028, squeeze=.0026)), ('B', dict(a=.0070, pinch=.0040, c=.0032, wide=.0032, cheek=.0040, squeeze=.0034)), ('C', dict(a=.0070, pinch=.0040, c=.0030, wide=.0042, cheek=.0040, squeeze=.0034, part=.0060))):
        V = np.load(S + 'work/uni2/faces4.npz')['north'].astype(float) if kw is None else fast(cry(**kw)); keep[name] = V.astype(np.float32); d = (V - N0) * 1000; print(name, 'lid gap', np.round(G.gaps(V), 2), 'inner', d[inn, 1].mean().round(1), 'outer', d[out, 1].mean().round(1), 'pinch', (-sg[inn] * d[inn, 0]).mean().round(1)); T.append([cv.shade(V, FC, np.tile([.35, .48, .70], (len(FC), 1)), av, el, W=380, H=440, c=tuple(V[sk].mean(0) + [0, .018, 0]), span=.150) for av, el in ((0, 0), (-35, 20))])
    im = np.vstack([np.hstack([t[k] for t in T]) for k in (0, 1)]); cv2.imwrite(sys.argv[1], (np.clip(im, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8), [1, 92]); np.savez(S + 'work/uni2/cry5.npz', **keep)
