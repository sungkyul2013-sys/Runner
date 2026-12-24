"""Two soldiers standing in each other's arms, after a recording of two real people and the photograph the director chose:
the southerner has his back to us, the northerner's face looks at us over his right shoulder; one hand high on the back, one at the waist.
python stand.py paths.json recording.pkl frame person_with_his_back_to_us out.npz [preview.jpg]   STAND='{json}' changes CFG, SOLVE=n rounds"""
import os, sys, json, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import body, duet, hug, pair, hold, headmesh as hm
from body import rot, ex, ey, ez
from acts import leg
TURN = pair.TURN
# spots of the hands: part of the other's spine, metres beside and above it, direction of the fingers, elbow, thickness of cloth under the palm (all as their owner sees them)
CFG = dict(curl=dict(north=(12, 14, 17, 21), south=(16, 18, 22, 26)), stiff=1., grid=.020, neck=(6., 7.), torso=(3., 3., 3.), ease=2.5, aim=dict(north=(8., 6., 0.), south=(10., 5., 6.)), bend=.014, feet=dict(north=((.115, .05), (-.115, -.07)), south=((.120, -.06), (-.115, .04))), toe=dict(north=(16, -14), south=(18, -15)), rise=dict(north=.020, south=0.), side=.045, close=0., helmet=dict(south=.040), apart=.205, above=.005,
           bow=dict(north=((0, 0, 0), (0, 0, 0)), south=((0, 0, 0), (0, 0, 0))), spine=dict(north=0., south=0.),
           hands=dict(north=dict(right=('spine_3', -.015, .045, [.88, -.47, 0], [-.44, .10, .02], .036), left=('spine_2', .045, -.095, [-.97, .20, 0], [.42, -.12, -.04], .036)), south=dict(right=('spine_3', -.030, .055, [.92, -.38, 0], [-.42, .12, .02], .036), left=('spine_2', .040, -.060, [-.96, .24, 0], [.42, -.10, -.02], .036))))


def cfg(): c = {k: (dict(v) if isinstance(v, dict) else v) for k, v in CFG.items()}; [c[k].update(v) if isinstance(c.get(k), dict) else c.__setitem__(k, v) for k, v in json.loads(os.environ.get('STAND', '{}')).items()]; return c


def stance(p, R, root, who, c, ground=0.):
    """Both feet flat on the duckboard, knees not quite straight."""
    J = p.J; j = p.j; out = dict(R)
    for i, sd in enumerate(('left', 'right')):
        dx, dz = c['feet'][who][i]; a = J[j(sd + '_foot')]; t = J[j(sd + '_toe_base')] - a; y = np.radians(c['toe'][who][i]); d = np.array([t[0] * np.cos(y) + t[2] * np.sin(y), t[1], t[2] * np.cos(y) - t[0] * np.sin(y)]); h = root + J[0]; A = np.array([h[0] + dx, a[1] + ground + c['rise'][who], h[2] + dz]); out = leg(p, out, root, sd, A, A + [dx * .6, .5, .6], d)
    return out


def start(p, D, f, A, c):
    who = dict(south=A, north=1 - A); P = {k: D.pose(w, f) for k, w in who.items()}; a, b = P['south'][1], P['north'][1]; w = [D.world(i, f, False)[2][p.j('spine_3')] for i in (A, 1 - A)]; u = (w[1] - w[0]) * [1, 0, 1]; Y = rot(ey, -np.degrees(np.arctan2(u[0], u[2])) + c.get('turn', 0.) + 1e-6); m = (a + b) / 2; J = p.J; out = {}
    for k in P:
        R, x = P[k]; R = dict(R); w = Y @ (x - m); w[1] = J[0][1] - c['bend'] + c['rise'][k]; sg = -1 if k == 'north' else 1; w[2] += sg * c['close']; w[0] += sg * c['side']; R['hips'] = Y @ R['hips']
        if k == 'north': w = w @ TURN; R['hips'] = TURN @ R['hips']
        for q in ('left_leg', 'right_leg', 'left_knee', 'right_knee', 'left_foot', 'right_foot', 'left_toe_base', 'right_toe_base'): R.pop(q, None)
        up = R['hips'][:, 1]; R['hips'] = body.between(up, body.nrm(up * [.35, 1, .35]) if hasattr(body, 'nrm') else (up * [.35, 1, .35]) / np.linalg.norm(up * [.35, 1, .35])) @ R['hips']      # the pelvis comes upright: nobody hangs on the other
        root = w - J[0]; R = hold.relaxed(p, R, c['curl'][k])
        for q, a_ in zip(('neck', 'head'), c['bow'][k]): R[q] = R[q] @ rot(ex, a_[0] + 1e-6) @ rot(ez, a_[1] + 1e-6) @ rot(ey, a_[2] + 1e-6)
        for q in ('spine_1', 'spine_2', 'spine_3'): R[q] = R[q] @ rot(ex, c['spine'][k] / 3 + 1e-6)
        out[k] = (stance(p, R, root, k, c), root)
    return out


hold.legs = lambda p, R, root, who, c, ground=.055: stance(p, R, root, who, c)          # everything below the hips stands

if __name__ == '__main__':
    sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import ihload
    say = lambda *a: print(*a, flush=True); Q = json.load(open(sys.argv[1])); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); c = cfg(); D = duet.Duet(p, ihload.load(sys.argv[2])); s = hold.Hold(p, c); s.LO, s.HI = (-.50, .62, -.56), (.50, 1.86, .56); t = time.time(); B = start(p, D, int(sys.argv[3]), int(sys.argv[4]), c)
    n = int(os.environ.get('SOLVE', 0)); B = hold.hands(p, hold.separate(p, B, c, s, say) if n else B, c); P = B
    if n: P, X = s.solve(B, n, say)
    W_ = s.report(P, say); out = {}
    for k in P: out |= {k + '_R': np.array([P[k][0].get(q, np.eye(3)) for q in p.names]), k + '_root': P[k][1], k + '_V': W_[k][0], k + '_G': W_[k][1], k + '_o': W_[k][2]}
    np.savez(sys.argv[5], **out); say('angles', {k: {q: v[q] for q in ('head_on_chest', 'neck_head', 'spine', 'elbow_l', 'elbow_r', 'knee_l', 'knee_r')} for k, v in hold.angles(p, P).items()}); say('lowest', {k: round(float(W_[k][0][:, 1].min()), 3) for k in W_}, round(time.time() - t), 's')
    if len(sys.argv) > 6: hold.picture(sys.argv[6], W_, p, views=((180, 4), (145, 6), (215, 6), (90, 6), (270, 6), (0, 6)), at=(0, 1.22, 0), span=1.25, size=(360, 460))
    say('FINISHED')
