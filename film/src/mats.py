"""Procedural material library (all textures are node-generated, no image assets)."""
import bpy

from .core import (MB, noise_tex, texcoord, math_node, maprange, mix_color, mix_shader, dust_mask, principled,
                   simple_mat, emission_mat)

SAND = (0.36, 0.20, 0.09)
DUST = (0.42, 0.26, 0.14)


def _bump(mb, height, strength=0.3, dist=0.02, normal_in=None):
    b = mb.n('ShaderNodeBump', {'Strength': strength, 'Distance': dist})
    mb.l(height, b.inputs['Height'])
    if normal_in is not None:
        mb.l(normal_in, b.inputs['Normal'])
    return b.outputs['Normal']


def sand(name='Sand', color=SAND, scale=1.0, wet=0.0, green=None, meadow=False):
    """Wind-rippled desert sand.  `green` = socket providing a 0..1 mask that blends in moss/grass colour."""
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    # ripples
    warp = noise_tex(mb, 0.8 * scale, 3.0, 0.5, obj)
    wv = mb.n('ShaderNodeTexWave', {'Scale': 7.0 * scale, 'Distortion': 9.0, 'Detail': 2.0, 'Detail Scale': 1.5, 'Detail Roughness': 0.6},
              wave_type='BANDS', bands_direction='X', wave_profile='SAW')
    mb.l(obj, wv.inputs['Vector'])
    fine = noise_tex(mb, 260.0, 3.0, 0.6, obj)
    big = noise_tex(mb, 0.35 * scale, 3.0, 0.5, obj)
    medium = noise_tex(mb, 5.0 * scale, 5.0, 0.55, obj)
    h = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', wv.outputs['Fac'], 0.55), math_node(mb, 'MULTIPLY', fine.outputs['Fac'], 0.25))
    h = math_node(mb, 'ADD', h, math_node(mb, 'MULTIPLY', medium.outputs['Fac'], 0.35))
    green_sock = None
    if green is not None:
        green_sock = green(mb, obj) if callable(green) else green
        green = green_sock
    if meadow and green_sock is not None:
        h = math_node(mb, 'MULTIPLY', h, math_node(mb, 'SUBTRACT', 1.0, math_node(mb, 'MULTIPLY', green_sock, 0.85)))   # no sand ripples under grass
    nrm = _bump(mb, h, 0.7, 0.05)
    # colour variation
    dark = (color[0] * 0.55, color[1] * 0.5, color[2] * 0.45)
    light = (color[0] * 1.25, color[1] * 1.2, color[2] * 1.15)
    col = mix_color(mb, maprange(mb, big.outputs['Fac'], 0.35, 0.65), dark, light)
    col = mix_color(mb, maprange(mb, medium.outputs['Fac'], 0.4, 0.6, 0, 0.35), col, dark)
    if green is not None:
        grass = mb.n('ShaderNodeTexNoise', {'Scale': 18.0, 'Detail': 6.0})
        mb.l(obj, grass.inputs['Vector'])
        gcol = mix_color(mb, grass.outputs['Fac'], (0.05, 0.12, 0.02), (0.14, 0.28, 0.04))
        if meadow:      # large-scale patchwork: lush green, dry ochre, darker thicket
            pw = noise_tex(mb, 0.035, 4.0, 0.55, obj)
            pw2 = noise_tex(mb, 0.12, 3.0, 0.5, obj)
            gcol = mix_color(mb, maprange(mb, pw.outputs['Fac'], 0.42, 0.62), gcol, (0.20, 0.215, 0.06))
            gcol = mix_color(mb, maprange(mb, pw2.outputs['Fac'], 0.55, 0.75, 0.0, 0.7), gcol, (0.025, 0.07, 0.015))
        col = mix_color(mb, green, col, gcol)
    p = principled(mb, **{'Roughness': 0.9 - 0.25 * wet, 'Specular IOR Level': 0.3 - 0.12 * wet, 'Sheen Weight': 0.25, 'Sheen Roughness': 0.6})
    mb.l(col, p.inputs['Base Color'])
    mb.l(nrm, p.inputs['Normal'])
    if wet > 0:
        darken = mix_color(mb, wet * 0.6, col, (0.02, 0.012, 0.006))
        mb.l(darken, p.inputs['Base Color'])
    return mb.finish(p.outputs['BSDF'])


def cavity(mb, surf, strength=0.85, dist=0.03, color=(0.022, 0.016, 0.011)):
    """Ambient-occlusion driven grime in crevices (cheap, local to the object)."""
    ao = mb.n('ShaderNodeAmbientOcclusion', {'Distance': dist}, samples=4, inside=False, only_local=True)
    mask = math_node(mb, 'SUBTRACT', 1.0, ao.outputs['AO'])
    mask = maprange(mb, mask, 0.12, 0.85, 0.0, strength)
    dirt = principled(mb, **{'Base Color': (*color, 1), 'Roughness': 0.92})
    return mix_shader(mb, mask, surf, dirt.outputs['BSDF'])


