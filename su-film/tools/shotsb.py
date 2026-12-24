"""Set B: the battlefield and the letter, cut into each other in the order of time. F[name] = (program, scene, finish)"""
import json, sys; sys.path.insert(0, '/tmp/claude-0/s/673020358756/scratchpad/scripts'); import shots3, shots
DUSK = 'belfast_sunset_puresky'; LOW = [1., .66, .38]; F = {}
soot = lambda n, at, h, k=1.: dict(name=n, at=at, h=h, sun=[.62 * k, .27 * k, .10 * k], sky=[.05, .055, .075], albedo=[.19, .17, .16])

# 1 the hill at dusk
a, f = shots3.F['B01']; F['B01'] = ('scene3', {**a, 'sky': DUSK, 'sky_e': .30, 'sky_tilt': 6, 'sun': [118, 6, 9., [1., .55, .28], .8], 'clouds': [soot('column1', [-62, 150], 120), soot('column3', [92, 235], 165), soot('column5', [-210, 380], 190)]}, {**f, 'exposure': .85, 'haze': [[.42, .25, .15], 120., 900., .50, .0, [.10, .10, .125], .22, .42]})
# 2 the letter in muddy hands
F['B02'] = ('closeup', dict(shot='reading'), dict(exposure=.9, white=7))
# 3 inside the fold: fingers come through the paper sky
F['B03'] = ('scene2', dict(shots.F['02'][0]), dict(shots.F['02'][1]))
# 4 the sky is open, and it has two faces
F['B04'] = ('scene2', dict(shot='land', men=[dict(take='lift_70', at=[0, 0], yaw=262, hand='left', power=10.)], faces=[dict(who='north', look='north_b', az=249, el=19, dist=430, turn=-2, lift=6, tip=3, cry=.7, red=.4), dict(who='south', look='south_b', az=292, el=16.5, dist=415, turn=2, lift=5, tip=-4)], curl=[-9, -20.6, 3.2], eye=[1.2, 10.2, 1.15], at=[-.4, -10, 6.6], lens=21, sky=DUSK, sky_e=.40, sun=[262, 9, 5., LOW, .8], lamps=[[[0, 60, 260], [0, -400, 150], 160, 120, 8.0e5, [1., .80, .60], 150, 'bounce']], focus=0, fstop=1.2, fuzz=500), dict(exposure=.2, white=8, grain=.007, haze=[[.40, .28, .22], 90., 700., .55, .0, [.13, .14, .17], .2, .4]))
# 6 one sheet, four hands' worth of two enemies
F['B06'] = ('closeup', dict(shot='reading', tau=78., halo=.10, sss=.25, through=.5, left=dict(who='north', y=.062), right=dict(who='south', y=.072), sun=[95, 13, 7., [1., .60, .32], .9], sky_e=.42, dist=.44, rise=.012, lens=50., floor=-.6, look=[-.002, .030]), dict(exposure=.7, white=7))
# 7 the shell
F['B07'] = ('scene3', {**shots3.F['B02'][0], 'pair': 'uni3/A3_3.npz', 'yaw': 158, 'eye': [1.7, -5.2, 1.55], 'at': [.1, .4, 1.75], 'lens': 24, 'roll': 5., 'sky': DUSK, 'sky_e': .22, 'sky_tilt': 10, 'sun': [118, 12, 7., [1., .55, .28], 1.], 'clouds': [dict(name='burst2', at=[-5.5, 15.], h=17., dz=-1.2, sun=[1.5, .78, .34], sky=[.10, .095, .10], albedo=[.24, .19, .155], k=1.2), soot('column3', [30, 105], 74)], 'embers': 420}, {**shots3.F['B02'][1], 'exposure': 1.0})
# 8 a palm for a roof
F['B08'] = ('scene2', None, dict(exposure=.2, white=8, grain=.007))
# 9 the embrace
F['B09'] = ('scene3', *shots3.F['B02close'])
# 13 four words, 14 the pencil from below
F['B13'] = ('closeup', dict(shot='writing'), dict(exposure=.9, white=7))
F['B14'] = ('scene2', None, dict(exposure=.2, white=8, grain=.007))
t = json.load(open('/tmp/claude-0/s/673020358756/scratchpad/work/tests_b.json'))
for k, n in (('B08', 'r1'), ('B14', 'p1')): F[k] = (F[k][0], {q: v for q, v in t[n].items() if q not in ('w', 'spp', 'threads')}, F[k][2])
F['B08'][1]['earth'] = dict(at=[2., 9., 9.], spread=[11., 7., 6.], n=170, grains=5200, kick=.2, shutter=.006, tone=[.92, .70, .50], fallen=500, fall_r=11., big=[[-9., 9., 5.2, .8, 20, 35, 10, 0], [12., 13., 8.0, 1.0, 60, 80, 0, 2]])

if __name__ == '__main__':
    n, w, q, th, o = sys.argv[1:6]; g, d, f = F[n]; o = json.loads(o); f = {**f, **o.pop('finish', {})}; print(g); print(json.dumps({**d, 'w': int(w), 'spp': int(q), 'threads': int(th), **o})); print(json.dumps(f))
