"""Set B: the human half. python shots3.py name w spp threads -> two json lines (scene, finish)"""
import json, sys
F = {}
F['B01'] = (dict(shot='aerial', eye=[24, -160, 96], at=[0, 90, 38], lens=24, sun=[122, 7, 17., [1., .66, .36], .8], sky='kloppenheim_06_puresky', sky_e=.85, wet=.6,
    clouds=[dict(name='column1', at=[-62, 150], h=120, sun=[.8, .50, .26], sky=[.10, .11, .135], albedo=[.42, .38, .35]), dict(name='column3', at=[92, 235], h=165, sun=[.8, .50, .26], sky=[.10, .11, .135], albedo=[.36, .33, .31]), dict(name='column5', at=[-210, 380], h=190, sun=[.8, .50, .26], sky=[.11, .12, .145], albedo=[.5, .46, .43])],
    fires=[[-62, 150, 5000., .8], [92, 235, 5000., .8]]),
    dict(exposure=.55, white=7, haze=[[.62, .39, .21], 120., 900., .55, .0, [.13, .145, .175], .22, .42], bloom=.14))


def job(n, w, spp, th): d, f = F[n]; return {**d, 'w': w, 'spp': spp, 'threads': th}, f


if __name__ == '__main__':
    a, b = job(sys.argv[1], *map(int, sys.argv[2:5])); print(json.dumps(a)); print(json.dumps(b))
