import bpy, os, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage as T, volume as V, paperworld as W
sc = T.fresh(); n = (60, 60, 60); g = np.stack(np.meshgrid(*[np.linspace(-1, 1, m) for m in n], indexing='ij')); D = np.clip(1 - np.sqrt((g ** 2).sum(0)) * 1.3, 0, 1) * (np.sin(g[0] * 9) * .5 + .6); v = V.Volume('puff', n, .05, (-1.5, -1.5, 0), col=(.5, .42, .34), dens=6.); v.set(D)
me = bpy.data.meshes.new('f'); me.from_pydata([(-9, -9, 0), (9, -9, 0), (9, 9, 0), (-9, 9, 0)], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new('f', me); sc.collection.objects.link(o)
T.sky(sc); T.sun(sc, 200, 30, 4.); T.camera(sc, (0, -7, 1.6), (0, 0, 1.3), 40); T.settings(sc, 480, 24); sc.cycles.volume_bounces = 1; print('render', round(T.shoot(sc, sys.argv[-1]), 1))
