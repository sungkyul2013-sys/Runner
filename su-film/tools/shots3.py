"""Set B: the human half. python shots3.py name w spp threads -> two json lines (scene, finish)"""
import json, sys
F = {}
F['B01'] = (dict(shot='aerial', eye=[24, -160, 96], at=[0, 90, 38], lens=24, sun=[122, 7, 17., [1., .66, .36], .8], sky='kloppenheim_06_puresky', sky_e=.85, wet=.6,
    clouds=[dict(name='column1', at=[-62, 150], h=120, sun=[.8, .50, .26], sky=[.10, .11, .135], albedo=[.42, .38, .35]), dict(name='column3', at=[92, 235], h=165, sun=[.8, .50, .26], sky=[.10, .11, .135], albedo=[.36, .33, .31]), dict(name='column5', at=[-210, 380], h=190, sun=[.8, .50, .26], sky=[.11, .12, .145], albedo=[.5, .46, .43])],
    fires=[[-62, 150, 5000., .8], [92, 235, 5000., .8]]),
    dict(exposure=.55, white=7, haze=[[.62, .39, .21], 120., 900., .55, .0, [.13, .145, .175], .22, .42], bloom=.14))

# two enemies in the shell hole that is the full stop of the hill
F['B02'] = (dict(shot='pit', pair='uni3/a3.npz', eye=[1.0, -4.75, 2.05], at=[.0, .1, 1.02], lens=26, yaw=141, sun=[118, 5, 5., [1., .60, .34], 1.2], sky='kloppenheim_06_puresky', sky_e=.42, water=.012,
    clouds=[dict(name='column1', at=[-24, 62], h=46, sun=[.75, .42, .20], sky=[.085, .10, .13], albedo=[.42, .38, .35]), dict(name='column3', at=[30, 105], h=74, sun=[.75, .42, .20], sky=[.085, .10, .13], albedo=[.36, .33, .31])],
    lamps=[[-5.6, 9.5, 2.3, 900., [1., .42, .14], .8], [6.0, 14., 2.6, 1200., [1., .45, .16], .9]], keys=[[[-3.3, 4.4, 3.2], [0, 0, .8], 1.8, 1.2, 210., [1., .43, .17], 110, 'fire'], [[-1.5, 3.1, 2.7], [0, 0, .85], .7, .5, 95., [1., .47, .20], 34, 'rim'], [[3.6, 2.2, 4.5], [0, 0, .8], 2.5, 2.0, 26., [.55, .70, 1.], 120, 'dusk']],
    embers=46, helmet=[.95, -.85, .02, 40, 152, 12], crumbs=14000,
    wire=[[-4.9, 3.4, .3], [-3.0, 3.8, 1.2], [-.9, 4.2, 2.0], [1.4, 4.1, .9], [3.6, 3.6, 1.5], [5.6, 3.1, .4]], trunks=[[-4.4, 9.5, 3.4, .20, 1, 7], [2.6, 11., 4.0, .24, 2, -6], [8.5, 17., 5., .3, 3, 9]],
    props=[['bolt_action_rifle_7_62', -.95, -.75, .06, 28, 78, 0, 1., ['bolt_action_rifle_7_62'], .5], ['old_military_crate', 1.85, 1.15, .02, -24, 6, -14, .55, None, .42], ['root_cluster_02', -1.75, .9, .10, 60, 35, 0, .55, ['root_cluster_02_f'], .4]]),
    dict(exposure=.86, white=7, haze=[[.20, .19, .20], 6., 60., .55, .0, [.12, .135, .165], .2, .4], bloom=.14))

# the same two, close: his face when the boy cannot see it
F['B02close'] = ({**F['B02'][0], 'pair': 'uni3/A3_3.npz', 'yaw': 158, 'eye': [.70, -1.95, .66], 'at': [-.02, .08, .97], 'lens': 42, 'fstop': 2.4, 'focus': [.056, .159, 1.092], 'helmet': [.55, .75, .06, 215, 24, -8], 'embers': 110,
    'sky': 'belfast_sunset_puresky', 'sky_e': .17, 'sky_tilt': 13, 'sun': [112, 22, 6.5, [1., .55, .28], 1.2], 'trunks': [[-6.9, 10.5, 3.4, .20, 1, 7], [-1.3, 13., 3.0, .24, 2, -6], [5.5, 17., 5., .3, 3, 9]],
    'keys': [[[-3.3, 4.4, 3.2], [0, 0, .8], 1.8, 1.2, 95., [1., .52, .25], 110, 'fire'], [[-1.5, 3.1, 2.7], [0, 0, .85], .7, .5, 95., [1., .47, .20], 34, 'rim'], [[2.0, -2.5, 2.7], [0, 0, 1.0], 2.2, 1.8, 9., [.74, .84, 1.], 140, 'sky'], [[-2.0, -1.0, .50], [0, 0, 1.02], .55, .45, 2.0, [1., .68, .46], 120, 'embers'], [[.1, -.7, 3.6], [0, 0, 1.0], 3.4, 2.8, 15., [.72, .83, 1.], 160, 'dome']],
    'clouds': [dict(name='column1', at=[-24, 62], h=46, sun=[.62, .27, .10], sky=[.05, .055, .075], albedo=[.20, .18, .17]), dict(name='column3', at=[30, 105], h=74, sun=[.62, .27, .10], sky=[.05, .055, .075], albedo=[.18, .165, .155])],
    'props': [['bolt_action_rifle_7_62', -1.15, .98, .035, 24, 82, 0, 1., ['bolt_action_rifle_7_62'], .5]]}, {**F['B02'][1], 'exposure': 1.25, 'bloom': .045, 'halation': .008, 'contrast': 1.2, 'haze': [[.20, .19, .20], 3.4, 16., .40, .0, [.12, .135, .165], .2, .4]})

def job(n, w, spp, th): d, f = F[n]; return {**d, 'w': w, 'spp': spp, 'threads': th}, f


if __name__ == '__main__':
    a, b = job(sys.argv[1], *map(int, sys.argv[2:5])); print(json.dumps(a)); print(json.dumps(b))
