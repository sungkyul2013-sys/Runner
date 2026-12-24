"""refine.py in.npz out.npz rounds '{HOLD json}' [out.jpg]   keeps a good embrace and only settles it: small turns, heads closer, no joint far from where it was"""
import os, sys, json, time, numpy as np; os.environ['HOLD'] = sys.argv[4]; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, hold, hug, headmesh as hm
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = hold.cfg(); s = hold.Hold(p, c); H = np.load(sys.argv[1]); say = lambda *a: print(*a, flush=True)
P = {k: ({n: r for n, r in zip(p.names, H[k + '_R'])}, H[k + '_root'].astype(float)) for k in ('south', 'north')}
for k, j, a in c.get('nudge', []): P[k][0][j] = P[k][0][j] @ body.rot(body.ex, a[0] + 1e-6) @ body.rot(body.ez, a[1] + 1e-6) @ body.rot(body.ey, a[2] + 1e-6)
for k, d in c.get('move', {}).items(): P[k] = (hold.legs(p, P[k][0], P[k][1] + np.array(d, float), k, c), P[k][1] + np.array(d, float))
if int(sys.argv[3]): P, X = s.solve(P, int(sys.argv[3]), say)
W = s.report(P, say); hd = {k: W[k][0][p.isHead & (p.V[:, 1] > p.J[p.j('head')][1] - .02)] for k in W}; from scipy.spatial import cKDTree; say('heads apart mm', round(float(cKDTree(hd['south']).query(hd['north'])[0].min() * 1000), 1)); out = {}
for k in P: out |= {k + '_R': np.array([P[k][0].get(n, np.eye(3)) for n in p.names]), k + '_root': P[k][1], k + '_V': W[k][0], k + '_G': W[k][1], k + '_o': W[k][2]}
np.savez(sys.argv[2], **out); say('angles', {k: v['head_on_chest'] for k, v in hold.angles(p, P).items()})
if len(sys.argv) > 5: import pairview, cv2; I = pairview.look(out, ['45,6', '90,6', '180,6', '215,8', '235,8', '270,6']); cv2.imwrite(sys.argv[5], np.vstack([np.hstack(I[:3]), np.hstack(I[3:])]), [1, 90])
say('FINISHED')