def streaks(mb, surf, amount=0.5, color=(0.16, 0.07, 0.03), scale=14.0, stretch=0.06):
    """Vertical rust / oil run-off streaks (noise stretched along object Z)."""
    tc = texcoord(mb)
    mp = mb.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.0, stretch)
    mb.l(tc.outputs['Object'], mp.inputs['Vector'])
    n = noise_tex(mb, scale, 4.0, 0.6, mp.outputs['Vector'])
    m = maprange(mb, n.outputs['Fac'], 0.52, 0.72, 0.0, amount)
    rp = principled(mb, **{'Base Color': (*color, 1), 'Roughness': 0.7, 'Metallic': 0.3})
    return mix_shader(mb, m, surf, rp.outputs['BSDF'])


def rock(name='Rock', color=(0.30, 0.20, 0.13), dust=0.7):
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    n1 = noise_tex(mb, 3.0, 6.0, 0.6, obj, 0.3)
    vor = mb.n('ShaderNodeTexVoronoi', {'Scale': 6.0, 'Randomness': 1.0}, feature='DISTANCE_TO_EDGE')
    mb.l(obj, vor.inputs['Vector'])
    fine = noise_tex(mb, 90.0, 4.0, 0.6, obj)
    col = mix_color(mb, maprange(mb, n1.outputs['Fac'], 0.3, 0.7), (color[0] * 0.45, color[1] * 0.45, color[2] * 0.45), (color[0] * 1.5, color[1] * 1.4, color[2] * 1.3))
    crack = maprange(mb, vor.outputs['Distance'], 0.0, 0.07, 0.25, 1.0)
    col = mix_color(mb, math_node(mb, 'SUBTRACT', 1.0, crack), col, (0.02, 0.015, 0.01))
    h = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', n1.outputs['Fac'], 0.8), math_node(mb, 'MULTIPLY', crack, 0.5))
    h = math_node(mb, 'ADD', h, math_node(mb, 'MULTIPLY', fine.outputs['Fac'], 0.15))
    nrm = _bump(mb, h, 1.2, 0.12)
    p = principled(mb, Roughness=0.85)
    mb.l(col, p.inputs['Base Color'])
    mb.l(nrm, p.inputs['Normal'])
    dm = dust_mask(mb, dust, 14.0, 0.2, 0.7)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, p.outputs['BSDF'], dp.outputs['BSDF']))


def asphalt(name='Asphalt', dust=0.55, stripes=True, stripe_color=(0.55, 0.42, 0.10)):
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    fine = noise_tex(mb, 500.0, 2.0, 0.6, obj)
    mid = noise_tex(mb, 9.0, 5.0, 0.6, obj)
    vor = mb.n('ShaderNodeTexVoronoi', {'Scale': 2.2, 'Randomness': 1.0}, feature='DISTANCE_TO_EDGE')
    mb.l(obj, vor.inputs['Vector'])
    crack = maprange(mb, vor.outputs['Distance'], 0.0, 0.025, 0.0, 1.0)
    base = mix_color(mb, maprange(mb, mid.outputs['Fac'], 0.3, 0.7), (0.012, 0.011, 0.011), (0.06, 0.055, 0.05))
    base = mix_color(mb, math_node(mb, 'SUBTRACT', 1.0, crack), base, (0.002, 0.002, 0.002))
    col = base
    if stripes:
        # centre line along local Y at x ~ 0 (dashed), worn by noise
        sep = mb.n('ShaderNodeSeparateXYZ')
        mb.l(obj, sep.inputs['Vector'])
        ax = math_node(mb, 'ABSOLUTE', sep.outputs['X'])
        line = maprange(mb, ax, 0.09, 0.07, 1.0, 0.0)  # inside 0.08
        line = math_node(mb, 'SUBTRACT', maprange(mb, ax, 0.075, 0.08, 1.0, 0.0), 0.0)
        dash = math_node(mb, 'GREATER_THAN', math_node(mb, 'PINGPONG', sep.outputs['Y'], 3.0), 1.5)
        wear = maprange(mb, mid.outputs['Fac'], 0.4, 0.62)
        m = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', line, dash), wear)
        col = mix_color(mb, m, col, stripe_color)
    h = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', fine.outputs['Fac'], 0.6), math_node(mb, 'MULTIPLY', crack, -0.9))
    nrm = _bump(mb, h, 0.8, 0.02)
    p = principled(mb, Roughness=0.78)
    mb.l(col, p.inputs['Base Color'])
    mb.l(nrm, p.inputs['Normal'])
    dm = dust_mask(mb, dust, 6.0, 0.15, 0.6)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, p.outputs['BSDF'], dp.outputs['BSDF']))


