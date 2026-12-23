"""Second pass on the uniforms: every triangle cut in four (or sixteen), cloth a touch longer than it needs to be and much limper, so the big folds
of the first pass break up into the small sharp creases of washed cotton. python uniform_fine.py paths.json hug.npz coarse.pkl out.npz [levels]"""
import os, sys, json, time, pickle, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uniform2 as U, uniform, tailor as W, body, headmesh as hm


def build(p, h, d): return [U.trousers(k, h) for k in ('south', 'north')], [U.jacket(k, h) for k in ('south', 'north')]


if __name__ == '__main__':
    say = lambda *a: print(*a, flush=True); Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[2]); d = pickle.load(open(sys.argv[3], 'rb')); h = d.get('h', .0115); lv = int(sys.argv[5]) if len(sys.argv) > 5 else 1; T, J = build(p, h, d); fl = U.Ground(p, H).grid(); B = [([H['south_V'], H['north_V']], [hm.normals(H[k + '_V'], p.quads) for k in ('south', 'north')])]; X, Y = d['X'].astype(float), d['Y'].astype(float); assert T[0].n == d['n'] and J[0].n == d['m']; out = {}
    for l in range(lv):
        k = .5 ** l; fr = (26, 14)[min(l, 1)]
        if len(sys.argv) > 6: z = np.load(sys.argv[6]); X, T = np.concatenate([z[f'{w}_trousers_X'] for w in ('south', 'north')]).astype(float), [t.finer() for t in T]                    # trousers of an earlier run
        else: X, T = U.refine(p, B, T, X, (), frames=fr, sub=30, log=say, rough=(.014, .010)[min(l, 1)], bend=(14., 120.)[min(l, 1)], thick=.0030 * k, floor=fl, gsm=280., own=.0046, belt=True)
        n = T[0].n
        Y, J = U.refine(p, B, J, Y, [([X[:n]], T[0].T), ([X[n:]], T[1].T)], frames=fr, sub=30, log=say, rough=(.014, .010)[min(l, 1)], bend=(14., 120.)[min(l, 1)], thick=.0030 * k, floor=fl, gsm=280., own=.0052)
    for q, x, g in (('trousers', X, T), ('jacket', Y, J)):
        for k, who in enumerate(('south', 'north')): a = g[0].n; out |= {f'{who}_{q}_X': (x[:a] if k == 0 else x[a:]).astype(np.float32), f'{who}_{q}_T': g[k].T.astype(np.int32), f'{who}_{q}_uv': g[k].cuv.astype(np.float32), f'{who}_{q}_pid': g[k].pid.astype(np.int8), f'{who}_{q}_names': np.array(g[k].names)}; say(who, q, 'stretch 1/50/99', U.stretch(g[k], x[:a] if k == 0 else x[a:]))
    for who in ('south', 'north'): out |= {who + '_V': H[who + '_V'], who + '_G': H[who + '_G'], who + '_o': H[who + '_o']}
    np.savez(sys.argv[4], **out); say('saved', sys.argv[4])
