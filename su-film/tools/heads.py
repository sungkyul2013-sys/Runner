"""heads.py '{json}'   only the two men on a grey floor, close on the heads: for judging hair and skin before the big scene"""
import sys, json, math, os; sys.path.insert(0, '/home/user/Runner/su-film/src')
import bpy, numpy as np, stage as T, soldiers2 as S2
from mathutils import Matrix
c = json.loads(sys.argv[-1]); sc = T.fresh(); R = S2.R0
men, gr = S2.pair(c.get('npz', R + '/work/uni3/a3.npz'), Matrix.Identity(4), cap=c.get('cap', R + '/work/uni2/cap.npz') if os.path.exists(c.get('cap', R + '/work/uni2/cap.npz')) else None, who=tuple(c.get('who', ['south', 'north'])))
T.sky(sc, top=[.30, .34, .42], low=[.55, .48, .42], ground=[.10, .08, .06], strength=c.get('sky', .8)); T.sun(sc, *c.get('sun', [112, 22, 6.5, [1., .62, .36], 1.2]))
T.camera(sc, c['eye'], c['at'], c.get('lens', 70.), 0., None, 0.); T.settings(sc, c.get('w', 900), c.get('spp', 40), .02, c.get('aspect', 1.4), 6, threads=c.get('threads', 4)); print('built', flush=True); print('frame', round(T.shoot(sc, c['out']), 1), 's', flush=True)
