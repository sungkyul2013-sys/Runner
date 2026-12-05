"""Time-lapse ageing of existing materials: rust blooms, flaking, moss on up-facing surfaces and settled dust, all driven by one keyed Value ('age', 0..1)."""
from .core import MB, noise_tex, texcoord, math_node, maprange, mix_shader, principled, mix_color
from . import mats


def age_material(mat, scale=22.0, rust=(0.34, 0.11, 0.035), moss=(0.05, 0.13, 0.022), moss_amount=0.85, moss_from=0.35, dust=(0.36, 0.28, 0.19)):
    """Keyed ageing written *into* the existing Principled inputs (colour / roughness / metallic), so no extra closures are added
    (stacking shaders blew the 64-closure limit).  Returns the Value output socket named 'age' (key its default_value)."""
    if mat is None or not mat.use_nodes:
        return None
    nt = mat.node_tree
    bsdfs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None or not bsdfs:
        return None
    mb = MB.__new__(MB)
    mb.m, mb.nt, mb.out = mat, nt, out
    age = mb.n('ShaderNodeValue')
    age.name = 'age'
    age.outputs[0].default_value = 0.0
    A = age.outputs[0]
    obj = texcoord(mb).outputs['Object']
    nz = noise_tex(mb, scale, 6.0, 0.62, obj)
    nz2 = noise_tex(mb, scale * 0.35, 3.0, 0.5, obj)
    fine = noise_tex(mb, scale * 6.0, 4.0, 0.6, obj)
    field = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', nz.outputs['Fac'], 0.6), math_node(mb, 'MULTIPLY', nz2.outputs['Fac'], 0.4))
    thr = math_node(mb, 'SUBTRACT', 0.82, math_node(mb, 'MULTIPLY', A, 0.62))
    rm = math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', field, thr), 9.0, True)
    rm = math_node(mb, 'MULTIPLY', rm, maprange(mb, A, 0.0, 0.08), True)                 # exactly zero while age == 0
    rcol = mix_color(mb, fine.outputs['Fac'], rust, (rust[0] * 1.7, rust[1] * 1.9, rust[2] * 1.5))
    # moss mask (top-facing, patchy) and dust mask (top-facing, soft)
    mn = noise_tex(mb, scale * 0.45, 6.0, 0.62, obj)
    mfine = noise_tex(mb, 22.0, 4.0, 0.6, obj)
    amt = math_node(mb, 'MULTIPLY', maprange(mb, A, moss_from, 1.0), moss_amount, True)
    mthr = math_node(mb, 'SUBTRACT', 0.80, math_node(mb, 'MULTIPLY', amt, 0.5))
    mm = math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', math_node(mb, 'ADD', mn.outputs['Fac'], math_node(mb, 'MULTIPLY', mfine.outputs['Fac'], 0.12)), mthr), 10.0, True)
    g = mb.n('ShaderNodeNewGeometry')
    d = mb.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    d.inputs[1].default_value = (0, 0, 1)
    mb.l(g.outputs['Normal'], d.inputs[0])
    up = maprange(mb, d.outputs['Value'], -0.2, 0.9, 0.3, 1.0)
    mm = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', mm, up), maprange(mb, A, 0.0, 0.12), True)
    mcol = mix_color(mb, mfine.outputs['Fac'], moss, (moss[0] * 2.2, moss[1] * 1.9, moss[2] * 1.5))
    dm = math_node(mb, 'MULTIPLY', maprange(mb, d.outputs['Value'], 0.2, 0.95), maprange(mb, A, 0.0, 0.7), True)
    dm = math_node(mb, 'MULTIPLY', dm, 0.55)
    for b in bsdfs:
        bc = b.inputs['Base Color']
        src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)[:3]
        c1 = mix_color(mb, rm, src, rcol)
        c2 = mix_color(mb, mm, c1, mcol)
        c3 = mix_color(mb, dm, c2, dust)
        nt.links.new(c3, bc)
        for name, rv in (('Roughness', 0.84), ('Metallic', None)):
            sk = b.inputs[name]
            if sk.is_linked:
                continue
            base = sk.default_value
            if rv is None:
                v = math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', 1.0, math_node(mb, 'MAXIMUM', rm, math_node(mb, 'MAXIMUM', mm, dm))), base)
            else:
                lift = math_node(mb, 'MAXIMUM', math_node(mb, 'MAXIMUM', rm, mm), dm)
                v = math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', 1.0, lift), base), math_node(mb, 'MULTIPLY', lift, rv))
            nt.links.new(v, sk)
    return A


def age_materials(mats_list, **kw):
    """Age every material in the list; returns the list of 'age' Value sockets to key."""
    seen, socks = set(), []
    for m in mats_list:
        if m is None or m.name in seen:
            continue
        seen.add(m.name)
        s = age_material(m, **kw)
        if s is not None:
            socks.append(s)
    return socks


def key_values(socks, table, interp='BEZIER'):
    """table = [(frame, value), ...] keyed onto every Value socket."""
    for s in socks:
        for f, v in table:
            s.default_value = v
            s.keyframe_insert('default_value', frame=f)


def dust_material(mat, scale=40.0, color=(0.46, 0.36, 0.25), strength=0.85):
    """Settled dust for room props: up-facing, noisy; one keyed Value 'dust' (0..1).  Written into the Principled inputs (no extra closures)."""
    if mat is None or not mat.use_nodes:
        return None
    nt = mat.node_tree
    bsdfs = [n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED']
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None or not bsdfs:
        return None
    mb = MB.__new__(MB)
    mb.m, mb.nt, mb.out = mat, nt, out
    dv = mb.n('ShaderNodeValue')
    dv.name = 'dust'
    dv.outputs[0].default_value = 0.0
    D = dv.outputs[0]
    obj = texcoord(mb).outputs['Object']
    nz = noise_tex(mb, scale, 5.0, 0.6, obj)
    g = mb.n('ShaderNodeNewGeometry')
    d = mb.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
    d.inputs[1].default_value = (0, 0, 1)
    mb.l(g.outputs['Normal'], d.inputs[0])
    up = maprange(mb, d.outputs['Value'], -0.1, 0.9, 0.12, 1.0)
    m = math_node(mb, 'MULTIPLY', math_node(mb, 'MULTIPLY', maprange(mb, nz.outputs['Fac'], 0.25, 0.75, 0.55, 1.0), up), math_node(mb, 'MULTIPLY', D, strength), True)
    for b in bsdfs:
        bc = b.inputs['Base Color']
        src = bc.links[0].from_socket if bc.is_linked else tuple(bc.default_value)[:3]
        nt.links.new(mix_color(mb, m, src, color), bc)
        rs = b.inputs['Roughness']
        if not rs.is_linked:
            base = rs.default_value
            nt.links.new(math_node(mb, 'ADD', math_node(mb, 'MULTIPLY', math_node(mb, 'SUBTRACT', 1.0, m), base), math_node(mb, 'MULTIPLY', m, 0.95)), rs)
    return D