def concrete(name='Concrete', color=(0.30, 0.27, 0.23), dust=0.6, windows=False, win_color=(0.015, 0.02, 0.025), bay=3.2, floor=3.6):
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    mid = noise_tex(mb, 6.0, 6.0, 0.6, obj)
    fine = noise_tex(mb, 160.0, 3.0, 0.6, obj)
    stain = noise_tex(mb, 1.6, 4.0, 0.5, obj, 0.4)
    col = mix_color(mb, maprange(mb, mid.outputs['Fac'], 0.3, 0.7), (color[0] * 0.55,) * 1 + (color[1] * 0.55, color[2] * 0.55), (color[0] * 1.2, color[1] * 1.2, color[2] * 1.2))
    col = mix_color(mb, maprange(mb, stain.outputs['Fac'], 0.5, 0.75, 0, 0.7), col, (0.04, 0.03, 0.025))
    h = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', mid.outputs['Fac'], 0.4), math_node(mb, 'MULTIPLY', fine.outputs['Fac'], 0.3))
    nrm = _bump(mb, h, 0.5, 0.03)
    p = principled(mb, Roughness=0.88)
    mb.l(col, p.inputs['Base Color'])
    mb.l(nrm, p.inputs['Normal'])
    surf = p.outputs['BSDF']
    if windows:
        uv = mb.n('ShaderNodeUVMap')
        sep = mb.n('ShaderNodeSeparateXYZ')
        mb.l(uv.outputs['UV'], sep.inputs['Vector'])
        cu = math_node(mb, 'DIVIDE', sep.outputs['X'], bay)
        cv = math_node(mb, 'DIVIDE', sep.outputs['Y'], floor)
        fu = math_node(mb, 'FRACT', cu)
        fv = math_node(mb, 'FRACT', cv)
        cell = mb.n('ShaderNodeCombineXYZ')
        mb.l(math_node(mb, 'FLOOR', cu), cell.inputs['X'])
        mb.l(math_node(mb, 'FLOOR', cv), cell.inputs['Y'])
        wn = mb.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D')
        mb.l(cell.outputs[0], wn.inputs['Vector'])
        rnd = wn.outputs['Value']
        win = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', math_node(mb, 'GREATER_THAN', fu, 0.14), math_node(mb, 'LESS_THAN', fu, 0.86)),
                        math_node(mb, 'MULTIPLY', math_node(mb, 'GREATER_THAN', fv, 0.22), math_node(mb, 'LESS_THAN', fv, 0.78)))
        win = math_node(mb, 'MULTIPLY', win, math_node(mb, 'GREATER_THAN', cv, 0.6))    # ground floor sealed
        win = math_node(mb, 'MULTIPLY', win, math_node(mb, 'LESS_THAN', rnd, 0.82))    # some windows bricked up
        gp = principled(mb, **{'Base Color': (*win_color, 1), 'Roughness': 0.08, 'Metallic': 0.0, 'Specular IOR Level': 0.9})
        surf = mix_shader(mb, win, surf, gp.outputs['BSDF'])
    dm = dust_mask(mb, dust, 10.0, 0.2, 0.65)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, surf, dp.outputs['BSDF']))


def rust_metal(name='RustMetal', base=(0.25, 0.12, 0.07), dust=0.6, rough=0.65):
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    n1 = noise_tex(mb, 5.0, 6.0, 0.6, obj, 0.5)
    n2 = noise_tex(mb, 60.0, 4.0, 0.6, obj)
    col = mix_color(mb, maprange(mb, n1.outputs['Fac'], 0.35, 0.62), (0.07, 0.03, 0.015), (base[0] * 1.3, base[1] * 1.2, base[2] * 1.1))
    col = mix_color(mb, maprange(mb, n2.outputs['Fac'], 0.55, 0.8, 0, 0.5), col, (0.10, 0.09, 0.085))
    nrm = _bump(mb, math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', n2.outputs['Fac'], 0.5), n1.outputs['Fac']), 0.5, 0.01)
    p = principled(mb, Roughness=rough, Metallic=0.6)
    mb.l(col, p.inputs['Base Color'])
    mb.l(nrm, p.inputs['Normal'])
    dm = dust_mask(mb, dust, 20.0, 0.25, 0.7)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, p.outputs['BSDF'], dp.outputs['BSDF']))


def car_paint(name, color, dust=0.85):
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    n1 = noise_tex(mb, 2.5, 6.0, 0.6, obj, 0.5)
    n2 = noise_tex(mb, 22.0, 5.0, 0.6, obj)
    paint = principled(mb, **{'Base Color': (*color, 1), 'Roughness': 0.55, 'Metallic': 0.3, 'Coat Weight': 0.15, 'Coat Roughness': 0.5})
    rust = principled(mb, **{'Base Color': (0.10, 0.045, 0.02, 1), 'Roughness': 0.9, 'Metallic': 0.15})
    # rust creeps up from the bottom (object z) and in sparse patches
    sep = mb.n('ShaderNodeSeparateXYZ')
    mb.l(obj, sep.inputs['Vector'])
    low = maprange(mb, sep.outputs['Z'], 0.85, 0.45)
    rm = math_node(mb, 'MULTIPLY', low, maprange(mb, n1.outputs['Fac'], 0.3, 0.7, 0.0, 0.9))
    surf = mix_shader(mb, rm, paint.outputs['BSDF'], rust.outputs['BSDF'])
    dm = dust_mask(mb, dust, 9.0, 0.12, 0.45)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, surf, dp.outputs['BSDF']))


