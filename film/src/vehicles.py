"""Real (CC0) vehicle assets from Poly Haven: a tarp-covered car and a scanned rusty rim + old tyre for the wrecks.

All files live in film/assets/polyhaven/<name>/<name>_2k.gltf (see LICENSE.txt there).  Each asset is imported once per
Blender session; every car then gets cheap object-level instances that share the mesh data (Cycles instancing).
Everything degrades gracefully: `available()` is False when the files are missing and the procedural car is used instead.
"""
import math
import os

import bpy
from mathutils import Matrix, Vector

from .core import MB, link, empty, mix_color, noise_tex, texcoord, math_node, maprange

ASSET_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'assets', 'polyhaven')
_cache = {}


def _path(name):
    for res in ('2k', '1k'):
        p = os.path.join(ASSET_DIR, name, f'{name}_{res}.gltf')
        if os.path.exists(p):
            return p
    return os.path.join(ASSET_DIR, name, f'{name}_2k.gltf')


def available(*names):
    return all(os.path.exists(_path(n)) for n in (names or ('covered_car', 'old_tyre', 'rusted_wheel_rim_01', 'rusted_wheel_rim_02')))


def _bbox(parts):
    pts = [m @ Vector(c) for me, m in parts for c in _corners(me)]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def _corners(me):
    xs = [v.co for v in me.vertices]
    lo = Vector((min(c.x for c in xs), min(c.y for c in xs), min(c.z for c in xs)))
    hi = Vector((max(c.x for c in xs), max(c.y for c in xs), max(c.z for c in xs)))
    return [(x, y, z) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]


def _weather(mat, amount, scale, tint):
    """Dust that settles on up-facing surfaces of an imported glTF material (world-space normal), plus a little extra roughness."""
    if mat is None or not mat.use_nodes:
        return
    mb = MB.__new__(MB)
    mb.m, mb.nt = mat, mat.node_tree
    mb.out = next(n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL')
    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is None:
        return
    sock = bsdf.inputs['Base Color']
    g = mb.n('ShaderNodeNewGeometry')
    d = mb.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    d.inputs[1].default_value = (0, 0, 1)
    mb.l(g.outputs['Normal'], d.inputs[0])
    up = maprange(mb, d.outputs['Value'], 0.15, 0.95)                          # smooth: dust gathers on everything that faces up
    nz = noise_tex(mb, scale, 7.0, 0.6, texcoord(mb).outputs['Object'])
    veil = maprange(mb, nz.outputs['Fac'], 0.25, 0.75, 0.55, 1.0)             # gentle drift pattern, never a hard edge
    mask = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', up, veil), amount, True)
    if sock.is_linked:
        src = sock.links[0].from_socket
        out = mix_color(mb, mask, src, tint)
    else:
        out = mix_color(mb, mask, tuple(sock.default_value)[:3], tint)
    mb.nt.links.new(out, sock)
    rough = bsdf.inputs['Roughness']
    if not rough.is_linked:
        rough.default_value = max(rough.default_value, 0.75)


def load(name, weather=None):
    """Import one asset (once). Returns dict(parts=[(mesh, matrix)], mn, mx) in the asset's own Blender-space frame."""
    if name in _cache:
        return _cache[name]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=_path(name))
    new = [o for o in bpy.data.objects if o not in before]
    parts = [(o.data, o.matrix_world.copy()) for o in new if o.type == 'MESH']
    mn, mx = _bbox(parts)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
    if weather:
        done = set()
        for me, _ in parts:
            for m in me.materials:
                if m is not None and m.name not in done:
                    done.add(m.name)
                    _weather(m, *weather)
    _cache[name] = {'parts': parts, 'mn': mn, 'mx': mx}
    return _cache[name]


def _instance(asset, name, root, local):
    objs = []
    for i, (me, m) in enumerate(asset['parts']):
        o = bpy.data.objects.new(f'{name}_{i}', me)
        link(o, root)
        o.matrix_basis = local @ m
        objs.append(o)
    return objs


def covered_car(name, loc, yaw, sink=0.0, pitch=0.0, roll=0.0, flip=False):
    """Tarp-covered sedan, 4.4 m long, standing on z=0 (origin at the centre of its footprint). Long axis = Y like the procedural cars."""
    a = load('covered_car', weather=(0.60, 5.0, (0.36, 0.27, 0.17)))
    mn, mx = a['mn'], a['mx']
    root = empty(name, loc, (pitch, roll, yaw + (math.pi if flip else 0.0)), size=0.5)
    local = Matrix.Translation(Vector((-(mn.x + mx.x) / 2, -(mn.y + mx.y) / 2, -mn.z)))
    _instance(a, name + '_c', root, local)
    root.location.z -= sink
    return root


def wheel_parts(rim_name, radius=0.40):
    """Tyre + rim, axle along X, centred on the origin, outer tyre radius = `radius`.  Returns list of (mesh, matrix) per side:
    {+1: parts (rim face towards +X), -1: parts (rim face towards -X)}."""
    key = ('wheel', rim_name, radius)
    if key in _cache:
        return _cache[key]
    tyre = load('old_tyre')
    rim = load(rim_name)
    s_t = radius / (max(tyre['mx'].x - tyre['mn'].x, tyre['mx'].z - tyre['mn'].z) / 2)
    d_rim = max(rim['mx'].x - rim['mn'].x, rim['mx'].z - rim['mn'].z)
    s_r = s_t * 0.403 / d_rim * 1.0                      # every rim is scaled to fit the tyre bead (0.403 m at tyre scale 1)
    out = {}
    for side in (1, -1):
        rz = Matrix.Rotation(side * math.pi / 2, 4, 'Z')   # rim face is -Y in the asset: +90 deg turns it towards +X
        lst = []
        for asset, s in ((tyre, s_t), (rim, s_r)):
            c = (asset['mn'] + asset['mx']) / 2
            base = rz @ Matrix.Scale(s, 4) @ Matrix.Translation(-c)
            for me, m in asset['parts']:
                lst.append((me, base @ m))
        out[side] = lst
    _cache[key] = out
    return out


def add_wheel(name, parent, loc, side, rim_name='rusted_wheel_rim_01', radius=0.40):
    objs = []
    for i, (me, m) in enumerate(wheel_parts(rim_name, radius)[side]):
        o = bpy.data.objects.new(f'{name}_{i}', me)
        link(o, parent)
        o.matrix_basis = Matrix.Translation(Vector(loc)) @ m
        objs.append(o)
    return objs
