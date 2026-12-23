"""Simulated dust as a Cycles volume without OpenVDB files: the density sits on a point list and a node graph turns it into a grid."""
import bpy, os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from actor import G, nodes


def shader(name, col, dens, aniso, scale=.55, bite=.75, full=2.2):
    """The simulated density, eaten away by fine turbulence that the grid is too coarse to hold: billows inside, wisps at the edge."""
    m, t, out = nodes(name); g = G(t); a = g.new('Attribute'); a.attribute_name = 'density'; tc = g.new('TexCoord').outputs['Object']; mp = g.new('Mapping'); mp.name = 'drift'; g.set(mp, 'Vector', tc); w = g.new('TexNoise', Scale=scale * .8, Detail=2.); g.set(w, 'Vector', mp.outputs[0]); wv = g.new('VectorMath'); wv.operation = 'MULTIPLY_ADD'; t.links.new(w.outputs['Color'], wv.inputs[0]); wv.inputs[1].default_value = (1.6, 1.6, 1.6); t.links.new(mp.outputs[0], wv.inputs[2]); n = g.new('TexNoise', Scale=scale, Detail=7., Roughness=.62); g.set(n, 'Vector', wv.outputs[0]); b = g.new('TexVoronoi', Scale=scale * 1.6); g.set(b, 'Vector', wv.outputs[0]); nz = g.m('ADD', g.m('MULTIPLY', n.outputs[0], .72), g.m('MULTIPLY', b.outputs['Distance'], .42)); d = g.m('MINIMUM', g.m('DIVIDE', a.outputs['Fac'], full), 1.); e = g.m('MAXIMUM', g.m('SUBTRACT', d, g.m('MULTIPLY', g.ramp(nz, .26, .78), bite)), 0.); e = g.m('MULTIPLY', e, g.m('ADD', .6, g.m('MULTIPLY', a.outputs['Fac'], .25))); p = g.new('VolumePrincipled'); g.set(p, 'Color', (*col, 1)); p.inputs['Density Attribute'].default_value = ''; g.set(p, 'Density', g.m('MULTIPLY', e, dens)); g.set(p, 'Anisotropy', aniso); t.links.new(p.outputs[0], out.inputs['Volume']); return m


class Volume:
    def __init__(s, name, n, h, origin, col=(.45, .38, .31), dens=3., aniso=.25, **kw):
        s.n, s.h = n, h; N = int(np.prod(n)); me = bpy.data.meshes.new(name); me.vertices.add(N); s.a = me.attributes.new('dust', 'FLOAT', 'POINT'); s.me = me; s.o = bpy.data.objects.new(name, me); s.o.location = origin; bpy.context.scene.collection.objects.link(s.o); s.mat = shader(name, col, dens, aniso, **kw); s.drift = s.mat.node_tree.nodes['drift']; me.materials.append(s.mat); t = bpy.data.node_groups.new(name, 'GeometryNodeTree'); t.interface.new_socket('g', in_out='INPUT', socket_type='NodeSocketGeometry'); t.interface.new_socket('g', in_out='OUTPUT', socket_type='NodeSocketGeometry'); q = t.nodes.new; i, o, p, vc, sm = q('NodeGroupInput'), q('NodeGroupOutput'), q('GeometryNodeInputPosition'), q('GeometryNodeVolumeCube'), q('GeometryNodeSampleIndex'); sm.data_type = 'FLOAT'; sm.domain = 'POINT'; sm.clamp = True; at = q('GeometryNodeInputNamedAttribute'); at.data_type = 'FLOAT'; at.inputs[0].default_value = 'dust'; L = t.links.new; sx = q('ShaderNodeSeparateXYZ'); L(p.outputs[0], sx.inputs[0])
        def mth(op, a, b=0.):
            m = q('ShaderNodeMath'); m.operation = op
            for k, v in enumerate((a, b)):
                if hasattr(v, 'links') or not isinstance(v, (int, float)): L(v, m.inputs[k])
                else: m.inputs[k].default_value = v
            return m.outputs[0]
        ix = [mth('ROUND', mth('DIVIDE', sx.outputs[k], h)) for k in range(3)]; idx = mth('ADD', mth('MULTIPLY', ix[0], 1.), 0.); s.t = t
        # integer arithmetic keeps the index exact beyond sixteen million points
        def im(op, a, b):
            m = q('FunctionNodeIntegerMath'); m.operation = op
            for k, v in enumerate((a, b)):
                if isinstance(v, int): m.inputs[k].default_value = v
                else: L(v, m.inputs[k])
            return m.outputs[0]
        ii = im('ADD', im('MULTIPLY', im('ADD', im('MULTIPLY', ix[0], n[1]), ix[1]), n[2]), ix[2]); L(i.outputs[0], sm.inputs['Geometry']); L(at.outputs[0], sm.inputs['Value']); L(ii, sm.inputs['Index']); L(sm.outputs[0], vc.inputs['Density']); vc.inputs['Min'].default_value = (0, 0, 0); vc.inputs['Max'].default_value = tuple((m - 1) * h for m in n)
        for k, m in zip('XYZ', n): vc.inputs[f'Resolution {k}'].default_value = m
        sm2 = q('GeometryNodeSetMaterial'); sm2.inputs['Material'].default_value = s.mat; L(vc.outputs[0], sm2.inputs[0]); L(sm2.outputs[0], o.inputs[0]); md = s.o.modifiers.new('grid', 'NODES'); md.node_group = t
    def set(s, D, t=0.): s.drift.inputs['Location'].default_value = (.15 * t, .05 * t, -.9 * t); s.a.data.foreach_set('value', np.ascontiguousarray(D, np.float32).ravel()); s.me.update(); s.o.update_tag()
