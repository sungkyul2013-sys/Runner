"""Recorded human movement (CMU motion capture, free use) carried onto our own body.
Clip(path) -> pose at any time as {joint: local rotation}, root translation; metres, y up, facing +z."""
import os, sys, numpy as np
from scipy.spatial.transform import Rotation as Rn, Slerp
sys.path.insert(0, os.path.dirname(__file__))
from body import between

MAP = dict(hips='Hips', spine_1='LowerBack', spine_2='Spine', spine_3='Spine1', neck='Neck1', head='Head', left_shoulder='LeftShoulder', left_arm='LeftArm', left_elbow='LeftForeArm', left_hand='LeftHand', right_shoulder='RightShoulder', right_arm='RightArm', right_elbow='RightForeArm', right_hand='RightHand', left_leg='LeftUpLeg', left_knee='LeftLeg', left_foot='LeftFoot', right_leg='RightUpLeg', right_knee='RightLeg', right_foot='RightFoot')
NEXT = dict(left_arm='left_elbow', left_elbow='left_hand', left_hand='left_hand_middle_1', right_arm='right_elbow', right_elbow='right_hand', right_hand='right_hand_middle_1', left_leg='left_knee', left_knee='left_foot', right_leg='right_knee', right_knee='right_foot', left_foot='left_toe_base', right_foot='right_toe_base')


class Clip:
    def __init__(s, path):
        names, par, off, chan, stack = [], [], [], [], []; f = open(path); 
        for ln in f:
            w = ln.split()
            if not w: continue
            if w[0] in ('ROOT', 'JOINT'): names.append(w[1]); par.append(stack[-1] if stack else -1); last = len(names) - 1
            elif w[0] == 'End': names.append(names[last] + '_end'); par.append(last); last = len(names) - 1; chan.append((last, []))
            elif w[0] == '{': stack.append(last)
            elif w[0] == '}': stack.pop(); last = stack[-1] if stack else 0
            elif w[0] == 'OFFSET': off.append([float(x) for x in w[1:4]])
            elif w[0] == 'CHANNELS': chan.append((last, w[2:]))
            elif w[0] == 'Frames:': n = int(w[1])
            elif w[0] == 'Frame': s.dt = float(w[2]); break
        D = np.array(f.read().split(), float).reshape(n, -1); s.names, s.par, s.off, s.n = names, np.array(par), np.array(off), n; s.L = np.tile(np.eye(3), (n, len(names), 1, 1)); k = 0
        for j, c in chan:
            if not c: continue
            rc = [i for i, x in enumerate(c) if 'rot' in x]; pc = [i for i, x in enumerate(c) if 'pos' in x]
            if pc: s.root = D[:, [k + i for i in pc]]
            s.L[:, j] = Rn.from_euler(''.join(c[i][0] for i in rc), D[:, [k + i for i in rc]], degrees=True).as_matrix(); k += len(c)
        s.G = np.empty_like(s.L); s.P = np.empty((n, len(names), 3))
        for j, p in enumerate(s.par):
            if p < 0: s.G[:, j], s.P[:, j] = s.L[:, j], s.root
            else: s.G[:, j] = s.G[:, p] @ s.L[:, j]; s.P[:, j] = s.P[:, p] + np.einsum('nij,j->ni', s.G[:, p], s.off[j])
        g = [names.index(x) for x in ('LeftUpLeg', 'LeftLeg', 'LeftFoot')]; s.leg = np.linalg.norm(s.off[g[1]]) + np.linalg.norm(s.off[g[2]]); s.ix = {x: i for i, x in enumerate(names)}
    def bind(s, person):
        """Frame 0 is a T-pose: learn how each of our bones sits against the recorded one there."""
        J = person.J; s.B = person; s.scale = (np.linalg.norm(J[person.j('left_knee')] - J[person.j('left_leg')]) + np.linalg.norm(J[person.j('left_foot')] - J[person.j('left_knee')])) / s.leg; s.A = {}
        for a, b in MAP.items():
            if a in NEXT and not a.endswith('foot') and not a.endswith('hand'): u = J[person.j(NEXT[a])] - J[person.j(a)]; c = s.P[0, s.ix[MAP[NEXT[a]]]] - s.P[0, s.ix[b]]; s.A[a] = between(u, c)
            elif a.endswith('_hand'): s.A[a] = s.A[a.replace('hand', 'elbow')] if a.replace('hand', 'elbow') in s.A else np.eye(3)
            else: s.A[a] = np.eye(3)
        for sd in ('left', 'right'): s.A[sd + '_hand'] = s.A[sd + '_elbow']
        s.h0 = J[0, 1] - s.P[0, 0, 1] * s.scale; return s
    def at(s, t, smooth=0):
        """Pose at t seconds of the recording. Returns local rotations for our skeleton and the hip translation."""
        f = np.clip(t / s.dt, 1, s.n - 1.001); i = int(f); w = f - i; B = s.B; G = {}
        for a, b in MAP.items():
            j = s.ix[b]; R = Rn.from_matrix(np.stack([s.G[i, j], s.G[i + 1, j]])); r = Slerp([0, 1], R)([w]).as_matrix()[0]; G[a] = r @ s.G[0, j].T @ s.A[a]
        L = {}
        for a in MAP: p = B.names[B.par[B.j(a)]] if B.par[B.j(a)] >= 0 else None; g = G.get(p) if p else None; L[a] = G[a] if p is None else (g if g is not None else np.eye(3)).T @ G[a]
        h = (s.P[i, 0] * (1 - w) + s.P[i + 1, 0] * w) * s.scale; h = h + [0, s.h0, 0]; return L, h - B.J[0]


def lowest(person, R, root, soles): G, o = person.fk(R, root); return person.skin(person.V[soles], person.w[:, soles], G, o)[:, 1].min()
