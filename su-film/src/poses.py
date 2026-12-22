"""Body poses used in the film (local joint rotations). Coordinates: metres, y-up, facing +z, standing height."""
import numpy as np
from body import rot, ex, ey, ez


def lean(R, deg, side=0., twist=0.):
    for k, f in (('spine_1', .3), ('spine_2', .35), ('spine_3', .35)): R[k] = rot(ex, deg * f) @ rot(ez, side * f + 1e-9) @ rot(ey, twist * f + 1e-9)
    return R


def curl(R, side, amounts, spread=0., thumb=(20, 15, 10)):
    """Finger flexion in degrees per finger: index, middle, ring, pinky."""
    s = 1 if side == 'left' else -1
    for f, a, sp in zip(('index', 'middle', 'ring', 'pinky'), amounts, (1.5, .5, -.5, -1.5)):
        ax = np.array([.55 * s, .55, 0.]) * 0 + np.array([0, 0, -s]) * .75 + np.array([.0, 0., 0.]); R[f'{side}_hand_{f}_1'] = rot(np.array([.62, 0, -.75 * s]) * 1. + 0 * ax, a * .8) @ rot(ey, spread * sp + 1e-9)
        for k, w in ((2, 1.0), (3, .75)): R[f'{side}_hand_{f}_{k}'] = rot(np.array([.62, 0, -.75 * s]), a * w)
    return R


def read(P):
    """Seated, both forearms on the table, holding a letter in front of the chest."""
    R = lean({}, 13.); H = P.J[P.j('hips')]; y = H[1] + .30; z = H[2] + .40
    for sd, s in (('left', 1), ('right', -1)):
        R[sd + '_shoulder'] = rot(ey, -9 * s) @ rot(ez, -4 * s); R = P.reach(R, sd, [s * .105, y, z], [s * .55, y - .55, -.25])
    return R


def relax(P):
    """Standing or sitting with the arms hanging naturally."""
    R = lean({}, 3.)
    for sd, s in (('left', 1), ('right', -1)): J = P.J[P.j(sd + '_arm')]; R = P.reach(R, sd, [J[0] + s * .06, J[1] - .50, J[2] + .10], [J[0] + s * .25, J[1] - .3, -.6])
    return R


def write(P):
    """Bent over a desk: right hand holds the pencil on the page, left forearm keeps the paper still."""
    R = lean({}, 21., 2.5, -3.); H = P.J[P.j('hips')]; y = H[1] + .255
    R['left_shoulder'], R['right_shoulder'] = rot(ey, -11) @ rot(ez, -5), rot(ey, 12) @ rot(ez, 4)
    R = P.reach(R, 'left', [.125, y, H[2] + .37], [.52, y - .30, H[2] - .05]); return P.reach(R, 'right', [-.115, y + .012, H[2] + .395], [-.50, y - .30, H[2] - .05])


POSES = dict(read=read, relax=relax, write=write)