def robot_paint(name='RobotPaint', color=(0.04, 0.20, 0.21), dust=0.55, wear=1.0):
    """Faded teal enamel with edge wear, chips, rust bleed and settled dust."""
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    n1 = noise_tex(mb, 9.0, 6.0, 0.6, obj, 0.4)
    n2 = noise_tex(mb, 55.0, 5.0, 0.65, obj)
    n3 = noise_tex(mb, 140.0, 3.0, 0.6, obj)
    bev = mb.n('ShaderNodeBevel', {'Radius': 0.012}, samples=4)
    geo = mb.n('ShaderNodeNewGeometry')
    dt = mb.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    mb.l(bev.outputs['Normal'], dt.inputs[0])
    mb.l(geo.outputs['Normal'], dt.inputs[1])
    edge = maprange(mb, dt.outputs['Value'], 0.995, 0.93)       # 1 on edges
    chips = maprange(mb, n2.outputs['Fac'], 0.66, 0.76)
    wmask = math_node(mb, 'MAXIMUM', math_node(mb, 'MULTIPLY', edge, 0.95 * wear), math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', chips, maprange(mb, n1.outputs['Fac'], 0.35, 0.6)), wear))
    wmask = math_node(mb, 'MULTIPLY', wmask, maprange(mb, n3.outputs['Fac'], 0.2, 0.55, 0.5, 1.0), True)
    paint_col = mix_color(mb, maprange(mb, n1.outputs['Fac'], 0.3, 0.7, 0, 0.5), color, (color[0] * 1.8, color[1] * 1.7, color[2] * 1.5))
    paint = principled(mb, **{'Roughness': 0.38, 'Metallic': 0.15, 'Coat Weight': 0.25, 'Coat Roughness': 0.25})
    mb.l(paint_col, paint.inputs['Base Color'])
    # under layer: bare steel to rust
    rust_m = maprange(mb, n1.outputs['Fac'], 0.42, 0.62)
    under_col = mix_color(mb, rust_m, (0.42, 0.40, 0.38), (0.20, 0.075, 0.03))
    under = principled(mb, **{'Roughness': 0.45, 'Metallic': 0.85})
    mb.l(under_col, under.inputs['Base Color'])
    h = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', n3.outputs['Fac'], 0.3), math_node(mb, 'MULTIPLY', wmask, -0.8))
    nrm = _bump(mb, h, 0.35, 0.008)
    mb.l(nrm, paint.inputs['Normal'])
    mb.l(nrm, under.inputs['Normal'])
    surf = mix_shader(mb, wmask, paint.outputs['BSDF'], under.outputs['BSDF'])
    surf = streaks(mb, surf, 0.55)
    surf = cavity(mb, surf, 0.9, 0.035)
    dm = dust_mask(mb, dust, 24.0, 0.3, 0.8)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, surf, dp.outputs['BSDF']))


def dark_metal(name='DarkMetal', color=(0.05, 0.05, 0.055), rough=0.4, dust=0.35):
    mb = MB(name)
    tc = texcoord(mb)
    n = noise_tex(mb, 70.0, 5.0, 0.6, tc.outputs['Object'])
    p = principled(mb, **{'Roughness': rough, 'Metallic': 0.9, 'Base Color': (*color, 1)})
    mb.l(_bump(mb, n.outputs['Fac'], 0.2, 0.004), p.inputs['Normal'])
    surf = cavity(mb, p.outputs['BSDF'], 0.8, 0.03)
    dm = dust_mask(mb, dust, 26.0, 0.3, 0.8)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, surf, dp.outputs['BSDF']))


def brass(name='Brass', dust=0.35):
    mb = MB(name)
    tc = texcoord(mb)
    n = noise_tex(mb, 40.0, 5.0, 0.6, tc.outputs['Object'])
    col = mix_color(mb, maprange(mb, n.outputs['Fac'], 0.35, 0.65), (0.30, 0.17, 0.05), (0.55, 0.33, 0.10))
    p = principled(mb, **{'Roughness': 0.30, 'Metallic': 1.0, 'Anisotropic': 0.35})
    mb.l(col, p.inputs['Base Color'])
    rough = mix_color(mb, maprange(mb, n.outputs['Fac'], 0.3, 0.7), (0.22, 0.22, 0.22), (0.5, 0.5, 0.5))
    mb.l(_bump(mb, n.outputs['Fac'], 0.25, 0.003), p.inputs['Normal'])
    surf = cavity(mb, p.outputs['BSDF'], 0.9, 0.03)
    dm = dust_mask(mb, dust, 26.0, 0.3, 0.8)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, surf, dp.outputs['BSDF']))


def rubber(name='Rubber', dust=0.4):
    mb = MB(name)
    tc = texcoord(mb)
    n = noise_tex(mb, 120.0, 4.0, 0.6, tc.outputs['Object'])
    p = principled(mb, **{'Roughness': 0.72, 'Base Color': (0.016, 0.015, 0.016, 1), 'Subsurface Weight': 0.15, 'Subsurface Radius': (0.2, 0.1, 0.08), 'Sheen Weight': 0.2})
    mb.l(_bump(mb, n.outputs['Fac'], 0.3, 0.003), p.inputs['Normal'])
    surf = cavity(mb, p.outputs['BSDF'], 0.7, 0.025)
    dm = dust_mask(mb, dust, 26.0, 0.3, 0.8)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    return mb.finish(mix_shader(mb, dm, surf, dp.outputs['BSDF']))


