"""Sky / atmosphere / sun for each mood."""
import math

import bpy
from mathutils import Vector

from .core import MB, link


def sun_dir(elev_deg, rot_deg):
    """Direction *towards* the sun (Blender Nishita convention: rot measured from +Y toward -X ... we compute
    from the node itself to stay in sync)."""
    e = math.radians(elev_deg)
    r = math.radians(rot_deg)
    # Nishita: rotation 0 -> +Y, increasing rotation turns clockwise seen from above (toward +X)
    return Vector((math.sin(r) * math.cos(e), math.cos(r) * math.cos(e), math.sin(e)))


def make_sky(sc, elev=5.0, rot=200.0, sun_strength=5.0, sky_strength=1.0, sun_color=(1.0, 0.72, 0.45),
             air=1.0, dust=2.0, ozone=1.0, sun_size=0.8, haze=0.0, haze_color=(1.0, 0.72, 0.45),
             haze_aniso=0.45, clouds=0.0, cloud_color=(0.9, 0.75, 0.6), cloud_dark=(0.12, 0.10, 0.10), cloud_seed=3.0,
             cloud_scale=2.2, sun_visible=True):
    w = bpy.data.worlds.new('World')
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    N = nt.nodes.new
    L = nt.links.new
    out = N('ShaderNodeOutputWorld')
    bg = N('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = sky_strength

    def sky_node(disc):
        s = N('ShaderNodeTexSky')
        s.sky_type = 'MULTIPLE_SCATTERING'
        s.sun_disc = disc
        s.sun_elevation = math.radians(elev)
        s.sun_rotation = math.radians(rot)
        s.sun_size = math.radians(sun_size)
        s.sun_intensity = 1.0
        s.altitude = 50.0
        s.air_density = air
        s.aerosol_density = dust
        s.ozone_density = ozone
        return s

    sky_l = sky_node(False)
    sky_c = sky_node(True)
    lp = N('ShaderNodeLightPath')
    mixc = N('ShaderNodeMix')
    mixc.data_type = 'RGBA'
    L(lp.outputs['Is Camera Ray'], mixc.inputs[0])
    L(sky_l.outputs['Color'], mixc.inputs[6])
    L(sky_c.outputs['Color'] if sun_visible else sky_l.outputs['Color'], mixc.inputs[7])
    col = mixc.outputs[2]

    comb = None
    if clouds > 0:
        # flat cloud deck projected from view direction
        tc = N('ShaderNodeTexCoord')
        sep = N('ShaderNodeSeparateXYZ')
        L(tc.outputs['Generated'], sep.inputs['Vector'])
        # planar projection: xy / (z + k)
        add = N('ShaderNodeMath'); add.operation = 'ADD'; add.inputs[1].default_value = 0.18
        L(sep.outputs['Z'], add.inputs[0])
        dv = N('ShaderNodeMath'); dv.operation = 'MAXIMUM'; dv.inputs[1].default_value = 0.05
        L(add.outputs[0], dv.inputs[0])
        cx = N('ShaderNodeMath'); cx.operation = 'DIVIDE'
        cy = N('ShaderNodeMath'); cy.operation = 'DIVIDE'
        L(sep.outputs['X'], cx.inputs[0]); L(dv.outputs[0], cx.inputs[1])
        L(sep.outputs['Y'], cy.inputs[0]); L(dv.outputs[0], cy.inputs[1])
        comb = N('ShaderNodeCombineXYZ')
        L(cx.outputs[0], comb.inputs['X']); L(cy.outputs[0], comb.inputs['Y'])
        comb.inputs['Z'].default_value = cloud_seed
        nz = N('ShaderNodeTexNoise')
        nz.inputs['Scale'].default_value = cloud_scale
        nz.inputs['Detail'].default_value = 7.0
        nz.inputs['Roughness'].default_value = 0.62
        nz.inputs['Distortion'].default_value = 0.6
        L(comb.outputs[0], nz.inputs['Vector'])
        mr = N('ShaderNodeMapRange')
        mr.inputs['From Min'].default_value = 0.46 - 0.18 * clouds
        mr.inputs['From Max'].default_value = 0.66
        L(nz.outputs['Fac'], mr.inputs['Value'])
        # fade clouds near/below horizon
        hz = N('ShaderNodeMapRange')
        hz.inputs['From Min'].default_value = 0.0
        hz.inputs['From Max'].default_value = 0.35
        L(sep.outputs['Z'], hz.inputs['Value'])
        fm = N('ShaderNodeMath'); fm.operation = 'MULTIPLY'
        L(mr.outputs['Result'], fm.inputs[0]); L(hz.outputs['Result'], fm.inputs[1])
        # cloud colour: dark body, lit toward sun
        sd = sun_dir(elev, rot)
        dot = N('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
        dot.inputs[1].default_value = (sd.x, sd.y, sd.z)
        L(tc.outputs['Generated'], dot.inputs[0])
        lit = N('ShaderNodeMapRange')
        lit.inputs['From Min'].default_value = 0.2
        lit.inputs['From Max'].default_value = 1.0
        L(dot.outputs['Value'], lit.inputs['Value'])
        cm = N('ShaderNodeMix'); cm.data_type = 'RGBA'
        cm.inputs[6].default_value = (*cloud_dark, 1)
        cm.inputs[7].default_value = (*cloud_color, 1)
        L(lit.outputs['Result'], cm.inputs[0])
        cmix = N('ShaderNodeMix'); cmix.data_type = 'RGBA'
        L(fm.outputs[0], cmix.inputs[0])
        L(col, cmix.inputs[6])
        L(cm.outputs[2], cmix.inputs[7])
        col = cmix.outputs[2]

    L(col, bg.inputs['Color'])
    L(bg.outputs['Background'], out.inputs['Surface'])

    if haze > 0:
        pv = N('ShaderNodeVolumePrincipled')
        pv.inputs['Color'].default_value = (*haze_color, 1)
        pv.inputs['Density'].default_value = haze
        pv.inputs['Anisotropy'].default_value = haze_aniso
        L(pv.outputs['Volume'], out.inputs['Volume'])

    # sun lamp, aligned to the sky
    sd = sun_dir(elev, rot)
    ld = bpy.data.lights.new('Sun', 'SUN')
    ld.energy = sun_strength
    ld.color = sun_color
    ld.angle = math.radians(max(sun_size, 0.3))
    lo = bpy.data.objects.new('Sun', ld)
    lo.rotation_euler = sd.to_track_quat('Z', 'Y').to_euler()
    link(lo)
    return {'world': w, 'sun': lo, 'dir': sd, 'bg': bg, 'sky_nodes': [sky_l, sky_c], 'cloud_z': comb, 'cloud_seed': cloud_seed}


def point_light(name, loc, energy, color=(1, 0.8, 0.5), radius=0.05, parent=None):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    link(lo, parent)
    return lo


def area_light(name, loc, target, size, energy, color=(1, 1, 1), shape='RECTANGLE', size_y=None):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size = size
    if size_y:
        ld.size_y = size_y
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    d = Vector(target) - Vector(loc)
    lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    link(lo)
    return lo


def haze_box(center, half, density, color=(1.0, 0.7, 0.4), aniso=0.5, absorb=0.0, name='Haze'):
    """Bounded homogeneous participating medium (a world-volume would be infinite and swallow the sky)."""
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((v.co.x * half[0] * 2, v.co.y * half[1] * 2, v.co.z * half[2] * 2))
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    mb = MB(name)
    pv = mb.n('ShaderNodeVolumePrincipled')
    pv.inputs['Color'].default_value = (*color, 1)
    pv.inputs['Density'].default_value = density
    pv.inputs['Anisotropy'].default_value = aniso
    mb.l(pv.outputs['Volume'], mb.out.inputs['Volume'])
    me.materials.append(mb.m)
    o = bpy.data.objects.new(name, me)
    o.location = center
    o.visible_shadow = False
    link(o)
    return o
