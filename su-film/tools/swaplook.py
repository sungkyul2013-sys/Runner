"""swaplook.py out.jpg   the picked pose with the men changed over: numbers and six views (STAND='{json}')"""
import os, sys, json, numpy as np; sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']; import body, stand, hold
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = stand.cfg(); P = stand.swapped(p, S + 'work/pair/' + os.environ.get('BASE', 'S1.npz'), c); W = {k: hold.world(p, k, *P[k])[:2] for k in P}; j = p.j
for k in W:
    V, o = W[k]; G = p.fk(*P[k])[0]; print(k, 'hips', o[j('hips')].round(3), 'chest', o[j('spine_3')].round(3), 'neck', o[j('neck')].round(3), 'head', o[j('head')].round(3), 'shoulders', o[j('left_arm')].round(3), o[j('right_arm')].round(3), 'carriage', np.degrees(hold.carriage(G[j('spine_3')].T @ G[j('head')])).round(0), 'chest tilt', np.degrees(hold.carriage(G[j('spine_3')])).round(0))
print({k: {q: v[q] for q in ('spine', 'elbow_l', 'elbow_r', 'knee_l', 'knee_r')} for k, v in hold.angles(p, P).items()})
hold.picture(sys.argv[1], {k: (W[k][0],) for k in W}, p, views=((180, 2), (150, 6), (210, 6), (90, 6), (270, 6), (0, 6)), at=(0, 1.22, 0), span=1.25, size=(360, 460))
