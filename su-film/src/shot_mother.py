"""Shot 16: she reads the letter at the kitchen table. python shot_mother.py -- '{json}'"""
import bpy, sys, os, json, math, time, numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(__file__))
import cast, body as bd, set_kitchen as K
from actor import G, nodes, Z

a = json.loads(sys.argv[sys.argv.index('--') + 1]); p = json.load(open(a['paths'])); T0 = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
A = cast.Actor('mother', p, outfit=a.get('wear', 'read'), density=a.get('density', 1.), root=(2.39, 1.93, a.get('dz', -.38)), yaw=math.pi, cfg=a.get('hair'), fuzz=a.get('fuzz', True)); print('actor', round(time.time() - T0, 1), flush=True)
Pf = cast.Performance(p['gnm'], f"{p['actors']}/mother/base.npz", p['perf'] + '/' + a.get('fit', 'fit_a.npz')); base = bd.rot(bd.ex, a.get('pitch', 8.)) @ bd.rot(bd.ey, a.get('turn', 0.) + 1e-9)


for kw in a.get('tears', ()): A.tear(**kw)


def play(src):
    Vh, N, Hd = Pf.at(src); return A.play(Vh, base @ N, Hd, breath=.5 * math.sin(src / 25 * 1.7), flush=a.get('flush', .25), pupil=a.get('pupil', 2.5), brim=a.get('brim', .08), run=a.get('run', ()))


play(a.get('src', [0])[0]); W = lambda v: Vector((2.39 - v[0], 1.93 + v[2], v[1] + a.get('dz', -.38)))      # standing frame -> kitchen
eyeL, eyeR = (W(A.H.eyes[s]['pos']) for s in ('left', 'right')); mid = (eyeL + eyeR) / 2; print('eyes at', [round(x, 3) for x in mid])
# ---- world and lights from the set
w = bpy.data.worlds.new('w'); w.use_nodes = True; t = w.node_tree; g = G(t); bg = t.nodes['Background']; tc = g.new('TexCoord'); mp = g.new('Mapping', {'vector_type': 'POINT'}); g.set(mp, 'Vector', tc.outputs['Generated']); g.set(mp, 'Rotation', (0, 0, math.pi / 2)); im = bpy.data.images.load(p['plates'] + '/pano.exr'); e = g.new('TexEnvironment', {'image': im}); g.set(e, 'Vector', mp.outputs[0]); t.links.new(e.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = a.get('env', 1.); sc.world = w
r = a.get('lamp_r', .085); th = np.linspace(.01, math.pi - .01, 40); lm = K.emit('opal', K.K(2700), a.get('lamp', 46.)); lamp = K.lathe('pendant', np.c_[np.sin(th) * r, np.cos(th) * r], lm, Vector(a.get('lamp_at', (2.76, 2.50, 1.60)))); K.area('moon', (2.54, .02, 1.75), (2.45, 2.0, 1.25), 1.75, 1.0, a.get('moon', 9.), K.K(9000), 150)
if a.get('rim', 0): K.area('rim', (1.75, 1.15, 1.85), (2.40, 1.95, 1.25), .35, .9, a['rim'], K.K(6500), 110)
# ---- table and letter: they throw warm light back up onto her face
def card(name, c, sx, sy, rot, col, rough=.5):
    me = bpy.data.meshes.new(name); me.from_pydata([(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; me.materials.append(m); o = bpy.data.objects.new(name, me); o.location = c; o.rotation_euler = rot; sc.collection.objects.link(o); return o
card('table', (2.67, 2.555, .74), 1.30, .85, (0, 0, 0), (.62, .58, .53), .35); card('letter', (2.39, 2.37, .87), .21, .297, (math.radians(-38), 0, 0), (.80, .77, .68), .6)
# ---- camera and background plate
cy, cp, cd = math.radians(a.get('cam_yaw', -26)), math.radians(a.get('cam_pitch', -3)), a.get('cam_dist', 1.05); aim = Vector(a['aim_at']) if 'aim_at' in a else mid + Vector(a.get('aim', (0, 0, -.045))); loc = aim + Vector((math.sin(cy) * math.cos(cp), math.cos(cy) * math.cos(cp), math.sin(cp))) * cd; near = eyeL if (eyeL - loc).length < (eyeR - loc).length else eyeR; cam = K.camera(sc, loc, aim, a.get('lens', 85), a.get('fstop', 2.2)); fwd = (aim - loc).normalized(); cam.data.dof.focus_distance = (near - loc).dot(fwd) - .012
if a.get('plate', True) and os.path.exists(p['plates'] + '/close.exr'):
    m, t, out = nodes('plate'); g = G(t); n = g.img(p['plates'] + '/close.exr'); n.image.colorspace_settings.name = 'Linear Rec.709'; e = g.new('Emission', Strength=a.get('plate_gain', 1.)); g.set(e, 'Color', n.outputs[0]); t.links.new(e.outputs[0], out.inputs[0]); D = 3.2; hw = D * 36 / a.get('plate_lens', 70) / 2; hh = hw * 402 / 960; me = bpy.data.meshes.new('plate'); me.from_pydata([(-hw, -hh, -D), (hw, -hh, -D), (hw, hh, -D), (-hw, hh, -D)], [], [(0, 1, 2, 3)]); u = me.uv_layers.new(); [setattr(u.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; me.materials.append(m); o = bpy.data.objects.new('plate', me); o.parent = cam; sc.collection.objects.link(o)
    for k in ('visible_diffuse', 'visible_glossy', 'visible_shadow', 'visible_volume_scatter'): setattr(o, k, False)
K.quality(sc, a.get('spp', 32), a.get('res', [960, 402]), a['out'], '4096', thr=a.get('thr', .02)); sc.render.use_simplify = False; sc.cycles.texture_limit_render = 'OFF'; sc.view_settings.exposure = a.get('exp', 0.); sc.cycles.sample_clamp_indirect = 8; sc.cycles.max_bounces = 12; sc.cycles.transparent_max_bounces = 32; print('ready', round(time.time() - T0, 1), flush=True)
for i, src in enumerate(a.get('src', [0])):
    if i: play(src)
    sc.render.filepath = a['out'] if len(a.get('src', [0])) == 1 else a['out'].replace('.jpg', f'_{i:04d}.jpg'); t = time.time(); bpy.ops.render.render(write_still=True); print('frame', src, round(time.time() - t, 1), 's', flush=True)
