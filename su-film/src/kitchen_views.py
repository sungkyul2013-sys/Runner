import bpy, sys, json, math, time, numpy as np, os
sys.path.insert(0, os.path.dirname(__file__)); import set_kitchen as K
a = json.loads(sys.argv[sys.argv.index('--') + 1]); t = time.time(); sc = K.load(a['blend']); K.night(sc, a.get('window'), a.get('lamp', 26.)); print('loaded', round(time.time() - t, 1), flush=True)
VIEWS = dict(wide=((2.60, 6.9, 1.18), (2.52, 1.9, 1.10), 42, 0), close=((3.02, 3.02, 1.16), (2.43, 2.0, 1.17), 85, 2.0), seat=((2.39, 4.6, 1.2), (2.45, 1.95, 1.12), 50, 2.8))
for v in a['views']:
    t = time.time()
    bpy.data.objects['pendant'].visible_camera = bpy.data.objects['pendant'].visible_glossy = v != 'pano'
    if v == 'pano': c = bpy.data.cameras.new('p'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; o = bpy.data.objects.new('p', c); o.location = (2.40, 2.02, 1.19); o.rotation_euler = (math.pi / 2, 0, math.pi); sc.collection.objects.link(o); sc.camera = o; K.quality(sc, a.get('spp', 48), (1024, 512), a['out'] + '/pano.exr', a.get('lim', '1024'), 'OPEN_EXR')
    elif v == 'plate': K.camera(sc, a['cam'][0], a['cam'][1], a.get('plate_lens', 70)); K.quality(sc, a.get('spp', 48), (1600, 670), a['out'] + '/close.exr', a.get('lim', '1024'), 'OPEN_EXR')
    else: loc, at, lens, f = VIEWS[v]; K.camera(sc, loc, at, lens, f); K.quality(sc, a.get('spp', 24), a.get('res', [960, 402]), f"{a['out']}/{v}.jpg", a.get('lim', '1024'))
    bpy.ops.render.render(write_still=True); print(v, round(time.time() - t, 1), 's', flush=True)