def cloth(name='Scarf', color=(0.22, 0.014, 0.012), weave=420.0, fray=False):
    """Woven, faded and dirty cloth.  fray=True needs UVs (u across the width) and eats ragged edges away."""
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    br = mb.n('ShaderNodeTexBrick', {'Scale': 70.0, 'Mortar Size': 0.03, 'Brick Width': 0.5, 'Row Height': 0.25, 'Color1': (1, 1, 1, 1), 'Color2': (0.8, 0.8, 0.8, 1)}, offset=0.5)
    mb.l(obj, br.inputs['Vector'])
    n = noise_tex(mb, 22.0, 5.0, 0.6, obj)
    n2 = noise_tex(mb, 3.5, 3.0, 0.5, obj)
    fade = mix_color(mb, maprange(mb, n2.outputs['Fac'], 0.35, 0.75), color, (color[0] * 1.8 + 0.02, color[1] * 2.5 + 0.01, color[2] * 2.0 + 0.008))
    col = mix_color(mb, maprange(mb, n.outputs['Fac'], 0.3, 0.7), (color[0] * 0.4, color[1] * 0.4, color[2] * 0.4), fade)
    col = mix_color(mb, math_node(mb, 'MULTIPLY', br.outputs['Fac'], 0.3), col, (color[0] * 0.55, color[1] * 0.5, color[2] * 0.5))
    p = principled(mb, **{'Roughness': 0.9, 'Sheen Weight': 0.18, 'Sheen Roughness': 0.5, 'Sheen Tint': (color[0] * 2.5 + 0.1, color[1] * 4 + 0.05, color[2] * 4 + 0.05, 1)})
    mb.l(col, p.inputs['Base Color'])
    mb.l(_bump(mb, br.outputs['Fac'], 0.3, 0.0025), p.inputs['Normal'])
    tr = mb.n('ShaderNodeBsdfTranslucent', {'Color': (color[0] * 1.6, color[1] * 1.2, color[2] * 1.2, 1)})
    surf = mix_shader(mb, 0.15, p.outputs['BSDF'], tr.outputs['BSDF'])
    if fray:
        uv = mb.n('ShaderNodeUVMap')
        sep = mb.n('ShaderNodeSeparateXYZ')
        mb.l(uv.outputs['UV'], sep.inputs['Vector'])
        edge = math_node(mb, 'MULTIPLY', math_node(mb, 'ABSOLUTE', math_node(mb, 'SUBTRACT', sep.outputs['X'], 0.5)), 2.0)
        fn = noise_tex(mb, 45.0, 4.0, 0.65, tc.outputs['Object'])
        cut = math_node(mb, 'SUBTRACT', math_node(mb, 'ADD', edge, math_node(mb, 'MULTIPLY', fn.outputs['Fac'], 0.5)), 0.82)
        keep = maprange(mb, cut, 0.0, 0.05, 1.0, 0.0)
        tp = mb.n('ShaderNodeBsdfTransparent')
        surf = mix_shader(mb, keep, tp.outputs['BSDF'], surf)
    return mb.finish(surf)


def glass(name='Glass', tint=(0.9, 0.95, 1.0), rough=0.02, ior=1.45):
    """Glass that is transparent to shadow rays (cheap, low noise)."""
    mb = MB(name)
    gl = mb.n('ShaderNodeBsdfGlass', {'Color': (*tint, 1), 'Roughness': rough, 'IOR': ior})
    tr = mb.n('ShaderNodeBsdfTransparent')
    lp = mb.n('ShaderNodeLightPath')
    return mb.finish(mix_shader(mb, lp.outputs['Is Shadow Ray'], gl.outputs['BSDF'], tr.outputs['BSDF']))


