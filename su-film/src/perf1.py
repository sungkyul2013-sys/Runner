"""Performances for part one: bodies and simulated cloaks, one file per take.
python perf1.py <paths.json> <mocap dir> <out dir> take [take ...]"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import inkman, acts, mocap
from body import rot, ex, ey, ez
from acts import ss

FLOOR = (np.zeros((2, 2)), -50., -50., 100.)


def gusts(base, gust, seed=0, turb=.35):
    """Air velocity at the triangle centres: a steady stream with travelling eddies (his frame)."""
    r = np.random.default_rng(seed); K = r.normal(0, 1, (9, 3)) * 2.4; f, a, D = r.uniform(.5, 2.6, 9) * 2 * np.pi, r.uniform(0, 6.3, 9), r.normal(0, 1, (9, 3))
    def w(t, X): b = np.asarray(base(t), float); s = np.linalg.norm(b) * turb + gust; return b + (np.sin(X @ K.T + f * t + a) @ D) / 3 * s
    return w


def take(name, m, mc):
    p = m.p; C = lambda k: mocap.Clip(f'{mc}/{k}.bvh').bind(p); kw = dict(floor=FLOOR)
    if name == 'kneel':        # eleven seconds of waiting; the head lifts at the end
        n = 264; P = [acts.kneel(p, 0, 1 - .62 * ss(150, 215, i), .35 * ss(170, 230, i), breathe=np.sin(i / 24 * 2 * np.pi / 4.2)) for i in range(n)]; return P, dict(pre=74, part=(52, 34), **kw)
    if name == 'rise':         # the sky opens: the wind arrives, he stands
        n = 288; P = [acts.kneel(p, ss(118, 196, i), .38 - .55 * ss(40, 130, i), .35 - .35 * ss(20, 60, i), breathe=np.sin(i / 24 * 2 * np.pi / 3.6)) for i in range(n)]; g = lambda t: np.array([.30, .04, -1.]) * (.9 * ss(2.0, 3.2, t) + 2.7 * ss(3.4, 4.8, t) - 1.5 * ss(7, 10, t)); return P, dict(pre=74, part=(52, 34), wind=gusts(g, .25, 3), **kw)
    if name == 'lift':         # he raises the light to a face that is not there
        out = []
        for i in range(108): k = float(ss(10, 44, i)); L, r = acts.kneel(p, 1., .30 - .42 * k, .10 * k); R = acts.lantern_arm(p, L, r, 'left', .445 + .075 * k, 1.20 + .33 * k, .17 - .05 * k); out.append((acts.hang(p, R, r), r))
        return out, dict(pre=66, part=(64, 14), wind=gusts(lambda t: np.array([.4, 0, -.35]), .2, 10), **kw)
    if name == 'cover':        # the land stands up in front of him; he has one thing left to protect
        n = 132; P = [acts.cover(p, ss(56, 92, i), ss(6, 30, i) * (1 - ss(48, 64, i)), np.sin(i / 24 * 2 * np.pi / 3.)) for i in range(n)]; return P, dict(pre=74, part=(52, 34), wind=gusts(lambda t: np.array([.25, .05, -1.]) * (1.1 + 1.3 * ss(1., 3., t)), .3, 21), **kw)
    if name == 'gale':         # he stands and looks at the country that is being read to him; the wind of the voice takes the cloak
        L, r = acts.kneel(p, 1., .02, -.12); R = acts.lantern_arm(p, L, r, 'left', .30, 1.02, .30, 74); R = acts.hang(p, R, r); return [(R, r)] * 84, dict(pre=60, part=(64, 14), wind=gusts(lambda t: np.array([-3.4, .2, -1.2]) * (.45 + .75 * ss(.3, 1.6, t)), .55, 31, .30), **kw)
    if name == 'dotwalk': return acts.walk(p, C('105_10'), 4.0, 170), dict(pre=54, part=(64, 14), wind=gusts(lambda t: np.array([1.2, 0, -.6]), .3, 5), **kw)
    if name == 'walk': return acts.walk(p, C('105_18'), 3.0, 200), dict(pre=54, part=(64, 14), wind=gusts(lambda t: np.array([.5, 0, -.5]), .2, 6), **kw)
    if name == 'fall': return acts.walk(p, C('90_18'), 0., 84), dict(pre=54, part=(64, 14), wind=gusts(lambda t: np.array([.4, 0, -.4]), .2, 12), **kw)
    if name == 'run':
        q = acts.Loop(C('35_20'), .45); print('stride', round(q.P, 2), 's', q.step.round(2), 'seam', round(q.err, 2)); return acts.walk(p, q, 0., 96), dict(pre=40, part=(64, 14), wind=gusts(lambda t: np.array([.3, 0, -.3]), .2, 13), **kw)
    if name == 'stand':        # one of the four: never moves, only the cloth breathes
        L, r = acts.kneel(p, 1., .35, 0.); R = acts.hang(p, acts.hang(p, L, r), r, 'left'); return [(R, r)] * 60, dict(pre=60, wind=gusts(lambda t: np.array([.9, 0, -.3]), .3, 8), **kw)
    if name == 'salute':
        L = acts.walk(p, C('105_10'), 4.0, 1)[0]; out = []
        for i in range(96): k = float(ss(14, 34, i) - ss(66, 88, i)); R, r = acts.kneel(p, 1., .22 + .10 * k, .30 * k); out.append((acts.salute(p, R, r, k), r))
        return out, dict(pre=66, part=(64, 118), wind=gusts(lambda t: np.array([.5, 0, -.5]), .25, 9), **kw)
    raise KeyError(name)


if __name__ == '__main__':
    paths, mc, out = sys.argv[1:4]; m = inkman.Man(paths)
    for k in sys.argv[4:]:
        t = time.time(); q = k.split(':'); P, kw = take(q[0], m, mc); 
        if len(q) > 1: a, b = (int(v) for v in q[1].split('-')); P = P[a:b]
        kw.setdefault('hood', float(os.environ.get('HOOD', .8))); kw.setdefault('sub', 42); kw.update(part=tuple(float(v) for v in os.environ['PART'].split(','))) if 'PART' in os.environ else None; X, fk = m.run(P, **kw); np.savez(f'{out}/{q[0]}.npz' if len(q) == 1 else f"{out}/{q[0]}_{a}{os.environ.get('TAG', '')}.npz", X=X, G=np.array([g for g, _ in fk], np.float32), o=np.array([o for _, o in fk], np.float32)); print(k, X.shape, round(time.time() - t, 1), 's', flush=True)
