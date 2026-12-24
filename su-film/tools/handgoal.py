"""handgoal.py pose.npz '{HOLD}'   how far each hand is from where it was meant to lie"""
import os, sys, json, numpy as np; os.environ['HOLD'] = sys.argv[2] if len(sys.argv) > 2 else '{}'; sys.path[:0] = ['/home/user/Runner/su-film/src']; import body, hold
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = hold.cfg(); H = np.load(sys.argv[1]); P = {k: ({n: r for n, r in zip(p.names, H[k + '_R'])}, H[k + '_root'].astype(float)) for k in ('south', 'north')}; T = hold.targets(p, P, c)
for k in P:
    G, o = p.fk(*P[k])
    for sd in ('left', 'right'):
        w, e, f, n = T[k][sd]; a = o[p.j(sd + '_hand')]; g = o[p.j(sd + '_hand_middle_1')] - a; g /= np.linalg.norm(g); L = np.linalg.norm(p.J[p.j(sd + '_elbow')] - p.J[p.j(sd + '_arm')]) + np.linalg.norm(p.J[p.j(sd + '_hand')] - p.J[p.j(sd + '_elbow')]); print(k, sd, 'wrist', a.round(3), 'goal', w.round(3), 'off cm', ((a - w) * 100).round(1), 'fingers', g.round(2), 'goal', f.round(2), '| shoulder to goal', round(np.linalg.norm(w - o[p.j(sd + '_arm')]), 3), 'arm', round(L, 3), 'elbow', o[p.j(sd + '_elbow')].round(3), 'shoulder', o[p.j(sd + '_arm')].round(3))