def seed_glow(name='SeedGlow', color=(1.0, 0.62, 0.18), strength=14.0):
    """Emissive seed with veins; strength & colour are driven by node inputs so they can be keyframed."""
    mb = MB(name)
    tc = texcoord(mb)
    n = noise_tex(mb, 9.0, 4.0, 0.6, tc.outputs['Object'], 0.5)
    vor = mb.n('ShaderNodeTexVoronoi', {'Scale': 7.0}, feature='DISTANCE_TO_EDGE')
    mb.l(tc.outputs['Object'], vor.inputs['Vector'])
    veins = maprange(mb, vor.outputs['Distance'], 0.0, 0.12, 1.0, 0.0)
    em = mb.n('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*color, 1)
    mul = math_node(mb, 'ADD', 0.55, math_node(mb, 'MULTIPLY', veins, 0.9))
    mul = math_node(mb, 'MULTIPLY', mul, math_node(mb, 'ADD', 0.7, math_node(mb, 'MULTIPLY', n.outputs['Fac'], 0.6)))
    sv = mb.n('ShaderNodeValue')
    sv.outputs[0].default_value = strength
    sv.label = 'strength'
    sv.name = 'strength'
    st = math_node(mb, 'MULTIPLY', mul, sv.outputs[0])
    mb.l(st, em.inputs['Strength'])
    col = mb.n('ShaderNodeRGB')
    col.outputs[0].default_value = (*color, 1)
    col.name = 'color'
    mb.l(col.outputs[0], em.inputs['Color'])
    return mb.finish(em.outputs['Emission'])


def bark(name='Bark', color=(0.10, 0.065, 0.04)):
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    # stretch along the branch's local Z: scale z down so the pattern elongates
    mp = mb.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.0, 1.0, 0.18)
    mb.l(obj, mp.inputs['Vector'])
    vor = mb.n('ShaderNodeTexVoronoi', {'Scale': 22.0, 'Randomness': 0.9}, feature='DISTANCE_TO_EDGE')
    mb.l(mp.outputs['Vector'], vor.inputs['Vector'])
    n = noise_tex(mb, 7.0, 6.0, 0.6, mp.outputs['Vector'], 0.3)
    ridge = maprange(mb, vor.outputs['Distance'], 0.0, 0.10, 0.0, 1.0)
    col = mix_color(mb, ridge, (color[0] * 0.3, color[1] * 0.3, color[2] * 0.3), (color[0] * 1.5, color[1] * 1.4, color[2] * 1.3))
    col = mix_color(mb, maprange(mb, n.outputs['Fac'], 0.4, 0.7, 0, 0.5), col, (0.22, 0.2, 0.15))
    h = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', ridge, 0.8), math_node(mb, 'MULTIPLY', n.outputs['Fac'], 0.3))
    p = principled(mb, Roughness=0.85)
    mb.l(col, p.inputs['Base Color'])
    mb.l(_bump(mb, h, 1.0, 0.03), p.inputs['Normal'])
    return mb.finish(p.outputs['BSDF'])


def leaf(name='Leaf', color=(0.12, 0.30, 0.04), tint2=(0.30, 0.42, 0.06), trans=0.55):
    mb = MB(name)
    tc = texcoord(mb)
    oi = mb.n('ShaderNodeObjectInfo')
    n = noise_tex(mb, 12.0, 3.0, 0.5, tc.outputs['Object'])
    col = mix_color(mb, oi.outputs['Random'], color, tint2)
    col = mix_color(mb, maprange(mb, n.outputs['Fac'], 0.4, 0.6, 0, 0.3), col, (color[0] * 0.5, color[1] * 0.6, color[2] * 0.5))
    hs = mb.n('ShaderNodeHueSaturation')            # neutral unless keyed (seasons in the ending)
    hs.name = 'season'
    mb.l(col, hs.inputs['Color'])
    col = hs.outputs['Color']
    p = principled(mb, **{'Roughness': 0.5, 'Specular IOR Level': 0.4})
    mb.l(col, p.inputs['Base Color'])
    tr = mb.n('ShaderNodeBsdfTranslucent')
    lc = mix_color(mb, 0.5, col, (0.5, 0.65, 0.08))
    mb.l(lc, tr.inputs['Color'])
    return mb.finish(mix_shader(mb, trans, p.outputs['BSDF'], tr.outputs['BSDF']))


def petal(name='Petal', color=(1.0, 0.82, 0.25), trans=0.5):
    mb = MB(name)
    p = principled(mb, **{'Base Color': (*color, 1), 'Roughness': 0.5})
    tr = mb.n('ShaderNodeBsdfTranslucent', {'Color': (*color, 1)})
    return mb.finish(mix_shader(mb, trans, p.outputs['BSDF'], tr.outputs['BSDF']))


def fog_card(name='DustCard', color=(0.75, 0.45, 0.22), density=0.5, scale=0.004, seed=0.0, emit=0.0):
    """Billboard-style dust sheet: alpha from fbm noise (used for distant storm walls)."""
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    mp = mb.n('ShaderNodeMapping')
    mp.inputs['Location'].default_value = (seed, seed * 0.7, 0)
    mb.l(obj, mp.inputs['Vector'])
    n1 = noise_tex(mb, 3.0, 7.0, 0.62, mp.outputs['Vector'], 0.8)
    mask = maprange(mb, n1.outputs['Fac'], 0.32, 0.72, 0.0, 1.0)
    # soften edges of the card (uv-based)
    uv = mb.n('ShaderNodeUVMap')
    sep = mb.n('ShaderNodeSeparateXYZ')
    mb.l(uv.outputs['UV'], sep.inputs['Vector'])
    ex = math_node(mb, 'MULTIPLY', maprange(mb, math_node(mb, 'PINGPONG', sep.outputs['X'], 0.5), 0.0, 0.22), maprange(mb, math_node(mb, 'PINGPONG', sep.outputs['Y'], 0.5), 0.0, 0.3))
    alpha = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', mask, ex), density)
    d = principled(mb, **{'Base Color': (*color, 1), 'Roughness': 1.0})
    tr = mb.n('ShaderNodeBsdfTransparent')
    em = mb.n('ShaderNodeEmission', {'Color': (*color, 1), 'Strength': emit})
    s = mix_shader(mb, 0.0 if emit == 0 else 0.5, d.outputs['BSDF'], em.outputs['Emission'])
    return mb.finish(mix_shader(mb, alpha, tr.outputs['BSDF'], s))


