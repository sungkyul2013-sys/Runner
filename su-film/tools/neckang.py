"""neckang.py pose.npz...   how each man's head sits on his chest, and the chest on the hips, in the words a physiotherapist would use"""
import sys, json, numpy as np
sys.path.insert(0, '/home/user/Runner/su-film/src'); import body
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz")
def clinical(M):
    """relative rotation -> (bent forward, tipped toward the left shoulder, turned to the left) in degrees"""
    u, f = M[:, 1], M[:, 2]; bend = np.degrees(np.arctan2(u[2], u[1])); side = np.degrees(np.arctan2(u[0], np.hypot(u[1], u[2]))); x = np.array([u[1], -u[0], 0]) if 0 else None
    # turn = what is left after the shortest rotation that brings up to u
    a = np.array([0, 1., 0]); T = body.between(a, u); r = T.T @ M; turn = np.degrees(np.arctan2(r[0, 2], r[0, 0])); return round(bend), round(side), round(turn)
if __name__ == '__main__':
    for fn in sys.argv[1:]:
        d = np.load(fn, allow_pickle=True); print(fn.split('/')[-1])
        for k in ('south', 'north'):
            G = d[k + '_G']; o = d[k + '_o']; j = p.j; W = np.diag([-1., 1, -1]) if k == 'north' else np.eye(3); g = lambda n: G[j(n)]
            print(f'  {k:5s} head on chest', clinical(g('spine_3').T @ g('head')), ' neck joint', clinical(g('spine_3').T @ g('neck')), ' head joint', clinical(g('neck').T @ g('head')), ' chest on hips', clinical(g('hips').T @ g('spine_3')), ' head in world', clinical(g('head')), ' chest in world', clinical(g('spine_3')), 'hips', clinical(g('hips')), 'head at', o[j('head')].round(3), 'neck at', o[j('neck')].round(3))
