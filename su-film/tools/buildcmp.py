import os, sys, json, numpy as np; sys.path.insert(0, '/home/user/Runner/su-film/src'); import body
Q = json.load(open('/tmp/claude-0/s/673020358756/scratchpad/paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); own = p.own; V = p.V; print(os.environ.get('BUILD'), 'height', round(float(np.ptp(V[:, 1])), 3), 'lowest', round(float(V[:, 1].min()), 3))
for n in ('hips', 'spine_1', 'spine_2', 'spine_3', 'neck', 'head', 'left_shoulder', 'left_arm', 'left_elbow', 'left_hand', 'left_hand_middle_1', 'left_leg', 'left_knee', 'left_foot'):
    try: print(f'{n:20s}', p.J[p.j(n)].round(3).tolist())
    except Exception as e: print(n, '-')
arm = np.array([any(t in q for t in ('arm', 'elbow', 'hand')) for q in own])
for y in (1.45, 1.40, 1.35, 1.30, 1.25, 1.2, 1.1, 1.0, .95, .9, .85, .8): m = (abs(V[:, 1] - y) < .008) & ~arm & ~p.isHead; q = V[m]; print(y, 'width', np.ptp(q[:, 0]).round(3), 'depth', np.ptp(q[:, 2]).round(3), 'z', q[:, 2].min().round(3), q[:, 2].max().round(3)) if len(q) else None
u = p.J[p.j('left_elbow')] - p.J[p.j('left_arm')]; print('arm dir', (u / np.linalg.norm(u)).round(3), 'lengths', np.linalg.norm(u).round(3), np.linalg.norm(p.J[p.j('left_hand')] - p.J[p.j('left_elbow')]).round(3))
for d in (.05, .12, .20): c = p.J[p.j('left_arm')] + u / np.linalg.norm(u) * d; m = np.array([any(t in q for t in ('left_arm',)) for q in own]) & (abs((V - c) @ (u / np.linalg.norm(u))) < .008); q = V[m] - c; print('upper arm radius at', d, np.linalg.norm(q, axis=1).mean().round(4))