# --------------------------------------------------------------------------- building facades
def facade_concrete(name='FacadeConcrete'):
    """Weathered cast concrete for detailed towers: per-building tint, rain-streak grime, pitting, bevelled edges, dirt in reveals."""
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    oi = mb.n('ShaderNodeObjectInfo')
    rnd = oi.outputs['Random']
    mid = noise_tex(mb, 5.0, 6.0, 0.6, obj, 0.2)
    large = noise_tex(mb, 0.35, 3.0, 0.5, obj)
    fine = noise_tex(mb, 150.0, 3.0, 0.65, obj)
    # rain / grime streaks: noise squashed along Z so it stretches vertically
    mp = mb.n('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.4, 1.4, 0.10)
    mb.l(obj, mp.inputs['Vector'])
    st = noise_tex(mb, 8.0, 5.0, 0.62, mp.outputs['Vector'])
    st2 = noise_tex(mb, 30.0, 3.0, 0.6, mp.outputs['Vector'])
    streak = maprange(mb, math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', st.outputs['Fac'], 0.7), math_node(mb, 'MULTIPLY', st2.outputs['Fac'], 0.3)), 0.48, 0.74, 0.0, 0.8)
    # per-building palette: warm sandstone / grey / bluish-grey
    pal = mix_color(mb, maprange(mb, rnd, 0.0, 1.0), (0.46, 0.385, 0.30), (0.36, 0.385, 0.41))
    pal = mix_color(mb, maprange(mb, math_node(mb, 'FRACT', math_node(mb, 'MULTIPLY', rnd, 5.7)), 0.0, 1.0, 0.0, 0.6), pal, (0.46, 0.30, 0.19))
    dark = mix_color(mb, 0.55, pal, (0.0, 0.0, 0.0))
    col = mix_color(mb, maprange(mb, mid.outputs['Fac'], 0.3, 0.72), dark, mix_color(mb, 0.0, pal, pal))
    col = mix_color(mb, maprange(mb, large.outputs['Fac'], 0.35, 0.7, 0.0, 0.45), col, (0.12, 0.105, 0.09))
    col = mix_color(mb, streak, col, (0.035, 0.03, 0.026))
    col = mix_color(mb, maprange(mb, fine.outputs['Fac'], 0.55, 0.8, 0.0, 0.25), col, (0.02, 0.018, 0.016))
    h = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', mid.outputs['Fac'], 0.35), math_node(mb, 'MULTIPLY', fine.outputs['Fac'], 0.35))
    bv = mb.n('ShaderNodeBevel', {'Radius': 0.06}, samples=4)
    nrm = _bump(mb, h, 0.55, 0.03, normal_in=bv.outputs['Normal'])
    p = principled(mb, Roughness=0.9, **{'Specular IOR Level': 0.3})
    mb.l(col, p.inputs['Base Color'])
    mb.l(nrm, p.inputs['Normal'])
    surf = cavity(mb, p.outputs['BSDF'], 0.8, 0.5, (0.03, 0.024, 0.019))
    dm = dust_mask(mb, 0.85, 9.0, 0.3, 0.75)
    dp = principled(mb, **{'Base Color': (*DUST, 1), 'Roughness': 0.95})
    surf = mix_shader(mb, dm, surf, dp.outputs['BSDF'])
    surf = moss_layer(mb, surf, obj, value_node(mb, 'moss', 0.0), up_bias=0.55)      # keyed in the ending shots
    return mb.finish(surf)


def facade_interior(name='FacadeInterior'):
    """Dark, dusty room interior seen through empty window openings and broken floors."""
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    n1 = noise_tex(mb, 3.0, 5.0, 0.6, obj)
    n2 = noise_tex(mb, 60.0, 3.0, 0.6, obj)
    col = mix_color(mb, maprange(mb, n1.outputs['Fac'], 0.3, 0.7), (0.020, 0.018, 0.017), (0.085, 0.072, 0.06))
    nrm = _bump(mb, math_node(mb, 'ADD', n1.outputs['Fac'], n2.outputs['Fac']), 0.4, 0.03)
    p = principled(mb, Roughness=0.95)
    mb.l(col, p.inputs['Base Color'])
    mb.l(nrm, p.inputs['Normal'])
    surf = cavity(mb, p.outputs['BSDF'], 0.7, 0.6, (0.01, 0.009, 0.008))
    # inhabited rooms: warm light in a random subset of bays of a random subset of buildings, fades in with the 'lit' value
    oi = mb.n('ShaderNodeObjectInfo')
    bld = math_node(mb, 'GREATER_THAN', oi.outputs['Random'], 0.42)
    vd = mb.n('ShaderNodeVectorMath', operation='DIVIDE')
    mb.l(obj, vd.inputs[0])
    vd.inputs[1].default_value = (3.4, 3.4, 3.7)
    vf = mb.n('ShaderNodeVectorMath', operation='FLOOR')
    mb.l(vd.outputs['Vector'], vf.inputs[0])
    wn = mb.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D')
    mb.l(vf.outputs['Vector'], wn.inputs['Vector'])
    on = math_node(mb, 'MULTIPLY', math_node(mb, 'LESS_THAN', wn.outputs['Value'], 0.22), bld)
    warm = mix_color(mb, math_node(mb, 'FRACT', math_node(mb, 'MULTIPLY', wn.outputs['Value'], 13.7)), (1.0, 0.50, 0.17), (1.0, 0.72, 0.38))
    em = mb.n('ShaderNodeEmission')
    mb.l(warm, em.inputs['Color'])
    mb.l(math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', on, value_node(mb, 'lit', 0.0)), 14.0), em.inputs['Strength'])
    return mb.finish(add_shader(mb, surf, em.outputs['Emission']))


def facade_glass(name='FacadeGlass'):
    """Tinted curtain glass: per-pane tint, dirt film, some panes see-through to the dark interior."""
    mb = MB(name)
    tc = texcoord(mb)
    obj = tc.outputs['Object']
    vd = mb.n('ShaderNodeVectorMath', operation='DIVIDE')
    mb.l(obj, vd.inputs[0])
    vd.inputs[1].default_value = (3.4, 3.4, 3.7)
    vf = mb.n('ShaderNodeVectorMath', operation='FLOOR')
    mb.l(vd.outputs['Vector'], vf.inputs[0])
    wn = mb.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D')
    mb.l(vf.outputs['Vector'], wn.inputs['Vector'])
    rv = wn.outputs['Value']
    rv2 = math_node(mb, 'FRACT', math_node(mb, 'MULTIPLY', rv, 7.31))
    tint = mix_color(mb, rv, (0.012, 0.022, 0.030), (0.050, 0.044, 0.030))
    film = noise_tex(mb, 7.0, 5.0, 0.6, obj)
    film2 = noise_tex(mb, 1.6, 3.0, 0.5, obj)
    dirt = maprange(mb, math_node(mb, 'ADD', film.outputs['Fac'], film2.outputs['Fac']), 0.9, 1.15, 0.0, 1.0)
    base = mix_color(mb, math_node(mb, 'MULTIPLY', dirt, 0.6), tint, (0.18, 0.14, 0.10))
    p = principled(mb, Roughness=0.05, Metallic=0.45, **{'Specular IOR Level': 1.0, 'IOR': 1.55})
    mb.l(base, p.inputs['Base Color'])
    mb.l(math_node(mb, 'ADD', 0.04, math_node(mb, 'MULTIPLY', dirt, 0.4)), p.inputs['Roughness'])
    tr = mb.n('ShaderNodeBsdfTransparent')
    seeth = math_node(mb, 'LESS_THAN', rv2, 0.22)
    return mb.finish(mix_shader(mb, seeth, p.outputs['BSDF'], tr.outputs['BSDF']))


# ------------------------------------------------------------------ ending (time-lapse) hooks
def add_shader(mb, a, b):
    n = mb.n('ShaderNodeAddShader')
    mb.l(a, n.inputs[0])
    mb.l(b, n.inputs[1])
    return n.outputs[0]


def value_node(mb, name, v=0.0):
    n = mb.n('ShaderNodeValue')
    n.name = name
    n.outputs[0].default_value = v
    return n.outputs[0]


def moss_layer(mb, surf, obj, amount, up_bias=0.5, scale=0.55, color=(0.045, 0.12, 0.022)):
    """Moss/overgrowth that spreads with `amount` (a 0..1 Value socket): favours up-facing surfaces and noisy patches."""
    nz = noise_tex(mb, scale, 6.0, 0.62, obj)
    fine = noise_tex(mb, 22.0, 4.0, 0.6, obj)
    thr = math_node(mb, 'SUBTRACT', 0.80, math_node(mb, 'MULTIPLY', amount, 0.5))
    m = math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', math_node(mb, 'ADD', nz.outputs['Fac'], math_node(mb, 'MULTIPLY', fine.outputs['Fac'], 0.12)), thr), 10.0, True)
    g = mb.n('ShaderNodeNewGeometry')
    d = mb.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    d.inputs[1].default_value = (0, 0, 1)
    mb.l(g.outputs['Normal'], d.inputs[0])
    up = maprange(mb, d.outputs['Value'], -0.2, 0.9, 1.0 - up_bias, 1.0)
    m = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', m, up), maprange(mb, amount, 0.0, 0.12), True)   # exactly zero while amount == 0
    col = mix_color(mb, fine.outputs['Fac'], color, (color[0] * 2.2, color[1] * 1.9, color[2] * 1.5))
    mp = principled(mb, **{'Roughness': 0.92})
    mb.l(col, mp.inputs['Base Color'])
    return mix_shader(mb, m, surf, mp.outputs['BSDF'])
