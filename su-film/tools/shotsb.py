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

# 5 the lie that grows out of the page
F['B05'] = ('scene2', json.load(open('/tmp/claude-0/s/673020358756/scratchpad/work/pop1.json')), dict(exposure=.2, white=8, grain=.007))
# 10 under the flare: from straight above the shell hole and the trench that ran into it are a comma, two men in the middle of it
F['B10'] = ('scene3', dict(shot='pit', above=1, pair='uni3/A3_3.npz', yaw=205, eye=[0., -2.03, 36.], at=[0., -2.0, 0.], lens=50, R=16., gap=0,
    tail=[[.85, -.90, 1.10, 1.30], [1.45, -2.5, .98, 1.22], [.95, -4.1, .74, 1.0], [-.55, -5.35, .45, .62], [-2.35, -6.0, .13, .18]],
    litter=[0, 5000, 5200, 420, 1300, 0], sun=[38, 15, 11., [1., .97, .84], .35], sky=DUSK, sky_e=.05, sky_tint=[.55, .72, 1.15], water=.012,
    wire=[[-11.5, 1.6, .3], [-8.8, 2.4, 1.2], [-6.2, 2.0, 2.0], [-3.9, 2.9, .9]], trunks=[[5.4, 1.6, 2.6, .17, 1, 9], [8.6, -3.2, 3.6, .20, 2, -7], [-6.6, -3.6, 2.2, .15, 3, 14], [10.6, 2.0, 1.7, .14, 4, -12], [-10.4, -5.4, 3.1, .19, 5, 6]],
    helmet=[1.35, .70, .02, 40, 152, 12]), dict(exposure=.4, white=8, grain=.009, vignette=.35))
# 11 one drop: seen at its true size
F['B11'] = ('closeup', dict(shot='reading', man=dict(take='lift_70', at=[0., 0.], yaw=205, power=.35), drops=[dict(npz='D1/005.npz', at=[.0006, .0016], above=.0066)], macro=[.0042, -.0465, .0105], aim=[.0004, .0030, .0036], sharp=[0., 0., .0012], lens=92., fstop=9., sun=[118, 15, 6., LOW, .9], sky_e=.42, step=.00010), dict(exposure=.8, white=7))

# 12 the red stops at his feet, and it is the evening sky over the hill
a, f = shots.F['11']; F['B12'] = ('scene2', {**a, 'war': dict(trunks=[[-9.5, 17., 4.4, .20, 1, 8], [7.5, 21., 5.2, .24, 2, -7], [18., 34., 6., .28, 3, 9], [-22., 41., 5.4, .26, 4, -5], [3.2, 46., 4.6, .22, 5, 12], [31., 58., 6.4, .30, 6, 4]], wire=[[[-16., 13.5, .3], [-11.5, 14.2, 1.2], [-7., 13.2, 2.], [-2.8, 14.6, .9]], [[6., 15.5, 1.5], [10.5, 14.4, .4], [15., 15.6, 2.2], [20., 14.8, .7]]], clouds=[soot('column1', [-48, 128], 92), soot('column3', [66, 190], 130)])}, dict(f))

if __name__ == '__main__':
    n, w, q, th, o = sys.argv[1:6]; g, d, f = F[n]; o = json.loads(o); f = {**f, **o.pop('finish', {})}; print(g); print(json.dumps({**d, 'w': int(w), 'spp': int(q), 'threads': int(th), **o})); print(json.dumps(f))
