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
# 10 under the flare: from straight above, the shell hole and the trench that ran into it are the comma of the letter - the same outline, 2 m of hill for every mm
F['B10'] = ('scene3', dict(shot='pit', above=1, pair=None, stand=['../uni3/E1_12.npz', .12, -.42, 172], bags={'blown': 34, 'gone': .16}, lamps=[[-.34, -.62, .62, 26., [1., .50, .19], .05]], look={'k': .5}, eye=[-.875, -4.26, 46.5], at=[-.875, -4.25, 0.], lens=50, R=23., gap=0,
    tail=[[.30, -.5, 1.44, 1.32], [.57, -1.62, 1.39, 1.29], [.73, -2.77, 1.17, 1.16], [.74, -3.94, 1.20, 1.14], [.60, -5.06, .99, .98], [.30, -6.18, .91, .92], [-.14, -7.25, .83, .85], [-.72, -8.27, .63, .68], [-1.38, -9.21, .56, .62], [-2.12, -10.09, .42, .50], [-2.91, -10.9, .19, .26]],
    litter=[0, 2500, 900, 46, 700, 0], sun=[152, 19, 12., [.97, 1., .90], .35], sky=DUSK, sky_e=.16, sky_tint=[.50, .70, 1.20], water=None,
    wire=[[-13.5, 1.0, .3], [-10.4, 2.0, 1.2], [-7.4, 1.4, 2.0], [-4.6, 2.2, .9]], trunks=[[6.6, .8, 2.6, .17, 1, 9], [10.4, -4.4, 3.6, .20, 2, -7], [-8.0, -5.2, 2.4, .15, 3, 14], [12.6, 1.4, 1.7, .14, 4, -12], [-13.2, -7.6, 3.1, .19, 5, 6]],
    helmet=[1.35, .70, .02, 40, 152, 12]), dict(exposure=.58, white=8, contrast=1.16, sat=.86, grain=.009, vignette=.50))
# 11 one drop: seen at its true size
F['B11'] = ('closeup', dict(shot='reading', man=dict(take='lift_70', at=[0., 0.], yaw=205, power=.35), drops=[dict(npz='D1/005.npz', at=[.0005, .0004], above=.0074)], macro=[.0030, -.0470, .0088], aim=[.0002, .0004, .0046], sharp=[0., 0., .0036], lens=70., fstop=56., sun=[108, 17, 6., [1., .89, .74], .8], sky_e=.5, paper=dict(rule=[.12, .17, .36], aged=.5, white=[.77, .73, .66]), step=.00010), dict(exposure=.8, white=8, sat=.94))

# 12 the red stops at his feet, and it is the evening sky over the hill
a, f = shots.F['11']; F['B12'] = ('scene2', {**a, 'war': dict(trunks=[[-9.5, 17., 4.4, .20, 1, 8], [7.5, 21., 5.2, .24, 2, -7], [18., 34., 6., .28, 3, 9], [-22., 41., 5.4, .26, 4, -5], [3.2, 46., 4.6, .22, 5, 12], [31., 58., 6.4, .30, 6, 4]], wire=[[[-16., 13.5, .3], [-11.5, 14.2, 1.2], [-7., 13.2, 2.], [-2.8, 14.6, .9]], [[6., 15.5, 1.5], [10.5, 14.4, .4], [15., 15.6, 2.2], [20., 14.8, .7]]], clouds=[soot('column1', [-48, 128], 92), soot('column3', [66, 190], 130)])}, dict(f))

# 15 the letter is folded away: the upper half comes over, the light goes out line by line
F['B15'] = ('closeup', dict(shot='reading', lift=112., tau=40., halo=.12, sss=.25, through=.42, left=dict(who='south', y=.040), right=dict(who='south', y=.044), sun=[100, 9, 6., LOW, .9], sky_e=.40, dist=.40, rise=.060, lens=50., floor=-.5, look=[-.002, .040], fstop=4.), dict(exposure=.8, white=7))
# T1 the hill turns over, tile by tile, and its other side is the letter (t = 0, 18, 52, 95, 240)
F['T1'] = ('scene3', dict(shot='wave', above=280., at=[14., 38.], tile_m=3.2, front=36., t=52., sun=[122, 14, 9.5, [1., .80, .57], .8], sky=DUSK, sky_e=.50, lens=60, hop=6., stumps_n=260, ground={'scrub': 1., 'tone': [.96, .99, 1.]}, paper={'rule': [.16, .22, .40]}), dict(exposure=.72, white=8, contrast=1.08, grain=.007))
# T3 the field folds itself up out of the sentence (popup.open = 0, .35, .7, 1)
g_, a_, f_ = F['B05']; F['T3'] = (g_, a_, f_)

# T2 the flare comes down, every shadow on the hill turns with it; when it stands where the letter's lamp stands, the earth turns to paper (match.py: B10 -> A14)
g_, a_, f_ = F['B10']; F['T2'] = (g_, {**a_, 'suns': [[62, 34], [100, 27], [152, 19]]}, f_)
# T4 the clock on the paper goes on turning: the man on his full stop, his own shadow for a hand
a_, f_ = shots.F['08']; F['T4'] = ('scene2', {**a_, 'suns': [[152, 19], [205, 14], [-28, 13]]}, f_)
# T5 the camera sinks from the red lake to its edge, and the edge is the horizon of the evening
g_, a_, f_ = F['B12']; F['T5a'] = (g_, {**a_, 'eye': [-3.4, -15.5, 15.], 'at': [.3, .8, 0.], 'lens': 26, 'fnear': 6., 'frmax': 40, 'fstop': 4.}, f_); F['T5b'] = (g_, {**a_, 'eye': [-2.3, -8.6, 4.4], 'at': [.25, .5, .6], 'lens': 28, 'fnear': 3., 'frmax': 24, 'fstop': 2.8}, f_)
# T6 from the hand to the man on the full stop in one move
g_, a_, f_ = F['B13']; F['T6'] = (g_, {**a_, 'lead': .9, 'man': dict(take='gale_0', at=[.00012, 0.], yaw=12, frame=35, power=.35), 'push': .5, 'step': .00010}, f_)
# T7 the sheet closes over the light: the upper half comes down, and what is left is the dark of the pocket (then B03 / A01)
g_, a_, f_ = F['B15']; F['T7'] = (g_, {**a_, 'lift': 150.}, f_)

if __name__ == '__main__':
    n, w, q, th, o = sys.argv[1:6]; g, d, f = F[n]; o = json.loads(o); f = {**f, **o.pop('finish', {})}; o = {k: ({**d[k], **v} if isinstance(v, dict) and isinstance(d.get(k), dict) else v) for k, v in o.items()}; print(g); print(json.dumps({**d, 'w': int(w), 'spp': int(q), 'threads': int(th), **o})); print(json.dumps(f))
