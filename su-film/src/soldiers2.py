"""The two men in the shell hole, dressed in clothes that were cut, sewn and simulated (uniform2.py, uniform_fine.py): seams and stitching from
stitch.py, webbing, pouches, straps, boots that bend at ankle and ball, puttees, a soft cap, bare muddy hands, cropped hair."""
import bpy, os, sys, math, json, numpy as np
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from actor import G, nodes, mesh_obj, set_co, set_attr, Z
import body, subdiv, manview, headmesh as hm, paperworld as W, fields as F, soldiers as old, stitch, tailor, uniform2, uniform
from body import rot, ex, ey, ez
from inkman import nrm
from scipy.spatial import cKDTree

R0 = os.environ.get('S0', '/tmp/claude-0/s/673020358756/scratchpad'); ss = tailor.ss; MAPS = R0 + '/work/uni2/maps/'
OLIVE, KHAKI = (.088, .086, .047), (.205, .158, .092)
BLEACH = 1.
OIL = .35      # men who have lain in dust for days do not shine
LOCKS, STRANDS, THIN = (.86, .58), 135000, .000070      # how tightly the teacher's damp hair gathers, how many hairs, how thick (radius in metres)
GROWN, HSEED = True, 4      # the teacher's hair: parted and swept over (True) or the older tousled one
PENDANT = False      # a drop at the tip of the nose reads as a ring, not as a tear
CREASE = 0.


def photo(g, tex, f, vec, data, box=None): n = g.img(f'{manview.TEX}{tex}/{f}.jpg', data, 'Linear', 'REPEAT', vec); (box and [setattr(n, 'projection', 'BOX'), setattr(n, 'projection_blend', box)]); return n.outputs[0]


FACES = os.environ.get('FACES', 'faces5.npz')      # the finished expressions, one head for each man
DEEP = float(os.environ.get('SSS', .55))      # how far light travels inside the skin: bone and muscle stop it long before the scan-only value would
SPLASH = float(os.environ.get('SPLASH', .42))          # how much of the hole they are wearing


def mud_layer(g, ob, amount, dry=.6):
    """Caked and splashed earth from photographs. Returns (mask, colour, height in metres, gloss)."""
    mp = g.new('Mapping'); g.set(mp, 'Vector', ob); mp.inputs['Scale'].default_value = (3.1,) * 3; col = photo(g, 'brown_mud_dry', 'Diffuse', mp.outputs[0], False, .3); hh = g.new('RGBToBW'); g.set(hh, 0, photo(g, 'brown_mud_dry', 'Displacement', mp.outputs[0], True, .3)); a = g.new('TexNoise', Scale=9., Detail=7., Roughness=.62); g.set(a, 'Vector', ob); b = g.new('TexNoise', Scale=70., Detail=5., Roughness=.6); g.set(b, 'Vector', ob); f = g.new('TexNoise', Scale=420., Detail=2.); g.set(f, 'Vector', ob)
    e = g.m('ADD', g.m('ADD', amount, g.m('MULTIPLY', g.m('SUBTRACT', a.outputs[0], .5), 1.25)), g.m('ADD', g.m('MULTIPLY', g.m('SUBTRACT', b.outputs[0], .5), .75), g.m('MULTIPLY', g.m('SUBTRACT', f.outputs[0], .5), .30))); mk = g.ramp(e, .52, .66); thin = g.ramp(e, .26, .62); c = g.mix(g.ramp(e, .60, .95), g.mix(1., col, (.72, .60, .50, 1), 'MULTIPLY'), g.mix(1., col, (.34, .27, .215, 1), 'MULTIPLY')); h = g.m('MULTIPLY', mk, g.m('ADD', .0009, g.m('ADD', g.m('MULTIPLY', hh.outputs[0], .0030), g.m('MULTIPLY', b.outputs[0], .0016)))); return mk, thin, c, h, g.ramp(e, .74, 1.05)


GRIME = .35


def cotton(name, base, maps, size, quilt=0., grime=None, bleach=1.):
    """Washed herringbone cotton. The pattern sheet gives seams, stitches, sweat and wear; attributes give height above the mud."""
    grime = GRIME if grime is None else grime
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap', {'uv_map': 'UVMap'}).outputs[0]; h16 = g.new('RGBToBW'); g.set(h16, 0, g.img(maps + '_h.png', True, 'Cubic', 'EXTEND', uv).outputs[0]); mk = g.new('SeparateColor'); g.set(mk, 0, g.img(maps + '_m.png', True, 'Linear', 'EXTEND', uv).outputs[0]); thread, sweat, fade = mk.outputs; fl = g.new('Mapping'); g.set(fl, 'Vector', uv); fl.inputs['Scale'].default_value = (size,) * 3; q = g.new('SeparateXYZ'); g.set(q, 0, fl.outputs[0]); u, v = q.outputs[0], q.outputs[1]; ob = g.new('TexCoord').outputs['Object']
    side = g.m('SUBTRACT', g.m('MULTIPLY', g.m('FLOORED_MODULO', g.m('FLOOR', g.m('DIVIDE', u, .0085)), 2.), 2.), 1.); rib = g.m('SINE', g.m('MULTIPLY', g.m('ADD', v, g.m('MULTIPLY', side, u)), 2 * math.pi / .00150)); yarn = g.new('TexNoise', Scale=1., Detail=2.); ym = g.new('Mapping'); g.set(ym, 'Vector', fl.outputs[0]); ym.inputs['Scale'].default_value = (2600, 260, 1); g.set(yarn, 'Vector', ym.outputs[0]); slub = g.new('TexNoise', Scale=1., Detail=2.); sm = g.new('Mapping'); g.set(sm, 'Vector', fl.outputs[0]); sm.inputs['Scale'].default_value = (55, 1500, 1); g.set(slub, 'Vector', sm.outputs[0]); big = g.new('TexNoise', Scale=5.2, Detail=5., Roughness=.6); g.set(big, 'Vector', ob); mid = g.new('TexNoise', Scale=38., Detail=6., Roughness=.62); g.set(mid, 'Vector', ob); geo = g.new('NewGeometry'); pt = geo.outputs['Pointiness']
    c = g.mix(g.ramp(big.outputs[0], .30, .70), (*[x * .80 for x in base], 1), (*[x * 1.16 for x in base], 1)); pale = tuple(min(1, x * (1. + .75 * bleach * BLEACH) + .016 * BLEACH) for x in base); w = g.m('ADD', g.ramp(fade, .30, .95), g.m('MULTIPLY', g.ramp(g.m('ADD', pt, g.m('MULTIPLY', g.m('SUBTRACT', mid.outputs[0], .5), .05)), .505, .575), .55), clamp=True); c = g.mix(g.m('MULTIPLY', w, .62), c, (*pale, 1)); c = g.mix(1., c, g.mix(g.m('ADD', .5, g.m('MULTIPLY', g.m('ADD', g.m('MULTIPLY', rib, .22), g.m('ADD', g.m('SUBTRACT', yarn.outputs[0], .5), g.m('MULTIPLY', g.m('SUBTRACT', slub.outputs[0], .5), .9))), .75), clamp=True), (.74, .74, .74, 1), (1.22, 1.22, 1.22, 1)), 'MULTIPLY'); c = g.mix(g.m('MULTIPLY', thread, .60), c, (*[min(1, x * 2.1 + .02) for x in base], 1)); cav = g.ramp(pt, .492, .440); c = g.mix(g.m('MULTIPLY', cav, .55), c, (*[x * .34 for x in (base[0], base[1] * .92, base[2] * .85)], 1))
    dirt = g.m('MULTIPLY', g.ramp(g.m('ADD', mid.outputs[0], g.m('MULTIPLY', big.outputs[0], .6)), .72, 1.05), grime); c = g.mix(dirt, c, (.085, .062, .042, 1)); low = g.attr('low').outputs['Fac']; nz = g.new('SeparateXYZ'); g.set(nz, 0, geo.outputs['Normal']); up = g.ramp(nz.outputs[2], -.10, .85)
    # earth thrown over them by the shell: patches on the upper sides, flecks everywhere, dust that settled on whatever faces up
    mm, thin, mc, mh, wetm = mud_layer(g, ob, g.m('ADD', g.m('ADD', low, g.m('MULTIPLY', cav, .10)), g.m('MULTIPLY', g.m('ADD', .55, g.m('MULTIPLY', up, .45)), SPLASH)))
    sp = 0.
    for sc_, th_ in ((38., .17), (95., .20), (210., .17)): vo = g.new('TexVoronoi', Scale=sc_); wo = g.new('TexNoise', Scale=sc_ * 2.2, Detail=2.); g.set(wo, 'Vector', ob); vm = g.new('VectorMath', {'operation': 'ADD'}); t.links.new(ob, vm.inputs[0]); vs = g.new('VectorMath', {'operation': 'SCALE'}); t.links.new(wo.outputs[1], vs.inputs[0]); vs.inputs['Scale'].default_value = .9 / sc_; t.links.new(vs.outputs[0], vm.inputs[1]); g.set(vo, 'Vector', vm.outputs[0]); cs = g.new('SeparateColor'); g.set(cs, 0, vo.outputs['Color']); sp = g.m('MAXIMUM', sp, g.m('MULTIPLY', g.ramp(vo.outputs['Distance'], th_, th_ * .62), g.ramp(g.m('ADD', cs.outputs[0], g.m('MULTIPLY', g.m('SUBTRACT', big.outputs[0], .5), 1.1)), .80, .84)))
    sp = g.m('MULTIPLY', sp, min(1., SPLASH * 4.)); dust = g.m('MULTIPLY', g.m('MULTIPLY', g.ramp(g.m('ADD', up, g.m('MULTIPLY', g.m('SUBTRACT', mid.outputs[0], .5), 1.3)), .35, 1.05), .62), min(1., SPLASH * 4.)); c = g.mix(dust, c, (.235, .178, .122, 1)); c = g.mix(g.m('MULTIPLY', sp, .88), c, (.075, .052, .034, 1)); mh = g.m('ADD', mh, g.m('MULTIPLY', sp, .00045)); damp = g.m('MAXIMUM', g.m('MULTIPLY', sweat, .85), g.ramp(g.m('ADD', low, g.m('MULTIPLY', g.m('SUBTRACT', big.outputs[0], .5), .9)), .42, .72)); soak = g.m('MAXIMUM', damp, g.m('MULTIPLY', g.ramp(g.m('ADD', g.attr('tearw').outputs['Fac'], g.m('MULTIPLY', g.m('SUBTRACT', mid.outputs[0], .5), .45)), .30, .52), 1.25)); c = g.mix(g.m('MULTIPLY', soak, .62), c, g.mix(1., c, (.36, .35, .34, 1), 'MULTIPLY')); c = g.mix(g.m('MULTIPLY', thin, .55), c, mc); c = g.mix(mm, c, mc)
    H = g.m('ADD', g.m('MULTIPLY', g.m('ADD', g.m('MULTIPLY', h16.outputs[0], stitch.SPAN), stitch.LOW), .00095), g.m('ADD', g.m('MULTIPLY', rib, .000050), g.m('ADD', g.m('MULTIPLY', yarn.outputs[0], .00013), g.m('MULTIPLY', slub.outputs[0], .00012))))
    if CREASE:      # worn for months, slept in, dried on the body: the cloth remembers every fold
        for wd, am, sd_, st_ in ((.052, .00125, 3., 1.), (.024, .00060, 17., 1.), (.0105, .00026, 31., 1.)):
            q1 = g.new('Mapping'); g.set(q1, 'Vector', fl.outputs[0]); q1.inputs['Location'].default_value = (sd_, sd_ * .7, 0.); q1.inputs['Scale'].default_value = (1 / wd, .62 / wd, 1.); nn = g.new('TexNoise', Scale=1., Detail=2.2, Roughness=.55, Distortion=1.1); g.set(nn, 'Vector', q1.outputs[0]); rg = g.m('POWER', g.m('SUBTRACT', 1., g.m('ABSOLUTE', g.m('MULTIPLY', g.m('SUBTRACT', nn.outputs[0], .5), 3.2)), clamp=True), 3.); H = g.m('ADD', H, g.m('MULTIPLY', g.m('MULTIPLY', rg, g.ramp(big.outputs[0], .30, .62)), am * CREASE))
    H = g.m('MULTIPLY', H, g.m('SUBTRACT', 1., g.m('MULTIPLY', mm, .75))); H = g.m('ADD', H, mh)
    if quilt: qq = g.m('ABSOLUTE', g.m('SINE', g.m('MULTIPLY', u, math.pi / quilt))); H = g.m('ADD', H, g.m('MULTIPLY', g.m('POWER', qq, .45), .0034)); c = g.mix(g.m('MULTIPLY', g.ramp(qq, .22, .0), .45), c, (*[x * .35 for x in base], 1))
    bp = g.new('Bump', Strength=1., Distance=1., Height=H); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('SUBTRACT', .92, g.m('ADD', g.m('MULTIPLY', damp, .26), g.m('MULTIPLY', g.m('MULTIPLY', mm, wetm), .38)))); g.set(p, 'Specular IOR Level', .30); g.set(p, 'Sheen Weight', g.m('MULTIPLY', g.m('SUBTRACT', 1., mm), .10)); g.set(p, 'Sheen Roughness', .45); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def webbing(name, base, along=.0030, mud=.3):
    """Woven cotton strap: heavy ribs across, stitched edges, frayed and dirty. UV: metres along, metres across."""
    m, t, out = nodes(name); g = G(t); uv = g.new('UVMap', {'uv_map': 'UVMap'}).outputs[0]; q = g.new('SeparateXYZ'); g.set(q, 0, uv); u, v = q.outputs[0], q.outputs[1]; ob = g.new('TexCoord').outputs['Object']; r = g.m('SINE', g.m('MULTIPLY', u, 2 * math.pi / along)); c2 = g.m('SINE', g.m('MULTIPLY', v, 2 * math.pi / .0016)); n = g.new('TexNoise', Scale=60., Detail=6., Roughness=.6); g.set(n, 'Vector', ob); f = g.new('TexNoise', Scale=900., Detail=2.); g.set(f, 'Vector', ob); geo = g.new('NewGeometry'); w = g.ramp(g.m('ADD', geo.outputs['Pointiness'], g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), .10)), .50, .58); c = g.mix(g.ramp(n.outputs[0], .3, .7), (*[x * .72 for x in base], 1), (*[x * 1.2 for x in base], 1)); c = g.mix(g.m('MULTIPLY', w, .6), c, (*[min(1, x * 1.9 + .02) for x in base], 1)); c = g.mix(1., c, g.mix(g.m('ADD', .5, g.m('MULTIPLY', g.m('MULTIPLY', r, c2), .5)), (.72, .72, .72, 1), (1.18, 1.18, 1.18, 1)), 'MULTIPLY'); low = g.attr('low').outputs['Fac']; mm, thin, mc, mh, wetm = mud_layer(g, ob, g.m('ADD', low, mud * .55 + SPLASH * .35)); c = g.mix(g.m('MULTIPLY', thin, .6), c, mc); c = g.mix(mm, c, mc); st = g.m('MULTIPLY', g.attr('stitch').outputs['Fac'], 1.); c = g.mix(g.m('MULTIPLY', st, .5), c, (*[min(1, x * 2.) for x in base], 1)); H = g.m('ADD', g.m('ADD', g.m('MULTIPLY', r, .00016), g.m('MULTIPLY', c2, .00008)), g.m('ADD', g.m('MULTIPLY', f.outputs[0], .00022), g.m('ADD', mh, g.m('MULTIPLY', st, -.0005)))); bp = g.new('Bump', Strength=1., Distance=1., Height=H); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', .86); g.set(p, 'Specular IOR Level', .28); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def skin(name, base=(.385, .222, .150), mud=.35, red=.5, hand=False, net=1.):
    """Sunburnt, sweaty skin with fine creases, dust ground into it and mud drying on it."""
    m, t, out = nodes(name); g = G(t); ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=26., Detail=6., Roughness=.6); g.set(n, 'Vector', ob); n2 = g.new('TexNoise', Scale=160., Detail=5., Roughness=.6); g.set(n2, 'Vector', ob); v = g.new('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Scale=760.); g.set(v, 'Vector', ob); v2 = g.new('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Scale=300., Randomness=1.); g.set(v2, 'Vector', ob); geo = g.new('NewGeometry'); pt = geo.outputs['Pointiness']; cav = g.ramp(pt, .497, .435); top = g.ramp(pt, .505, .56); c = g.mix(g.ramp(n.outputs[0], .32, .68), (*[x * .84 for x in base], 1), (*[x * 1.10 for x in base], 1)); c = g.mix(g.m('MULTIPLY', top, red * .8), c, (base[0] * 1.12, base[1] * .74, base[2] * .70, 1)); c = g.mix(g.m('MULTIPLY', cav, .75), c, (base[0] * .40, base[1] * .30, base[2] * .26, 1)); lines = g.m('MULTIPLY', g.ramp(v2.outputs[0], .035, .0), net); c = g.mix(g.m('MULTIPLY', lines, .20), c, (base[0] * .5, base[1] * .4, base[2] * .35, 1)); low = g.attr('low').outputs['Fac']; mm, thin, mc, mh, wetm = mud_layer(g, ob, g.m('ADD', g.m('ADD', low, mud), g.m('MULTIPLY', cav, .30))); c = g.mix(g.m('MULTIPLY', thin, .60), c, g.mix(.5, c, mc)); c = g.mix(mm, c, mc)
    H = g.m('ADD', g.m('ADD', g.m('MULTIPLY', g.ramp(v.outputs[0], 0., .10), .000045), g.m('MULTIPLY', lines, -.00010)), g.m('ADD', g.m('MULTIPLY', n2.outputs[0], .00016), mh)); nail = 0.
    if net < 1.:      # from close by: the fine criss-cross of real skin, lozenges of half a millimetre pulled about by the folds
        w0 = g.new('TexNoise', Scale=310., Detail=2.); g.set(w0, 'Vector', ob); wv = g.new('VectorMath', {'operation': 'SCALE'}); g.set(wv, 0, w0.outputs['Color']); g.set(wv, 'Scale', .0011); wa = g.new('VectorMath', {'operation': 'ADD'}); g.set(wa, 0, ob); g.set(wa, 1, wv.outputs[0]); v3 = g.new('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Scale=1750.); g.set(v3, 'Vector', wa.outputs[0]); v4 = g.new('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Scale=690.); g.set(v4, 'Vector', wa.outputs[0]); f3, f4 = g.ramp(v3.outputs[0], 0., .22), g.ramp(v4.outputs[0], 0., .12); H = g.m('ADD', H, g.m('ADD', g.m('MULTIPLY', f3, .000030), g.m('MULTIPLY', f4, .000050))); c = g.mix(g.m('MULTIPLY', g.m('SUBTRACT', 1., g.m('MULTIPLY', f3, f4)), .16), c, (base[0] * .52, base[1] * .42, base[2] * .36, 1))
    if hand:
        kn, do, nu, nv, ten, tm, amp = (g.attr(q).outputs['Fac'] for q in ('kn', 'dors', 'nu', 'nv', 'ten', 'tm', 'amp')); w1 = g.new('TexNoise', Scale=210., Detail=3.); g.set(w1, 'Vector', ob); x = g.m('ADD', kn, g.m('MULTIPLY', g.m('SUBTRACT', w1.outputs[0], .5), .0022)); gs = lambda c_, w_: g.m('EXPONENT', g.m('MULTIPLY', g.m('POWER', g.m('DIVIDE', g.m('SUBTRACT', x, c_), w_), 2.), -1.)); back = g.m('MULTIPLY', g.ramp(do, .15, .60), amp); palm = g.m('MULTIPLY', g.ramp(do, -.25, -.65), amp); cr = 0.
        for c_, w_, a_ in ((-.0046, .00042, .5), (-.0029, .00046, .85), (-.0013, .00050, 1.), (.0004, .00048, 1.), (.0021, .00046, .9), (.0038, .00042, .55)): cr = g.m('ADD', cr, g.m('MULTIPLY', gs(c_, w_), a_))
        cr = g.m('MULTIPLY', cr, back); pc = g.m('MULTIPLY', g.m('ADD', gs(-.0008, .00055), g.m('MULTIPLY', gs(.0012, .00050), .7)), palm); H = g.m('ADD', H, g.m('ADD', g.m('MULTIPLY', cr, -.00030), g.m('MULTIPLY', pc, -.00042))); H = g.m('ADD', H, g.m('MULTIPLY', g.m('MULTIPLY', g.m('EXPONENT', g.m('MULTIPLY', g.m('POWER', g.m('DIVIDE', ten, .0030), 2.), -1.)), tm), .00055)); c = g.mix(g.m('MULTIPLY', g.m('MAXIMUM', cr, pc), .55, clamp=True), c, (base[0] * .30, base[1] * .24, base[2] * .22, 1)); c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', gs(-.0004, .0055), back), .30), c, (base[0] * 1.02, base[1] * .66, base[2] * .60, 1))
        r_ = g.m('POWER', g.m('ADD', g.m('POWER', g.m('ABSOLUTE', nu), 4.), g.m('POWER', g.m('ABSOLUTE', g.m('SUBTRACT', g.m('MULTIPLY', nv, 2.), 1.)), 3.4)), .27); nail = g.ramp(r_, 1.0, .93); rimn = g.m('MULTIPLY', g.ramp(r_, .86, .98), g.ramp(r_, 1.14, 1.02)); edge = g.m('MULTIPLY', nail, g.ramp(nv, .93, .97)); c = g.mix(nail, c, g.mix(g.ramp(n2.outputs[0], .3, .7), (base[0] * 1.02, base[1] * .98, base[2] * 1.02, 1), (base[0] * 1.22, base[1] * 1.30, base[2] * 1.38, 1))); c = g.mix(edge, c, (.25, .20, .145, 1)); c = g.mix(g.m('MULTIPLY', rimn, g.ramp(n.outputs[0], .30, .62, .22, .80)), c, (.060, .038, .025, 1)); rg = g.new('TexNoise', Scale=1., Detail=2.); qn = g.new('CombineXYZ'); g.set(qn, 0, g.m('MULTIPLY', nu, 13.)); g.set(qn, 1, g.m('MULTIPLY', nv, .9)); g.set(rg, 'Vector', qn.outputs[0]); H = g.m('MULTIPLY', H, g.m('SUBTRACT', 1., g.m('MULTIPLY', nail, .93))); H = g.m('ADD', H, g.m('ADD', g.m('ADD', g.m('MULTIPLY', nail, .00030), g.m('MULTIPLY', g.m('MULTIPLY', nail, rg.outputs[0]), .000026)), g.m('MULTIPLY', rimn, -.00020)))
    bp = g.new('Bump', Strength=1., Distance=1., Height=H); p = g.new('BsdfPrincipled', {'subsurface_method': 'RANDOM_WALK_SKIN'}); g.set(p, 'Base Color', c); g.set(p, 'Subsurface Weight', g.m('SUBTRACT', 1., mm)); g.set(p, 'Subsurface Radius', (1., .36, .20)); g.set(p, 'Subsurface Scale', .0022 * DEEP); g.set(p, 'Roughness', g.m('SUBTRACT', g.m('ADD', g.m('ADD', .43, g.m('MULTIPLY', n2.outputs[0], .20)), g.m('MULTIPLY', thin, .22)), g.m('MULTIPLY', nail, .12))); g.set(p, 'IOR', 1.42); g.set(p, 'Coat Weight', g.m('MULTIPLY', g.m('SUBTRACT', 1., thin), .16)); g.set(p, 'Coat Roughness', .28); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def smooth_path(P, N, sig, lift):
    """A strap bridges the valleys: smooth the line, then raise it until it clears the cloth."""
    k = np.exp(-.5 * (np.arange(-3 * sig, 3 * sig + 1) / sig) ** 2); k /= k.sum(); n = len(k) // 2; f = lambda a: np.stack([np.convolve(np.r_[np.repeat(a[:1, j], n), a[:, j], np.repeat(a[-1:, j], n)], k, 'valid') for j in range(a.shape[1])], 1); S, M = f(P), nrm(f(N)); h = ((P - S) * M).sum(1); up = np.array([h[max(0, i - n // 2):i + n // 2 + 1].max() for i in range(len(h))]); up = f(up[:, None])[:, 0]; return S + M * (np.maximum(up, 0) + lift)[:, None], M


def ribbon(name, C, N, width, thick, mat, along=None):
    """A flat strap through the points C with its flat side towards N."""
    T = nrm(np.gradient(C, axis=0)); B = nrm(np.cross(T, N)); N = nrm(np.cross(B, T)); w, h = width / 2, thick / 2; sec = np.array([[-w, -h], [-w * 1.01, 0], [-w, h], [-w * .8, h * 1.15], [0, h * 1.05], [w * .8, h * 1.15], [w, h], [w * 1.01, 0], [w, -h], [0, -h]]); V = C[:, None] + B[:, None] * sec[None, :, :1] + N[:, None] * sec[None, :, 1:]; n, k = V.shape[:2]; i = np.arange(n * k).reshape(n, k); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]; U = np.stack([np.repeat(l[:, None], k, 1), np.broadcast_to(sec[None, :, 0], (n, k))], -1).reshape(-1, 2); o = mesh_obj(name, Z(V.reshape(-1, 3)), f, mat, U[f].reshape(-1, 2)); set_attr(o, 'stitch', np.zeros(n * k)); return o


class Soldier:
    def __init__(s, p, who, d, place, ground=None, cap=None, fine=1):
        s.p, s.who, s.south, s.d = p, who, who == 'south', d; south = s.south; s.capfile = cap; s.M = bpy.data.objects.new(who, None); bpy.context.scene.collection.objects.link(s.M); s.M.matrix_world = place; s.o = []; s.V, s.G, s.J = d[who + '_V'], d[who + '_G'], d[who + '_o']; s.ground = ground or (lambda x, z: 0 * x); s.stand = float(s.J[p.j('left_knee')][1]) > .25; col = OLIVE if south else KHAKI; s.col = col; s.flat = {}
        for q in ('trousers', 'jacket'):
            T, uv, pid, X, nm = (d[f'{who}_{q}_{k}'] for k in ('T', 'uv', 'pid', 'X', 'names')); T, pid = T.astype(np.int64), pid.astype(int); g, mp = s.maps(q); size = s.size; at = stitch.Atlas.uv(s.atlas, uv.astype(float), pid); sh = subdiv.Shell(T, at, len(X), fine); sh.th = np.full(sh.n, .0011); Y, mid, N = sh(X.astype(float)); o = mesh_obj(f'{who}_{q}', Z(Y), sh.F, cotton(f'{who}{q}', tuple(x * (1. if q == 'jacket' else .93) for x in col), mp, size), sh.uv.reshape(-1, 2)); set_attr(o, 'low', s.low(Y)); s.o.append(o); s.flat[q] = stitch.Flat(T, uv.astype(float), pid, nm, X)
        s.hands(); s.head(d); s.boots()
        if s.stand and south: import kit; kit.gear(s); kit.braces(s); s.cargo()
        elif s.stand: s.leather_belt(); s.puttees(d); s.beard(np.load(R0 + '/actors/son/base.npz', allow_pickle=True), 4600)
        elif south: s.web_belt(); s.braces(); s.cargo()
        else: s.leather_belt(); s.puttees(d); s.cap(cap); s.satchel(); s.beard(np.load(R0 + '/actors/son/base.npz', allow_pickle=True), 4600)
        for x in s.o:
            if x.parent is None: x.parent = s.M

    shut, Fc, cry = True, None, 1.
    def face_(s, b, who=None):
        if s.Fc is not None and who in (None, s.who): return s.Fc.astype(float)
        fs = R0 + '/work/uni2/' + FACES; return (np.load(fs)[who or s.who] if os.path.exists(fs) else b['V']).astype(float)

    def low(s, Y, reach=.40):
        """1 where the cloth touches the ground, 0 above splash height."""
        h = Y[:, 1] - s.ground(Y[:, 0], Y[:, 2]); return np.clip(1.05 * np.exp(-np.maximum(h - .012, 0) / .085) + .42 * (1 - ss(.05, reach, h)), 0, 1.2)

    def maps(s, q):
        """Paints the pattern sheet once, then keeps it."""
        os.makedirs(MAPS, exist_ok=True); path = f'{MAPS}{s.who}_{q}'; g = (uniform2.jacket if q == 'jacket' else uniform2.trousers)(s.who, .0115); A = stitch.Atlas(g); s.atlas, s.size = A, A.size
        if not os.path.exists(path + '_m.png'):
            sw = [('back', 0., 1.23, .15, .21, 1.), ('back', .27, 1.20, .07, .13, 1.), ('back', -.27, 1.20, .07, .13, 1.), ('sleeveL', .19, .10, .09, .10, 1.), ('sleeveL', -.19, .10, .09, .10, 1.), ('sleeveR', .19, .10, .09, .10, 1.), ('sleeveR', -.19, .10, .09, .10, 1.), ('frontL', .27, 1.20, .07, .13, 1.), ('frontR', -.27, 1.20, .07, .13, 1.)] if q == 'jacket' else [('bL', .02, .93, .10, .10, .8), ('bR', -.02, .93, .10, .10, .8)]
            A.paint(path, dict(collar=.0065, sleeve=.050, back=.022, front=.022) if q == 'jacket' else dict(f=.020, b=.020), seed=11 + 5 * s.south + 2 * (q == 'jacket'), sweat=sw, placket=('frontL',) if q == 'jacket' else None)
        return g, path

    def part(s, sel, mat, name, level=1, extra=0., att=None, V=None):
        q = s.p.quads; f = q[sel]; ids = np.unique(f); inv = np.full(len(s.p.V), -1); inv[ids] = np.arange(len(ids)); o = mesh_obj(name, Z((s.V if V is None else V)[ids]), inv[f], mat); (level and setattr(o.modifiers.new('s', 'SUBSURF'), 'render_levels', level)); set_attr(o, 'low', s.low(s.V[ids]) * .6 + extra); [set_attr(o, k, v[ids]) for k, v in (att or {}).items()]; s.o.append(o); return o

    def hands(s):
        import handskin; Soldier.HAND = getattr(Soldier, 'HAND', None) or handskin.measure(s.p)
        p = s.p; own = p.own; isl = np.array([('hand' in n) or ('elbow' in n) for n in own]); s.part(isl[p.quads].any(1) & ~p.isHead[p.quads].any(1), skin(s.who + 'hands', (.315, .170, .106) if s.south else (.290, .150, .092), hand=True), s.who + '_hands', 2, att=Soldier.HAND)

    def head(s, d):
        """The modelled head with its photographic skin, dust, a wiped smear and the track of a tear; the neck below it in matching colour."""
        import actor, facehair as fh; from actor import skin_material; actor.OIL = OIL
        p = s.p; b = np.load(R0 + '/actors/son/base.npz', allow_pickle=True); fs = R0 + '/work/uni2/faces.npz'; F_ = s.face_(b); Vh = p.head(F_, s.G, s.J); s.Vh = Vh; t = b['tile'] == 1001; q = b['quads'][t]; uv = b['uv'][t]; M = None
        for _ in range(int(os.environ.get('HEADSUB', 2))): A, q, uv, _p = hm.subdivide(q, len(Vh) if M is None else M.shape[0], uv); M = A if M is None else A @ M
        s.Vs = (M @ Vh)[:len(Vh)]
        use = np.unique(q); inv = np.full(M.shape[0], -1); inv[use] = np.arange(len(use)); q = inv[q]; M = M.tocsr()[use]; S = M @ Vh; N = hm.normals(S, q); k = p.j('head'); L = (S - s.J[k]) @ s.G[k]; S = s.under(S, L[:, 1] < -.045, d); line = np.interp(np.abs(np.degrees(np.arctan2(L[:, 0], L[:, 2] - .010))), old_line[0], old_line[1]); gr = dict(zip(b['names'], b['groups'])); mk = fh.Marks(S, N, None, 7 + s.south); wet, film, washed = np.zeros(len(S)), np.zeros(len(S)), np.zeros(len(S)); up = s.G[k] @ np.array([0, 1., 0]); lat = s.G[k] @ np.array([1., 0, 0]); st, ln = [], []
        for sd, sg in (('left', 1), ('right', -1)):
            lid = np.nonzero((gr['eyelid_shrinkwrap'] > .5) & (b['V'][:, 0] * sg > 0))[0]; X = Vh[lid]; e = (X - X.mean(0)) @ s.G[k]; lo = X[(e[:, 1] < np.percentile(e[:, 1], 45))]; w = (lo - X.mean(0)) @ s.G[k]; z = lo[np.argsort(np.abs(w[:, 0] * sg - (.0060 if sg * lat[1] < 0 else .0010)) - .25 * w[:, 2])[:6]].mean(0); st.append(z + s.G[k] @ np.array([0, -.0022, .0012])); ln.append(.060 if sg * lat[1] < 0 else .038); z2 = lo[np.argsort(np.abs(w[:, 0] * sg - .0085) - .25 * w[:, 2])[:6]].mean(0); st.append(z2 + s.G[k] @ np.array([0, -.0024, .0010])); ln.append(.027 if sg * lat[1] < 0 else .070)
        ln = [x * s.cry for x in ln]; wet, film, washed = mk.tear(st, ln) if s.cry > .05 else (wet, film, washed); mk.paths = getattr(mk, 'paths', []); s.tears = mk.paths; s.water(mk) if s.cry > .05 else None; s.pendant(L, S) if s.cry > .05 and not s.south and s.stand else None; film = film * 0; c = s.G[k] @ np.array([1., 0, 0]); at = lambda x, y, z: s.J[k] + s.G[k] @ np.array([x, y, z]); dirt = sum(mk.smear(at(*a), s.G[k] @ np.array(v), z, g, sd) for a, v, z, g, sd in ((((-.048, .012, .085), (.8, -.45, 0), (.026, .010), .95, 3), ((.030, .082, .100), (1., .22, 0), (.030, .008), .75, 11), ((.050, -.022, .080), (.5, -.85, 0), (.022, .012), .85, 23)) if not s.south else (((.046, .010, .085), (.8, .45, 0), (.026, .010), .9, 5), ((-.020, .084, .100), (1., -.2, 0), (.030, .009), .7, 13)))); eye = np.exp(-(cKDTree(np.r_[tuple(Vh[np.nonzero((gr['eyelid_shrinkwrap'] > .5) & (b['V'][:, 0] * g > 0))[0]] for g in (1, -1))]).query(S)[0] / .0030) ** 2); lc = fh.lid_chains(b); nook = np.exp(-(cKDTree(Vh[[lc[q_][0][0] for q_ in lc]] - up * .0030).query(S)[0] / .0072) ** 2)
        own_ = f'{R0}/actors/{s.who}/maps'; real = os.path.exists(own_ + '/albedo.png'); m = weathered(skin_material(own_ if real else R0 + '/actors/son/maps', sss=.0023 * DEEP), (1., 1., 1.) if real else (.80, .66, .55) if s.south else (.78, .62, .50), .34, own_ if real else None); m.name = s.who + 'face'; o = mesh_obj(s.who + '_head', Z(S + N * film[:, None]), q, m, uv.reshape(-1, 2)); set_attr(o, 'scalp', ss(-.004, .010, L[:, 1] - line) * (L[:, 1] > 0)); [set_attr(o, n, v) for n, v in (('flush', (.22 if s.south else .55) + .5 * eye), ('compress', s.creased(b, F_, M, q)), ('wet', np.clip(wet + .55 * eye, 0, 1) * (1 - .97 * nook)), ('washed', np.clip(washed + .7 * eye, 0, 1)), ('dirt', dirt))]; s.o.append(o); own = p.own; nk = np.array([n in ('neck', 'spine_3', 'left_shoulder', 'right_shoulder') for n in own]) & (p.V[:, 1] > 1.36); s.part(nk[p.quads].all(1) & ~p.isHead[p.quads].all(1), skin(s.who + 'neck', (.31, .165, .100) if s.south else (.285, .145, .086), .16, .3), s.who + '_neck', 1, V=s.V - nrm(hm.normals(s.V, p.quads)) * (.014 * ss(.022, .055, cKDTree(S).query(s.V, distance_upper_bound=.5)[0].clip(0, .5)))[:, None]); s.facial(b, Vh)      # skin that the jacket covers lies a little deeper, or it shows through the cloth
        if s.stand and s.south: import kit; s.helm = kit.Helmet(s)
        s.grown() if GROWN and s.stand and not s.south else s.mop() if s.south or s.stand else s.crop()

    def under(s, S, low, d, deep=.006):
        """The modelled head carries a piece of chest with it; when he bends his head it would show through the tunic. What lies under the cloth stays under it."""
        if s.who + '_jacket_names' not in d: return S
        X = d[s.who + '_jacket_X'].astype(float); T = d[s.who + '_jacket_T'].astype(int)
        nm = [str(q) for q in d[s.who + '_jacket_names']]; T = T[np.array([nm[i].startswith(('front', 'back', 'yoke')) for i in d[s.who + '_jacket_pid']])]; n = np.zeros_like(X); f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); [np.add.at(n, T[:, j], f) for j in range(3)]; u = np.unique(T); X, n = X[u], nrm(n[u]); t = cKDTree(X); S = S.copy(); i = np.nonzero(low)[0]; moved = 0
        for _ in range(3): di, m = t.query(S[i]); h = ((S[i] - X[m]) * n[m]).sum(1); lat = np.linalg.norm(S[i] - X[m] - h[:, None] * n[m], axis=1); b = (di < .06) & (lat < .010) & (h > -deep); S[i[b]] -= n[m[b]] * (h[b] + deep)[:, None]; moved = max(moved, int(b.sum()))
        print(s.who, 'chest points kept under the tunic', moved, 'of', len(i), flush=True); return S

    def water(s, mk, width=.00100):
        """Tears as water: a thin stream that has found its way down the skin, swollen where it slowed, a full drop at its end."""
        from actor import wet_material; from scipy.interpolate import CubicSpline; m = bpy.data.materials.get('tear') or wet_material('tear', 1.336); rng = np.random.default_rng(31); k = 15; x = np.linspace(-1, 1, k)
        def noise(n, w): a = np.convolve(rng.normal(0, 1, n + 6 * w), np.hanning(3 * w) / np.hanning(3 * w).sum(), 'same')[3 * w:3 * w + n]; return a / (a.std() + 1e-9)
        print(s.who, 'tears', [(len(P), P[0].round(3).tolist(), P[-1].round(3).tolist()) for P in s.tears], flush=True)
        for r, P in enumerate(s.tears):
            if len(P) < 9: continue
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(L[-1] / .00022); u = np.linspace(0, 1, n); X = CubicSpline(L / L[-1], P)(u); t = nrm(np.gradient(X, axis=0)); d, j = mk.t.query(X, k=8); w = 1 / (d + 2e-4) ** 2; N = nrm((mk.N[j] * w[..., None]).sum(1)); B = nrm(np.cross(N, t)); sl = L[-1] * (1 - u)
            wd = width * np.clip(1 + .30 * noise(n, 14) + .22 * noise(n, 40), .45, 1.8) * np.interp(u, [0, .04, 1], [.6, 1., 1.]); drop = np.exp(-((sl - .0017) / .00125) ** 2); wd = wd * (1 - drop) + .00185 * drop; tip = np.sqrt(np.clip(1 - np.clip((.0017 - sl) / .0017, 0, 1) ** 2, 0, 1)); wd = wd * np.maximum(tip, .02); ht = wd * (.34 * np.clip(1 + .45 * noise(n, 22), .35, 2.) * (1 - drop) + .68 * drop)
            G_ = (X[:, None] + B[:, None] * (x[None, :, None] * wd[:, None, None])).reshape(-1, 3); d, j = mk.t.query(G_, k=6); w = 1 / (d + 2e-4) ** 2; w /= w.sum(1, keepdims=True); c = (mk.S[j] * w[..., None]).sum(1); M_ = nrm((mk.N[j] * w[..., None]).sum(1)); G_ = G_ - M_ * ((G_ - c) * M_).sum(1)[:, None]; z = (ht[:, None] * (1 - x[None] ** 2) ** .75 - .00003).ravel(); i = np.arange(n * k).reshape(n, k); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); V = G_ + M_ * z[:, None]
            v = V[f]; fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); f = f[:, ::-1] if ((fn * M_[f[:, 0]]).sum(1) > 0).mean() < .5 else f; o = mesh_obj(f'{s.who}_tear{r}', Z(V), f, m); o.data.polygons.foreach_set('use_smooth', np.ones(len(o.data.polygons), bool)); s.o.append(o)

    def pendant(s, L, S, k=1.):
        """What has run down beside the nose gathers at its tip and hangs there. L: skin points in the head's frame, S: the same in the room."""
        from actor import wet_material; m = bpy.data.materials.get('tear') or wet_material('tear', 1.336); c = np.nonzero((np.abs(L[:, 0]) < .010) & (L[:, 1] > .0) & (L[:, 1] < .060))[0]; tip = c[np.argmax(L[c, 2])]; near = np.nonzero(np.linalg.norm(S - S[tip], axis=1) < .010)[0]; near = near[np.argsort(S[near, 1])[:12]]; at = S[near].mean(0) + [0, .0007, 0]; s.nose = at
        if not PENDANT: return
        h = np.array([0, .5, 1.1, 1.8, 2.5, 3.1, 3.55, 3.85, 4.0]) * .001 * k; r = np.array([1.35, 1.28, 1.36, 1.52, 1.50, 1.22, .82, .42, .012]) * .001 * k; u = np.linspace(0, 1, 34); H, R = np.interp(u, np.linspace(0, 1, 9), h), np.interp(u, np.linspace(0, 1, 9), r); g = np.hanning(7); g /= g.sum(); R[3:-3] = np.convolve(R, g, 'valid'); a = np.linspace(0, 2 * np.pi, 40, endpoint=False); V = np.stack([R[:, None] * np.cos(a), np.broadcast_to(-H[:, None], (34, 40)), R[:, None] * np.sin(a)], -1).reshape(-1, 3) + at; i = np.arange(34 * 40).reshape(34, 40); j = np.roll(i, -1, 1); f = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4); x = Z(V); q = x[f]; o_ = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); out = ((q.mean(1) - Z(at[None])[0] - [0, 0, -.002 * k]) * o_).sum(1); f = f[:, ::-1] if np.median(out) < 0 else f; o = mesh_obj(s.who + '_drop', x, f, m); s.o.append(o); print(s.who, 'drop hangs at', at.round(3), flush=True)

    def creased(s, b, F_, M, q):
        """Skin folds where the expression has pushed it together: how much every patch has shrunk against the resting face."""
        z = np.load(R0 + '/work/uni2/' + FACES)
        if s.who + '0' not in z.files: return np.zeros(M.shape[0])
        def area(X): f = .5 * np.linalg.norm(np.cross(X[q[:, 2]] - X[q[:, 0]], X[q[:, 3]] - X[q[:, 1]]), axis=1); return sum(np.bincount(q[:, i], f, len(X)) for i in range(4))
        N0_ = z[s.who + '0'].astype(float); A0 = M @ N0_; c = np.clip(1 - area(M @ F_) / np.maximum(area(A0), 1e-12), 0, .5) * 2.6; e = [N0_[np.nonzero((dict(zip(b['names'], b['groups']))['eyelid_shrinkwrap'] > .5) & (b['V'][:, 0] * g > 0))[0]] for g in (1, -1)]; cr = sum(np.exp(-(np.linalg.norm((A0 - (E_[np.argmax(E_[:, 0] * g)] + [g * .010, -.001, -.004])) / [.013, .012, .016], axis=1)) ** 2) for E_, g in zip(e, (1, -1))); y = np.mean([E_[:, 1].mean() for E_ in e]); mid = np.exp(-((A0[:, 0] / .020) ** 2 + ((A0[:, 1] - y - .040) / .020) ** 2)) * (A0[:, 2] > 0); gl = np.exp(-((A0[:, 0] / .010) ** 2 + ((A0[:, 1] - y - .013) / .010) ** 2)) * (A0[:, 2] > 0)
        c = np.maximum(np.maximum(c, .95 * cr), np.maximum(.95 * mid, 1.05 * gl)); print(s.who, 'creases: skin pressed together, 50/95/99 %', np.percentile(c, [50, 95, 99]).round(2), flush=True); return np.clip(c, 0, 1.15)

    def facial(s, b, Vh):
        """Brows and lashes, hair by hair."""
        import facehair as fh; fs = R0 + '/work/uni2/faces.npz'; F = s.face_(b); rng = np.random.default_rng(21 + s.south); C = np.load(json.load(open(R0 + '/paths.json'))['canon'])['V'].astype(float); m, t_, out = nodes(s.who + 'brow'); g_ = G(t_); hb = g_.new('BsdfHairPrincipled', {'model': 'CHIANG', 'parametrization': 'MELANIN'}); g_.set(hb, 'Melanin', .995); g_.set(hb, 'Melanin Redness', .05); g_.set(hb, 'Roughness', .34); g_.set(hb, 'Radial Roughness', .5); t_.links.new(hb.outputs[0], out.inputs[0]); down, t2, out2 = nodes(s.who + 'fuzz'); g2 = G(t2); h2 = g2.new('BsdfHairPrincipled', {'model': 'CHIANG', 'parametrization': 'MELANIN'}); g2.set(h2, 'Melanin', .55); g2.set(h2, 'Melanin Redness', .3); g2.set(h2, 'Roughness', .42); g2.set(h2, 'Radial Roughness', .5); t2.links.new(h2.outputs[0], out2.inputs[0])
        for nm, (P, r) in (('brows', fh.brows(F, b, C, rng, 1.45 if s.south else 1.35, 1.12 if s.south else 1.42, up=.8 if s.south else 2.8, reach=1. if s.south else .86)), ('lashes', fh.lashes(F, b, rng, shut=s.shut)), ('fuzz', fh.fuzz(F, b, rng))): n, K = P.shape[:2]; Q = fh.carry(P.reshape(-1, 3), F, Vh, b); u = np.linspace(0, 1, K); hc = W.Curves(f'{s.who}_{nm}', np.zeros((n, K, 3)), (1 - .82 * u ** 2.2)[None] * r[:, None] * .001, m if nm != 'fuzz' else down); hc.set(Z(Q).reshape(n, K, 3)); s.o.append(hc.o)

    def beard(s, b, n=5200):
        import facehair as fh; F = s.face_(b); P, r = fh.stubble(F, b, np.random.default_rng(5), n); n, K = P.shape[:2]; Q = fh.carry(P.reshape(-1, 3), F, s.Vh, b); hc = W.Curves(s.who + '_stubble', np.zeros((n, K, 3)), np.linspace(1, .55, K)[None] * r[:, None] * .001, bpy.data.materials[s.who + 'brow']); hc.set(Z(Q).reshape(n, K, 3)); s.o.append(hc.o)

    def solids(s):
        """What the hair must lie on: the other man's skin, face and cloth, as points with normals (metres, pair frame)."""
        if not s.d: return np.zeros((0, 3)), np.zeros((0, 3))
        d, w, p = s.d, 'north' if s.south else 'south', s.p; b = np.load(R0 + '/actors/son/base.npz', allow_pickle=True); fs = R0 + '/work/uni2/' + FACES; F_ = (np.load(fs)[w] if os.path.exists(fs) else b['V']).astype(float); V = d[w + '_V'].astype(float); keep = np.unique(p.quads[~p.isHead[p.quads].any(1)]); N = hm.normals(V, p.quads); X = d[w + '_jacket_X'].astype(float); T = d[w + '_jacket_T'].astype(int); n = np.zeros_like(X); f = np.cross(X[T[:, 1]] - X[T[:, 0]], X[T[:, 2]] - X[T[:, 0]]); [np.add.at(n, T[:, j], f) for j in range(3)]; H = p.head(F_, d[w + '_G'], d[w + '_o']); hn = hm.normals(H, b['quads']); own = p.own; bare = np.array(['hand' in q or 'elbow' in q for q in own])[keep]; P = np.r_[V[keep][bare], H, X]; M = np.r_[N[keep][bare], hn, nrm(n)]
        return P, M

    def mop(s, n=None, K=12):
        """A boy's hair that has not seen a barber for months: three to six centimetres on top, stiff with sweat and dust, in uneven locks, pressed flat where the hand holds it."""
        import groom; p = s.p; damp = not s.south; n = n or (STRANDS if damp else 135000); thin = THIN if damp else .000070; k = p.j('head'); A, a = s.G[k], s.J[k]; V = s.V; t = p.quads[p.isHead[p.quads].all(1)]; Lv = (V - a) @ A; c = Lv[t].mean(1); ln_ = lambda q: np.interp(np.abs(np.degrees(np.arctan2(q[:, 0], q[:, 2] - .010))), *old_line); t = t[(c[:, 1] > ln_(c) - .016) & (np.linalg.norm(c - [0, .085, .0], axis=1) > .055)]
        ar = np.linalg.norm(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 3]] - V[t[:, 0]]), axis=1); cc = Lv[t].mean(1); ar = ar * (1 + 1.1 * ss(100, 150, np.abs(np.degrees(np.arctan2(cc[:, 0], cc[:, 2] - .010)))) * (1 - ss(.03, .10, cc[:, 1]))); rng = np.random.default_rng(4); i = rng.choice(len(t), n, p=ar / ar.sum()); w = rng.random((n, 2, 1)); B = lambda Q: (Q[t[i, 0]] * (1 - w[:, 0]) + Q[t[i, 1]] * w[:, 0]) * (1 - w[:, 1]) + (Q[t[i, 3]] * (1 - w[:, 0]) + Q[t[i, 2]] * w[:, 0]) * w[:, 1]
        l, nr = B(Lv), nrm(B(hm.normals(V, p.quads))) @ A; e = l[:, 1] - ln_(l); az_ = np.abs(np.degrees(np.arctan2(l[:, 0], l[:, 2] - .010))); k_ = rng.random(n) < ss(-.010, .010, e + rng.normal(0, .002, n)); l, nr, e, az_ = l[k_], nr[k_], e[k_], az_[k_]; n = len(l); top = ss(.088, .150, l[:, 1]); nape = ss(120, 165, az_) * (1 - ss(.02, .09, l[:, 1])); front = ss(.030, .080, l[:, 2]) * ss(.070, .100, l[:, 1]); ln = ((.021 + (.046 + .044 * front) * top) if damp else (.015 + .036 * top)) * (1 - .55 * nape) * np.clip(rng.normal(1., .13 if damp else .17, n), .45, 1.4) * (.16 + .84 * ss(-.004, .020 if damp else .030, e))
        wh = np.array([.014, 0, -.092]) if damp else np.array([.016, 0, -.058]); r_ = np.stack([l[:, 0] - wh[0], 0 * e, l[:, 2] - wh[2]], 1); fl = nrm(r_) + (.35 if damp else .75) * np.stack([-r_[:, 2], 0 * e, r_[:, 0]], 1) / (np.linalg.norm(r_, axis=1, keepdims=True) + 1e-6) + (np.array([.38, 0, .25]) * top[:, None] + np.array([.95, 0, .10]) * front[:, None] if damp else 0.); side = 1 - ss(.05, .125, l[:, 1]); fl = nrm(nrm(fl) * (1 - .8 * side)[:, None] + np.array([0, -1., .22]) * (.15 + .85 * side)[:, None]); g = A.T @ np.array([0, -1., 0.])
        # every lock has its own mind: a lean, a lift and a bend shared by the hairs that grow together
        nl = 560 if damp else 760; G_ = rng.choice(n, nl, replace=False); _, q = cKDTree(l[G_]).query(l + rng.normal(0, .0016, (n, 3))); crown = ss(.128, .150, l[:, 1]) * (1 - front); cr_ = (.50 + .50 * ss(.010, .048, np.linalg.norm(r_, axis=1))) * (1 + .75 * crown) if damp else 1.; long_ = np.clip(rng.normal(1., .26, nl), .50, 1.55)[q] if damp else 1.; ln = ln * (1 + (long_ - 1) * (.35 + .65 * front)) if damp else ln; lean, lift, bend = rng.normal(0, .36 if damp else .42, (nl, 3))[q], (np.clip(rng.normal(.74, .26, nl), .22, 1.25) if damp else np.clip(rng.normal(1., .38, nl), .25, 2.))[q], rng.normal(0, .60 if damp else .50, (nl, 3))[q]; u = np.linspace(0, 1, K); P = np.empty((n, K, 3)); P[:, 0] = l - nr * .0006; x = P[:, 0].copy()
        for j in range(1, K):
            v = (j - .5) / (K - 1); out = (.95 * lift * cr_ * (1 - .72 * v))[:, None] * (.62 + .38 * top)[:, None]; dr = nrm(nr * out + fl * (.55 + .9 * v) + lean * (.25 + .75 * v) * (.4 + .6 * top)[:, None] + bend * v * v * top[:, None] + g * ((.26 + 1.25 * v * v) * (1 + .45 * front[:, None]) * (1 - .45 * crown[:, None]) if damp else (.12 + .75 * v * v)) + rng.normal(0, .045, (n, 3))); x = x + dr * (ln / (K - 1))[:, None]; P[:, j] = x
        P0 = P; P = groom.clump(P * 1000, rng, [(560, LOCKS[0], 1.0, 1.3), (3800, LOCKS[1], 1.2, .45)] if damp else [(760, .80, 1.05, 1.3), (5200, .46, 1.3, .45)]) / 1000; P = P0 + (P - P0) * (ss(.017, .036, ln) * (1 - .9 * nape))[:, None, None];      # only long hair gathers into locks; clipped hair stands evenly
        tip = P[:, -1] - l; far = np.linalg.norm(tip, axis=1); q9 = cKDTree(l).query(l, k=24)[1]; md = np.median(tip[q9], 1); off = np.linalg.norm(tip - md, axis=1) / np.maximum(far, .004); k9 = ss(.75, 1.3, off)[:, None, None]; P = P * (1 - .8 * k9) + (l[:, None] + md[:, None] * u[None, :, None]) * (.8 * k9)      # a lock that stands alone leans back to its neighbours
        tr = cKDTree(l); hd = Lv[np.unique(t)]; hN = (nrm(hm.normals(V, p.quads)) @ A)[np.unique(t)]
        if damp: b_ = np.load(R0 + '/actors/son/base.npz', allow_pickle=True); fv = (s.Vh - a) @ A; fn = nrm(hm.normals(s.Vh, b_['quads'])) @ A; f_ = (fv[:, 1] > .02) & (fv[:, 2] > .03) & (cKDTree(hd).query(fv)[0] > .004) & (np.abs(np.linalg.norm(fn, axis=1) - 1) < .1); hd, hN = np.r_[hd, fv[f_]], np.r_[hN, fn[f_]]        # the fringe lies on the brow
        hT = cKDTree(hd)
        for j in range(1, K): _, m = hT.query(P[:, j]); h = ((P[:, j] - hd[m]) * hN[m]).sum(1); P[:, j] += hN[m] * np.maximum(.0011 + .0016 * min(1., j / 5) - h, 0)[:, None]
        W_ = P @ A.T + a; Q, M = s.solids(); near = np.linalg.norm(Q - W_[:, 0].mean(0), axis=1) < .32; Q, M = Q[near], M[near]; T_ = cKDTree(Q); hit = 0
        for _ in range(3):
            for j in range(1, K): di, m = T_.query(W_[:, j], distance_upper_bound=.030); ok = np.nonzero(np.isfinite(di))[0]; m = m[ok]; h = ((W_[ok, j] - Q[m]) * M[m]).sum(1); lat = np.linalg.norm(W_[ok, j] - Q[m] - h[:, None] * M[m], axis=1); b = (h < .0009) & (lat < .010); hit += int(b.sum()); W_[ok[b], j] += M[m[b]] * (.0009 - h[b])[:, None]
        bad = ~np.isfinite(W_).all((1, 2)); W_ = W_[~bad]; n = len(W_); print('hair', n, 'strands; points moved off the other man', hit, 'not finite', int(bad.sum()), 'reach', np.ptp(W_.reshape(-1, 3), axis=0).round(3), flush=True); m = s.hairmat(.10 if damp else 1.)
        if getattr(s, 'helm', None) is not None: W_, k8 = s.helm.under(W_); W_ = W_[k8]; n = len(W_)
        hc = W.Curves(s.who + '_hair', np.zeros((n, K, 3)), np.interp(u, [0, .5, .8, 1.], [1., .94, .66, .16])[None] * thin * np.clip(rng.normal(1, .14, (n, 1)), .6, 1.4), m); hc.set(Z(W_.reshape(-1, 3)).reshape(n, K, 3)); s.o.append(hc.o)

    def grown(s, n=None, K=14):
        """The teacher's hair: clipped round the ears and the nape some months ago and grown out since; a hand's breadth on top, parted on his right and swept over, a few locks fallen on the brow. Damp, so the hairs gather in fine points."""
        import groom; p = s.p; n = n or STRANDS; k = p.j('head'); A, a = s.G[k], s.J[k]; V = s.V; rng = np.random.default_rng(HSEED)
        t = p.quads[p.isHead[p.quads].all(1)]; Lv = (V - a) @ A; Nv = nrm(hm.normals(V, p.quads)) @ A; azim = lambda q: np.abs(np.degrees(np.arctan2(q[:, 0], q[:, 2] - .010))); line = lambda q: np.interp(azim(q), *old_line)
        c = Lv[t].mean(1); t = t[(c[:, 1] > line(c) - .016) & (np.linalg.norm(c - [0, .085, .0], axis=1) > .055)]; ar = np.linalg.norm(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 3]] - V[t[:, 0]]), axis=1); i = rng.choice(len(t), n, p=ar / ar.sum()); w = rng.random((n, 2, 1))
        B = lambda Q: (Q[t[i, 0]] * (1 - w[:, 0]) + Q[t[i, 1]] * w[:, 0]) * (1 - w[:, 1]) + (Q[t[i, 3]] * (1 - w[:, 0]) + Q[t[i, 2]] * w[:, 0]) * w[:, 1]; l, nr = B(Lv), nrm(B(Nv)); e = l[:, 1] - line(l); keep = rng.random(n) < ss(-.009, .011, e + rng.normal(0, .0025, n)); l, nr, e = l[keep], nr[keep], e[keep]; n = len(l); az = azim(l)
        x, y, z = l.T; top = ss(.092, .150, y); side = 1 - ss(.060, .118, y); front = ss(.030, .078, z) * ss(.075, .104, y); nape = ss(118, 160, az) * (1 - ss(.015, .085, y)); ear = ss(62, 80, az) * (1 - ss(118, 135, az)) * (1 - ss(.062, .100, y))
        # one mind per lock: how long it is, how far it stands off, where it leans; one lock in four of the front has fallen on the brow
        nl = 430; g0 = rng.choice(n, nl, replace=False); q = cKDTree(l[g0]).query(l + rng.normal(0, .0019, (n, 3)))[1]; f0 = front[g0]; fell = ((rng.random(nl) < .22) & (f0 > .35)).astype(float)[q]; part = np.tanh((x + .030 + .003 * np.sin(z * 90)) / .010)
        long_ = np.clip(rng.normal(1., .20, nl), .62, 1.45)[q]; ln = (.0085 + .0135 * ss(.040, .100, y) + .034 * top + .038 * front * (1 + .30 * np.clip(x / .06, -1, 1))) * (1 - .45 * nape) * (1 + (long_ - 1) * (.25 + .75 * np.maximum(top, front))) * np.clip(rng.normal(1., .15, n), .5, 1.35) * (.14 + .86 * ss(-.004, .022, e)) * (1 - .35 * ear)
        lean, lift, bend = rng.normal(0, .30, (nl, 3))[q], np.clip(rng.normal(.70, .22, nl), .25, 1.15)[q], rng.normal(0, .52, (nl, 3))[q]
        wh = np.array([.014, 0, -.092]); r_ = np.stack([x - wh[0], 0 * x, z - wh[2]], 1); rn = np.linalg.norm(r_, axis=1, keepdims=True) + 1e-6; swirl = np.stack([-r_[:, 2], 0 * x, r_[:, 0]], 1) / rn; sweep = np.stack([part * 1.05, 0 * x, np.full(n, .42)], 1); down = np.array([.10, -.25, 1.]); fl = nrm(r_) * .8 + swirl * .30 + (sweep * (1 - fell[:, None]) + down * fell[:, None]) * (.75 * top + .75 * front)[:, None]
        fl = nrm(nrm(fl) * (1 - .88 * side)[:, None] + np.array([0, -1., -.12]) * (.10 + .90 * side)[:, None]); g = A.T @ np.array([0, -1., 0.]); crown = ss(.128, .150, y) * (1 - front); u = np.linspace(0, 1, K); P = np.empty((n, K, 3)); P[:, 0] = l - nr * .0006; at = P[:, 0].copy(); stray = (rng.random(n) < .045).astype(float); own = rng.normal(0, 1, (n, 3))
        b_ = np.load(R0 + '/actors/son/base.npz', allow_pickle=True); fv = (s.Vh - a) @ A; fn = nrm(hm.normals(s.Vh, b_['quads'])) @ A; hd, hN = Lv[np.unique(t)], Nv[np.unique(t)]; f_ = (fv[:, 1] > -.02) & (cKDTree(hd).query(fv)[0] > .003) & (np.abs(np.linalg.norm(fn, axis=1) - 1) < .1); hd, hN = np.r_[hd, fv[f_]], np.r_[hN, fn[f_]]; hT = cKDTree(hd); off = rng.uniform(.0004, .0022, n); pile = np.clip(rng.normal(1., .30, nl), .45, 1.7)[q] * rng.uniform(.35, 1.1, n)
        for j in range(1, K):
            v = (j - .5) / (K - 1); out = lift * (.95 * (.34 + .66 * top) * (1 - .30 * crown) * (1 - .55 * ear) * (1 - .74 * v)); dr = nrm(nr * out[:, None] + fl * (.62 + .85 * v) + lean * (.22 + .70 * v) * (.25 + .75 * top)[:, None] + bend * v * v * (.2 + .8 * top)[:, None] + g * (.22 + 1.15 * v * v) * (1 + .40 * front[:, None]) * (1 - .40 * crown[:, None]) + own * (.045 + stray * .30 * v)[:, None] + rng.normal(0, .035, (n, 3))); at = at + dr * (ln / (K - 1))[:, None]; m = hT.query(at)[1]; h = ((at - hd[m]) * hN[m]).sum(1); cap = (.0045 + .0135 * ss(.075, .140, hd[m, 1])) * pile + stray * .010; at = at + hN[m] * (np.maximum(off * min(1., j / 3) - h, 0) - .72 * np.maximum(h - cap, 0))[:, None]; P[:, j] = at      # hair lies in a layer: thick on the crown, close at the sides, close on the brow
        P0 = P; P = groom.clump(P * 1000, rng, [(430, LOCKS[0], 1.15, 1.5), (3000, LOCKS[1], 1.1, .60), (17000, .60, .9, .16)]) / 1000; P = P0 + (P - P0) * (ss(.012, .032, ln) * (1 - .9 * nape) * (1 - .92 * stray))[:, None, None]
        # nothing sinks into the skin; the fringe lies on the brow
        for j in range(1, K): m = hT.query(P[:, j])[1]; h = ((P[:, j] - hd[m]) * hN[m]).sum(1); P[:, j] += hN[m] * np.maximum(off * min(1., j / 3) + .0004 - h, 0)[:, None]
        W_ = P @ A.T + a; Q, M = s.solids(); near = np.linalg.norm(Q - W_[:, 0].mean(0), axis=1) < .32; Q, M = Q[near], M[near]; T_ = cKDTree(Q)
        for _ in range(3):
            for j in range(1, K): di, m = T_.query(W_[:, j], distance_upper_bound=.030); ok = np.nonzero(np.isfinite(di))[0]; m = m[ok]; h = ((W_[ok, j] - Q[m]) * M[m]).sum(1); lat = np.linalg.norm(W_[ok, j] - Q[m] - h[:, None] * M[m], axis=1); b = (h < .0009) & (lat < .010); W_[ok[b], j] += M[m[b]] * (.0009 - h[b])[:, None]
        W_ = W_[np.isfinite(W_).all((1, 2))]; n = len(W_); print('hair', n, 'strands, reach', np.ptp(W_.reshape(-1, 3), axis=0).round(3), flush=True)
        hc = W.Curves(s.who + '_hair', np.zeros((n, K, 3)), np.interp(u, [0, .55, .85, 1.], [1., .95, .66, .20])[None] * THIN * np.clip(rng.normal(1, .16, (n, 1)), .6, 1.45), s.hairmat(.10)); hc.set(Z(W_.reshape(-1, 3)).reshape(n, K, 3)); s.o.append(hc.o)

    def hairmat(s, dusty=1.):
        """Black hair, dull with sweat; dust sits on the outer ends."""
        m, t_, out = nodes(s.who + 'hair'); g_ = G(t_); hb = g_.new('BsdfHairPrincipled', {'model': 'CHIANG', 'parametrization': 'MELANIN'}); g_.set(hb, 'Melanin', .9985); g_.set(hb, 'Melanin Redness', .0); g_.set(hb, 'Roughness', .27 if dusty > .5 else .21); g_.set(hb, 'Radial Roughness', .38 if dusty > .5 else .30); g_.set(hb, 'Coat', .22 if dusty > .5 else .24); g_.set(hb, 'Random Roughness', .35); g_.set(hb, 'Random Color', .0); g_.set(hb, 'IOR', 1.55 if dusty > .5 else 1.42); (dusty > .5) or [g_.set(hb, 'Roughness', .165), g_.set(hb, 'Radial Roughness', .27), g_.set(hb, 'Coat', .10), g_.set(hb, 'Offset', g_.m('ADD', .035, g_.m('MULTIPLY', g_.m('SUBTRACT', g_.new('HairInfo').outputs['Random'], .5), .42)))];      # every hair tilts its scales a little differently, so sunlight breaks into streaks
        di = g_.new('BsdfDiffuse'); di.inputs['Color'].default_value = (.215, .160, .108, 1); no = g_.new('TexNoise', Scale=21., Detail=4.); g_.set(no, 'Vector', g_.new('TexCoord').outputs['Object']); hi = g_.new('HairInfo'); mx = g_.new('MixShader'); g_.set(mx, 0, g_.m('MULTIPLY', g_.m('MULTIPLY', g_.ramp(hi.outputs['Random'], .30, 1.), g_.ramp(no.outputs[0], .40, .68)), g_.m('MULTIPLY', g_.ramp(hi.outputs['Intercept'], .15, .85, .25, 1.), .62 * dusty))); 
        if dusty > .5: t_.links.new(hb.outputs[0], mx.inputs[1])
        else:
            h2 = g_.new('BsdfHairPrincipled', {'model': 'CHIANG', 'parametrization': 'MELANIN'}); [g_.set(h2, k_, v_) for k_, v_ in (('Melanin', .9985), ('Melanin Redness', 0.), ('Roughness', .22), ('Radial Roughness', .34), ('Coat', 0.), ('Random Color', 0.), ('IOR', 1.14))]; m2 = g_.new('MixShader'); g_.set(m2, 0, g_.ramp(g_.m('FRACT', g_.m('MULTIPLY', hi.outputs['Random'], 7.31)), .30, .62)); t_.links.new(h2.outputs[0], m2.inputs[1]); t_.links.new(hb.outputs[0], m2.inputs[2]); t_.links.new(m2.outputs[0], mx.inputs[1])
        t_.links.new(di.outputs[0], mx.inputs[2]); t_.links.new(mx.outputs[0], out.inputs[0]); return m

    def crop(s):
        """Hair clipped close at the sides and nape, a finger long on top, thick and black."""
        p = s.p; k = p.j('head'); A, a = s.G[k], s.J[k]; V = s.V; t = p.quads[p.isHead[p.quads].all(1)]; L = (V - a) @ A; c = L[t].mean(1); ln_ = lambda q: np.interp(np.abs(np.degrees(np.arctan2(q[:, 0], q[:, 2] - .010))), *old_line); keep = (c[:, 1] > ln_(c) - .004) & (np.linalg.norm(c - [0, .085, .0], axis=1) > .055)
        t = t[keep]; ar = np.linalg.norm(np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 3]] - V[t[:, 0]]), axis=1); rng = np.random.default_rng(3 + s.south); n = 210000 if s.south else 150000; i = rng.choice(len(t), n, p=ar / ar.sum()); w = rng.random((n, 2, 1)); B = lambda Q: (Q[t[i, 0]] * (1 - w[:, 0]) + Q[t[i, 1]] * w[:, 0]) * (1 - w[:, 1]) + (Q[t[i, 3]] * (1 - w[:, 0]) + Q[t[i, 2]] * w[:, 0]) * w[:, 1]; P = B(V); nr = nrm(B(hm.normals(V, p.quads))); l = (P - a) @ A; e = l[:, 1] - ln_(l) + rng.normal(0, .0022, n); k = e > 0; cz = s.capfit(s.capfile) if s.capfile and not s.south else None; k &= ((l - cz['ring'].mean(0)) @ cz['n'] < .004) if cz is not None else True; P, nr, l, e = P[k], nr[k], l[k], e[k]; n = len(P); top = ss(.095, .165, l[:, 1]); ln = (.0052 + .0190 * top ** 1.3) * rng.uniform(.62, 1.18, n) * (.45 + .55 * ss(0, .024, e)); wh = np.array([.016, 0, -.058]); r_ = np.stack([l[:, 0] - wh[0], 0 * e, l[:, 2] - wh[2]], 1); fl = nrm(nrm(r_) + .55 * np.stack([-r_[:, 2], 0 * e, r_[:, 0]], 1) / (np.linalg.norm(r_, axis=1, keepdims=True) + 1e-6)); fl = nrm(fl * top[:, None] + np.array([0, -1., -.20]) * (1 - top)[:, None]); cl = rng.normal(0, 1, (900, 3)); g = np.floor(l / .0065 + rng.normal(0, .18, (n, 3))).astype(int); hs = (g @ np.array([73856093, 19349663, 83492791])) % 900; dn = nrm(nr * (.95 - .30 * top)[:, None] + (fl @ A.T) * (.55 + .35 * top)[:, None] + cl[hs] * (.03 + .13 * top)[:, None] + rng.normal(0, .10, (n, 3))); u = np.linspace(0, 1, 6)[None, :, None]; C = P[:, None] + dn[:, None] * u * ln[:, None, None] + ((fl @ A.T) * .55 - np.array([0, .25, 0]) + cl[hs] * (.02 + .08 * top)[:, None])[:, None] * u ** 2 * ln[:, None, None] * .55; m, t_, out = nodes(s.who + 'hair'); g_ = G(t_); hb = g_.new('BsdfHairPrincipled', {'model': 'CHIANG', 'parametrization': 'MELANIN'}); g_.set(hb, 'Melanin', .96); g_.set(hb, 'Melanin Redness', .04); g_.set(hb, 'Roughness', .24); g_.set(hb, 'Radial Roughness', .36); g_.set(hb, 'Coat', .30); g_.set(hb, 'Random Roughness', .3); g_.set(hb, 'Random Color', .12); di = g_.new('BsdfDiffuse'); di.inputs['Color'].default_value = (.21, .158, .108, 1); no = g_.new('TexNoise', Scale=26., Detail=4.); g_.set(no, 'Vector', g_.new('TexCoord').outputs['Object']); mx = g_.new('MixShader'); g_.set(mx, 0, g_.m('MULTIPLY', g_.m('MULTIPLY', g_.ramp(g_.new('HairInfo').outputs['Random'], .25, 1.), g_.ramp(no.outputs[0], .42, .70)), min(.60, SPLASH * 1.3))); t_.links.new(hb.outputs[0], mx.inputs[1]); t_.links.new(di.outputs[0], mx.inputs[2]); t_.links.new(mx.outputs[0], out.inputs[0]); hc = W.Curves(s.who + '_hair', np.zeros((n, 6, 3)), np.array([1, .98, .92, .80, .58, .20])[None] * .000064 * np.ones((n, 1)), m); hc.set(Z(C.reshape(-1, 3)).reshape(n, 6, 3)); s.o.append(hc.o)

    def boots(s):
        """A scanned work boot in cracked leather. The foot stays rigid; it bends only at the ball and, above the ankle, turns into the shin."""
        p, S0 = s.p, old.Soldier
        if S0.BOOT is None:
            keep = set(bpy.data.objects); dummy = type('D', (), {'o': [], 'boots': S0.boots})(); dummy.boots(p, s.G, s.J); [bpy.data.objects.remove(o) for o in dummy.o]
        for sd in ('left', 'right'):
            f, k, tb = p.j(sd + '_foot'), p.j(sd + '_knee'), p.j(sd + '_toe_base'); J = p.J; base = np.array([J[f][0], -.010, J[f][2]]); ang = np.degrees(np.arctan2(J[tb][0] - J[f][0], J[tb][2] - J[f][2])); Rf, Rk, Rt = s.G[f], s.G[k], s.G[tb]; rel_k = uniform.rlog(Rf.T @ Rk); rel_t = uniform.rlog(Rf.T @ Rt)
            for me, U in S0.BOOT:
                m2 = me.copy(); U = U * ([1, 1, 1] if sd == 'left' else [-1, 1, 1]) * [1., 1., .97]; Y = U @ rot(ey, ang + 1e-6).T + base; a = ss(.105, .185, U[:, 1]); piv = J[f] + np.array([0, .018, 0]); b = ss(.118, .158, U[:, 2] + .25 * U[:, 1]); pt_ = J[tb] + np.array([0, .012, -.004]); X = np.empty_like(Y)
                for lo, hi in ((0., 1.),):
                    ra = uniform.rodr
                    # rotations by table: 65 steps are plenty
                    ta = np.stack([Rf @ ra(rel_k * x + 1e-12) for x in np.linspace(0, 1, 65)]); ia = np.clip((a * 64).round().astype(int), 0, 64); tt = np.stack([ra(rel_t * x + 1e-12) for x in np.linspace(0, 1, 65)]); ib = np.clip((b * 64).round().astype(int), 0, 64)
                Q = pt_ + np.einsum('nij,nj->ni', tt[ib], Y - pt_); X = np.einsum('nij,nj->ni', ta[ia], Q - piv) + (Rf @ (piv - J[f]) + s.J[f]); o = bpy.data.objects.new(s.who + '_boot_' + sd, m2); bpy.context.scene.collection.objects.link(o)
                if sd == 'right': m2.flip_normals()
                set_co(o, Z(X)); src = m2.materials[0] if m2.materials else None; m2.materials.clear(); m2.materials.append(boot_leather(src, (.036, .021, .012) if s.south else (.020, .015, .011))); set_attr(o, 'low', s.low(X) * .9 + .08); m2.shade_smooth(); s.o.append(o)

    def ring(s, y, q='jacket', n=240):
        """The closed line at pattern height y round the jacket."""
        fl = s.flat[q]; w = fl.uv[np.isin(fl.pid, [fl.names.index('back')])]; b = w[np.abs(w[..., 1] - y) < .02]; hw = np.abs(b[:, 0]).max() - .003; P, N = [], []
        for nm, a, b_ in (('back', -hw, hw), ('frontL', hw, .002), ('frontR', -.002, -hw)): c = fl(nm, np.c_[np.linspace(a, b_, n // 2 if nm == 'back' else n // 4, endpoint=False), np.full(n // 2 if nm == 'back' else n // 4, y)]); P.append(c[0]); N.append(c[1])
        return np.concatenate(P), np.concatenate(N)

    def hoop(s, y, sig=9, lift=.0035):
        P, N = s.ring(y); k = len(P); c = P.mean(0); a = s.G[s.p.j('spine_1')][:, 1]; o = nrm(P - c - np.outer((P - c) @ a, a)); S_, M = smooth_path(np.r_[P[-60:], P, P[:60]], np.r_[o[-60:], o, o[:60]], sig, lift); return S_[60:-60], M[60:-60], a

    def web_belt(s):
        """Cartridge belt: ten pockets, each with a flap and a snap, sagging a little with what is left in them."""
        C, N, up = s.hoop(uniform2.WEAR['south']['belt'], 10, .004); C2, N2 = np.r_[C, C[:2]], np.r_[N, N[:2]]; m = webbing('belt', (.150, .135, .078)); T = nrm(np.gradient(C2, axis=0)); o = ribbon(s.who + '_belt', C2, N2, .057, .0032, m); set_attr(o, 'low', np.full(len(o.data.vertices), .12)); s.o.append(o); l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(C2, axis=0), axis=1))]; tot = l[-1]; rng = np.random.default_rng(8); pm = webbing('pouch', (.135, .122, .070), .0022, .35)
        for i in range(10):
            x = (i + .5) / 10 * tot + rng.normal(0, .002); k = np.clip(np.searchsorted(l, x), 1, len(l) - 1); c, n, t = C2[k], N2[k], T[k]; n = nrm(n - .10 * up * 0); u = nrm(up - t * (up @ t)); n = nrm(np.cross(t, u)); n = n * np.sign(n @ N2[k]); s.pouch(c - u * .008, t, u, n, pm, rng, i)

    def pouch(s, c, t, u, n, mat, rng, i, w=.056, h=.078, dep=.024):
        """Body and flap as one soft height field; a and b run over the front."""
        fill = rng.uniform(.65, 1.1); na, nb = 46, 60; a, b = np.meshgrid(np.linspace(-1, 1, na), np.linspace(-1, 1, nb)); q = np.clip(1 - np.abs(a) ** 5, 0, 1) ** .42 * np.clip(1 - np.abs(b) ** 6, 0, 1) ** .36; sag = 1 + .22 * fill * np.clip(-b, 0, 1) - .10 * a * b * rng.normal(0, 1); wr = F.fbm(np.stack([a * 2.2 + 7 * i, b * 2.6, 0 * a], -1).reshape(-1, 3).astype(np.float64), 1., 4, 17 + i, .55).reshape(a.shape); edge = -.10 + .34 * np.abs(a) ** 1.6; fl = ss(edge - .015, edge + .010, b); gap = np.exp(-((b - edge) / .05) ** 2) * (b < edge); z = dep * q * sag * (.72 + .28 * fill) + .0011 * wr * q + fl * .0018 * q ** .3 - .0012 * gap; lip = .0030 * np.exp(-np.maximum(b - edge, 0) / .09) * fl * (1 - .6 * np.abs(a)); z += lip; P = c + t * (a * w / 2 * (1 + .03 * wr))[..., None] + u * (b * h / 2)[..., None] + n * (z + .002)[..., None]; ix = np.arange(na * nb).reshape(nb, na); f = np.stack([ix[:-1, :-1], ix[:-1, 1:], ix[1:, 1:], ix[1:, :-1]], -1).reshape(-1, 4); U = np.stack([a * w / 2, b * h / 2], -1).reshape(-1, 2); f = f if np.cross(P[0, 1] - P[0, 0], P[1, 0] - P[0, 0]) @ n > 0 else f[:, ::-1]; o = mesh_obj(f'pouch{i}', Z(P.reshape(-1, 3)), f, mat, U[f].reshape(-1, 2)); o.modifiers.new('s', 'SUBSURF').render_levels = 1; st = np.exp(-((b - edge - .055) / .012) ** 2) + np.exp(-((np.abs(a) - .90) / .03) ** 2) * (b < edge); set_attr(o, 'stitch', np.clip(st, 0, 1)); set_attr(o, 'low', np.full(na * nb, .10 + .12 * rng.random())); s.o.append(o); k = np.unravel_index(np.argmin((a - .0) ** 2 + (b - (edge.min() + .16)) ** 2), a.shape); bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10, radius=1); x = bpy.context.object; x.name = 'snap'; M = np.eye(4); M[:3, :3] = np.stack([Z(t) * .0058, Z(u) * .0058, Z(n) * .0026], 1); M[:3, 3] = Z(P[k] + n * .0010); x.matrix_world = Matrix(M.tolist()); x.data.shade_smooth(); x.data.materials.append(brass()); s.o.append(x)

    def braces(s):
        """Straps from the belt over the shoulders, crossing low on the back."""
        fl = s.flat['jacket']; y0 = uniform2.WEAR['south']['belt'] + .022; m = webbing('brace', (.150, .135, .080), .0026, .25)
        for sg in (1, -1): a = np.linspace(0, 1, 110); xy = np.c_[sg * (-.045 + .155 * ss(0, .95, a)), y0 + (1.440 - y0) * a]; P, N = fl('back', xy); xf = np.c_[sg * np.linspace(.112, .090, 60), np.linspace(1.445, y0 + .02, 60)]; Pf, Nf = fl('frontL' if sg > 0 else 'frontR', xf); P, N = smooth_path(np.r_[P, Pf], np.r_[N, Nf], 5, .0030 + .0022 * (sg > 0)); o = ribbon(f'{s.who}_brace{sg}', P, N, .036, .0026, m); set_attr(o, 'low', np.full(len(o.data.vertices), .05)); s.o.append(o)

    def patch(s, q, piece, box, rise, mat, n=(70, 90), name='patch', shape=None):
        """A piece of cloth sewn on: box = (x0, x1, y0, y1) on the pattern, rise(a, b) = height above the garment in metres."""
        fl = s.flat[q]; a, b = np.meshgrid(np.linspace(0, 1, n[0]), np.linspace(0, 1, n[1])); a2, b2 = shape(a, b) if shape else (a, b); xy = np.stack([box[0] + (box[1] - box[0]) * a2, box[2] + (box[3] - box[2]) * b2], -1).reshape(-1, 2); P, N = fl(piece, xy, 0.); w = min(n) // 14; 
        def blur(v): v = v.reshape(n[1], n[0], 3); k = np.exp(-.5 * (np.arange(-2 * w, 2 * w + 1) / w) ** 2); k /= k.sum(); v = np.pad(v, ((2 * w, 2 * w), (2 * w, 2 * w), (0, 0)), 'edge'); v = np.apply_along_axis(lambda x: np.convolve(x, k, 'valid'), 0, v); return np.apply_along_axis(lambda x: np.convolve(x, k, 'valid'), 1, v).reshape(-1, 3)
        r = rise(a, b).reshape(-1); B, M = blur(P), nrm(blur(N)); free = np.clip(r / .004, 0, 1)[:, None]; base = P * (1 - free * .8) + B * free * .8; X = base + M * (r + np.maximum(((P - base) * M).sum(1), 0) + .0012)[:, None]; i = np.arange(len(X)).reshape(n[1], n[0]); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); Q = X[f]; fn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 3] - Q[:, 0]); f = f if (fn * M[f[:, 0]]).sum(1).mean() > 0 else f[:, ::-1]; o = mesh_obj(name, Z(X), f, mat, None); md = o.modifiers.new('t', 'SOLIDIFY'); md.thickness = .0011; md.offset = 1.; o.modifiers.new('s', 'SUBSURF').render_levels = 1; set_attr(o, 'low', s.low(X)); s.o.append(o); return X.reshape(n[1], n[0], 3), M.reshape(n[1], n[0], 3)

    def cargo(s):
        """Thigh pockets: a bellows bag, half empty, with a buttoned flap."""
        for sg, pc in ((1, 'fL'), (-1, 'fR')):
            m = pocket_cloth(f'{s.who}pocket{sg}', tuple(x * .93 for x in s.col)); rg = np.random.default_rng(4 + sg); n1 = lambda a, b, k: F.fbm(np.stack([a * 3 + k, b * 3.4, 0 * a], -1).reshape(-1, 3).astype(np.float64), 1., 4, 5 + sg, .55).reshape(a.shape); bag = lambda a, b: (.0155 * np.clip(4 * a * (1 - a), 0, 1) ** .45 * np.clip(1 - np.abs(2 * b - 1) ** 4, 0, 1) ** .5 * (1.25 - .7 * b)) * (1 + .55 * n1(a, b, 0)); x0, x1 = (.075, .235) if sg > 0 else (-.235, -.075); s.patch('trousers', pc, (x0, x1, .560, .765), bag, m, name=f'{s.who}_pocket{sg}'); lid = lambda a, b: .0040 + .0175 * np.clip(4 * a * (1 - a), 0, 1) ** .45 * (1 - ss(.35, 1., b)) * (1 + .4 * n1(a, b, 9)) + .0040 * (1 - ss(0, .5, b)) * np.abs(2 * a - 1) ** 2
            X, M = s.patch('trousers', pc, (x0 - .004, x1 + .004, .715, .785), lid, m, (70, 40), f'{s.who}_flap{sg}', lambda a, b: (a, 1 - (1 - b) * (1 - .16 * np.clip(np.abs(2 * a - 1) - .55, 0, 1) / .45))); s.button(X[7, 35], M[7, 35], .0085, (.055, .052, .032))

    def button(s, c, n, r, col): t = nrm(np.cross(n, [0, 1., .01])); u = np.cross(n, t); bpy.ops.mesh.primitive_torus_add(major_radius=.74, minor_radius=.30, major_segments=28, minor_segments=10); x = bpy.context.object; M = np.eye(4); M[:3, :3] = np.stack([Z(t) * r, Z(u) * r, Z(n) * r * .55], 1); M[:3, 3] = Z(c + n * .0022); x.matrix_world = Matrix(M.tolist()); x.data.shade_smooth(); x.data.materials.append(manview.plain('button', col, .45)); s.o.append(x)

    def leather_belt(s):
        C, N, up = s.hoop(uniform2.WEAR['north']['belt'], 10, .0035); o = ribbon(s.who + '_belt', np.r_[C, C[:2]], np.r_[N, N[:2]], .044, .0036, manview.leather('beltleather', True)); set_attr(o, 'low', np.zeros(len(o.data.vertices))); s.o.append(o)

    def puttees(s, d):
        k = len(s.o); keep = old.cloth; old.cloth = lambda name, col, uvn=None, scale=.3, mud=.5, wet=.2, quilt=0.: wrap_cloth(name, col); old.Soldier.wraps(s, s.p, s.G, s.J, s.who, (.165, .140, .090)); old.cloth = keep
        for o in s.o[k:]: v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', v); v = v.reshape(-1, 3); set_attr(o, 'low', s.low(np.stack([v[:, 0], v[:, 2], -v[:, 1]], 1)))

    def capfit(s, path, back=float(os.environ.get('CAPBACK', 11.)), side=4.):
        """The cap pushed back off the brow, a little to one side: it turns about the band at the back of the head."""
        c = dict(np.load(path)); M = rot(np.array([1., 0, 0]), -back) @ rot(np.array([0, 0, 1.]), side); pv = np.array([0, c['ring'][:, 1].mean(), -.060]); c['X'] = (c['X'] - pv) @ M.T + pv; c['ring'] = (c['ring'] - pv) @ M.T + pv; c['n'] = M @ c['n']; return c

    def cap(s, path):
        if path is None: return
        c = s.capfit(path); k = s.p.j('head'); A, a = s.G[k], s.J[k]; T, uv, pid = c['T'].astype(np.int64), c['uv'].astype(float), c['pid'].astype(int); X = c['X']; m = cap_cloth('capcloth', KHAKI); off = np.array([[0., 0], [3., 0], [6., 0]]); sh = subdiv.Shell(T, uv + off[pid][:, None], len(X), 2); sh.th = np.full(sh.n, .0016); Y, _, _ = sh(X); o = mesh_obj(s.who + '_cap', Z(a + Y @ A.T), sh.F, m, sh.uv.reshape(-1, 2)); sm = np.unique(c['seams'][c['seams'] >= 0]); E = np.unique(np.sort(np.r_[T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]], 1), axis=0); E = E[np.isin(E, sm).all(1)]; Xs = X.copy()
        for _ in range(3): Xn = Xs * 0; w_ = np.zeros(len(Xs)); [(np.add.at(Xn, E[:, i], Xs[E[:, j]]), np.add.at(w_, E[:, i], 1)) for i, j in ((0, 1), (1, 0))]; k2 = w_ == 2; Xs[k2] = .5 * Xs[k2] + .5 * Xn[k2] / 2
        sd = cKDTree(np.concatenate([Xs[E[:, 0]] * (1 - f) + Xs[E[:, 1]] * f for f in np.linspace(0, 1, 13)])).query(Y)[0]; set_attr(o, 'seam', sd); set_attr(o, 'low', np.full(len(Y), .20)); up_ = (Y - c['ring'].mean(0)) @ (c['n'] / np.linalg.norm(c['n'])); set_attr(o, 'sweat', np.exp(-np.maximum(np.abs(up_) - .006, 0) / .013) * np.clip(.35 + 6 * Y[:, 2], 0, 1)); s.o.append(o); R = c['ring']; n = c['n']; an = np.arctan2(R[:, 0], R[:, 2]); q = np.abs(an) < 1.05; R = R[q]; an = an[q]; u = np.linspace(0, 1, 16); f = nrm(np.stack([np.sin(an) * .75, 0 * an, np.cos(an)], 1)); w = .050 * np.clip(np.cos(an / 1.05 * np.pi / 2), 0, 1) ** .55; P = R[None] + (f[None] * u[:, None, None] - n[None, None] * (.30 * u ** 1.4 + .10 * u)[:, None, None]) * w[None, :, None] - n * .001 - n[None, None] * (.010 * np.abs(an) ** 2)[None, :, None] * u[:, None, None]; g = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2]); fc = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4); U = np.stack([np.broadcast_to(an * .11, P.shape[:2]), u[:, None] * w[None]], -1).reshape(-1, 2); v = mesh_obj(s.who + '_peak', Z(a + P.reshape(-1, 3) @ A.T), fc, cap_cloth('peakcloth', KHAKI, .0065), U[fc].reshape(-1, 2)); md = v.modifiers.new('t', 'SOLIDIFY'); md.thickness = .0030; md.offset = 0; v.modifiers.new('b', 'SUBSURF').render_levels = 1; set_attr(v, 'seam', np.full(len(U), 1.)); set_attr(v, 'low', np.full(len(U), .12)); s.o.append(v)

    def satchel(s):
        """One strap from the right shoulder to the left hip; the bag rests on the skirt of the tunic."""
        fl = s.flat['jacket']; a = np.linspace(0, 1, 150); m = webbing('satchelstrap', (.185, .150, .092), .0024, .25); xy = np.c_[-.150 + (.150 + .262) * a ** 1.05, 1.418 + (.880 - 1.418) * a]; P, N = fl('back', xy); xf = np.c_[-np.linspace(.150, .05, 50)[::-1], np.linspace(1.418, 1.20, 50)[::-1]]; Pf, Nf = fl('frontR', xf); P, N = smooth_path(np.r_[Pf, P], np.r_[Nf, N], 6, .0034); o = ribbon(s.who + '_strap', P, N, .030, .0024, m); set_attr(o, 'low', np.full(len(o.data.vertices), .06)); s.o.append(o)


old_line = ([0, 28, 45, 55, 62, 70, 77, 80, 84, 89, 92, 95, 101, 107, 112, 116, 122, 132, 148, 165, 180], [.121, .122, .113, .099, .086, .073, .060, .034, .016, .017, .044, .0555, .0575, .0555, .045, .026, .004, -.014, -.034, -.044, -.047])      # height of the hairline round the head: brow, temple, sideburn, close over the ear, nape (metres above the head joint; the ear reaches .049)


class Bust(Soldier):
    """Head and neck of one of them with open, wet eyes: for the pictures in which the letter looks back at its readers. True size, round its own joints."""
    def __init__(s, p, who, face, place, cap=None, neck=(0., 0., 0.), head=(0., 0., 0.), pupil=2.3, red=.35, brim=.10, cry=0., beard=0, coll=None):
        s.p, s.who, s.south, s.d, s.capfile, s.shut, s.Fc, s.cry = p, who, who == 'south', {}, cap, False, face, cry; s.M = bpy.data.objects.new(who + '_bust', None); bpy.context.scene.collection.objects.link(s.M); s.M.matrix_world = place; s.o = []; s.flat = {}; e = lambda a: rot(np.array([0, 1., 0]), a[1]) @ rot(np.array([1., 0, 0]), a[0]) @ rot(np.array([0, 0, 1.]), a[2]); s.G, s.J = p.fk({'neck': e(neck), 'head': e(head)}); s.V = p.verts(s.G, s.J); s.ground = lambda x, z: 0 * x - 9.; s.col = OLIVE if s.south else KHAKI; b = np.load(R0 + '/actors/son/base.npz', allow_pickle=True); s.head({}); s.open(b, pupil, red, brim)
        if beard: s.beard(b, beard)
        if cap: s.cap(cap)
        for x in s.o:
            if x.parent is None: x.parent = s.M

    def open(s, b, pupil, red, brim):
        import actor, tears, types, facehair as fh; actor.OIL = OIL; g = dict(zip(b['names'], b['groups'])); V0, V = b['V'].astype(float), s.Vh; fit = lambda p: (lambda x: (x[:3], math.sqrt(x[3] + x[:3] @ x[:3])))(np.linalg.lstsq(np.c_[2 * p, np.ones(len(p))], (p ** 2).sum(1), rcond=None)[0]); actor.wet_material('cornea', 1.376); actor.wet_material('tear', 1.336); tp = f'{R0}/work/uni2/eye_{s.who}_{red:.2f}.png'; actor.eye_texture(tp, seed=5 + 4 * s.south, red=red); em = actor.eye_material(tp); s.eye = {}
        for sd in ('left', 'right'):
            k = (g[sd + '_eye'] > .5) & (g['eye_exteriors'] > .5) & (g['corneas'] < .5); c0, r0 = fit(V0[k]); c1, r1 = fit(V[k]); ir = V0[(g[sd + '_eye'] > .5) & (g['irises'] > .5)].mean(0) - c0; f = nrm(ir); r_ = nrm(np.cross([0, 1, 0], f)); F_ = np.stack([r_, np.cross(f, r_), f], 1); R, _t = actor.kabsch(V0[k], V[k]); E = actor.Eye(sd, em, None); M_ = R @ F_; E.place(M_ * (r1 / r0), c1, pupil); set_attr(E.inner_o, 'pupil', np.full(len(E.inner_o.data.vertices), pupil / actor.Eye.IRIS)); s.eye[sd] = dict(pos=c1, M=M_); s.o += [E.inner_o, E.outer_o]
        H = types.SimpleNamespace(back=np.arange(len(V)), eyes=s.eye); ch = fh.lid_chains(b); rim = tears.Rim(H, [dict(kind='lo', sd=sd, ch=ch[sd][1]) for sd in ch], None); rim.pose(s.Vs, brim); s.o += rim.o; W_ = V.copy()
        for nm, off in (('upper_teeth_and_gums', (0, -.0021, .0014)), ('lower_teeth_and_gums', (0, -.0002, .0008))): k = np.nonzero(g[nm] > .5)[0]; R, _t = actor.kabsch(V0[k], V[k]); W_[k] += R @ np.array(off)
        Q, uv, tile = b['quads'], b['uv'], b['tile']
        for tl, nm in ((1006, 'teeth'), (1007, 'tongue')):
            q, u, ids = hm.compact(Q[tile == tl], uv[tile == tl], np.ones((tile == tl).sum(), bool)); A, q2, u2, _p = hm.subdivide(q, len(ids), u); o = mesh_obj(s.who + nm, Z(A @ W_[ids]), q2, actor.flesh_material('tongue', (.42, .13, .12), .35, .002, .5, 300.) if nm == 'tongue' else actor.flesh_material('enamel', (.70, .60, .44), .24, .0012, .6), u2)
            if nm == 'teeth': gum = A @ g['gums'][ids]; o.data.materials.append(actor.flesh_material('gums', (.46, .15, .13), .32, .0015, .6)); o.data.polygons.foreach_set('material_index', (gum[q2].mean(1) > .5).astype(np.int32))
            s.o.append(o)


def weathered(m, tan, dirt=.42, maps=None):
    t = m.node_tree; g = G(t); b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); i = b.inputs['Base Color']; src = i.links[0].from_socket; ob = g.new('TexCoord').outputs['Object']; n = g.new('TexNoise', Scale=30., Detail=7., Roughness=.62); g.set(n, 'Vector', ob); n2 = g.new('TexNoise', Scale=170., Detail=4.); g.set(n2, 'Vector', ob); geo = g.new('NewGeometry'); cav = g.img(maps + '/cavity.png', True).outputs[0] if maps and os.path.exists(maps + '/cavity.png') else g.ramp(geo.outputs['Pointiness'], .497, .44); c = g.mix(1., src, (*tan, 1), 'MULTIPLY'); keep = g.m('SUBTRACT', 1., g.m('MULTIPLY', g.attr('washed').outputs['Fac'], .88)); sm = g.attr('dirt').outputs['Fac']; d = g.m('MULTIPLY', g.m('MULTIPLY', g.m('ADD', g.ramp(g.m('ADD', g.m('ADD', n.outputs[0], g.m('MULTIPLY', n2.outputs[0], .22)), g.m('MULTIPLY', cav, .30)), .50, .82), g.m('MULTIPLY', sm, .85)), dirt * 1.6), keep, clamp=True); c = g.mix(d, c, g.mix(.70, c, (.060, .041, .027, 1))); mm, thin, mc, mh, wetm = mud_layer(g, ob, g.m('ADD', g.m('ADD', .09, g.m('MULTIPLY', cav, .16)), g.m('MULTIPLY', sm, .28))); mm = g.m('MULTIPLY', mm, keep); thin = g.m('MULTIPLY', thin, keep); c = g.mix(g.m('MULTIPLY', thin, .45), c, g.mix(.6, c, mc)); c = g.mix(mm, c, mc); g.set(b, 'Base Color', c)
    lip = 0.
    if maps: q = g.new('SeparateColor'); g.set(q, 0, g.img(maps + '/rough_blood_lip.png', True).outputs[0]); lip = q.outputs[2]; c = g.mix(lip, c, g.mix(1., c, (.80, .72, .74, 1), 'MULTIPLY')); g.set(b, 'Base Color', c)
    r = b.inputs['Roughness'].links[0].from_socket; r = g.m('ADD', r, g.m('MULTIPLY', lip, .22)) if maps else r; g.set(b, 'Roughness', g.m('ADD', g.m('MULTIPLY', r, .92), g.m('MULTIPLY', g.m('MAXIMUM', mm, d), .20))); w = b.inputs['Coat Weight'].links[0].from_socket if b.inputs['Coat Weight'].links else .1; sw = g.ramp(n2.outputs[0], .46, .62); cw = g.m('MULTIPLY', g.m('ADD', w, g.m('MULTIPLY', sw, .30)), g.m('SUBTRACT', 1., g.m('MAXIMUM', mm, g.m('MULTIPLY', d, .6))), clamp=True); g.set(b, 'Coat Weight', g.m('MULTIPLY', cw, g.m('SUBTRACT', 1., g.m('MULTIPLY', lip, .82))) if maps else cw); return m


def brass():
    m = bpy.data.materials.get('brass')
    if m: return m
    m, t, out = nodes('brass'); g = G(t); n = g.new('TexNoise', Scale=300., Detail=4.); g.set(n, 'Vector', g.new('TexCoord').outputs['Object']); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', g.mix(g.ramp(n.outputs[0], .4, .65), (.060, .050, .030, 1), (.30, .21, .09, 1))); g.set(p, 'Metallic', .9); g.set(p, 'Roughness', .42); t.links.new(p.outputs[0], out.inputs[0]); return m


def boot_leather(src, base):
    """The scan keeps its creases and stitches (normal map) and its light and dark; the leather is re-dyed, scuffed grey-brown and caked."""
    m, t, out = nodes('boot'); g = G(t); ob = g.new('TexCoord').outputs['Object']; im = {}
    if src and src.use_nodes:
        for q in src.node_tree.nodes:
            if q.type == 'TEX_IMAGE' and q.image:
                for l in q.outputs[0].links: im['n' if l.to_node.type == 'NORMAL_MAP' else 'c' if 'Color' in l.to_socket.name else 'x'] = q.image
    n = g.new('TexNoise', Scale=30., Detail=8., Roughness=.65); g.set(n, 'Vector', ob); v = g.new('TexVoronoi', {'feature': 'DISTANCE_TO_EDGE'}, Scale=520.); g.set(v, 'Vector', ob); lum = .5
    if 'c' in im: tx = g.new('TexImage', {'image': im['c']}); bw = g.new('RGBToBW'); g.set(bw, 0, tx.outputs[0]); lum = g.ramp(bw.outputs[0], .008, .16)
    c = g.mix(lum, (*[x * .30 for x in base], 1), (*[x * 1.9 for x in base], 1)); geo = g.new('NewGeometry'); wear = g.ramp(g.m('ADD', geo.outputs['Pointiness'], g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), .14)), .515, .60); c = g.mix(g.m('MULTIPLY', wear, .65), c, (.115, .084, .060, 1)); low = g.attr('low').outputs['Fac']; mm, thin, mc, mh, wetm = mud_layer(g, ob, g.m('ADD', low, .06 + SPLASH * .62)); c = g.mix(g.m('MULTIPLY', thin, .62), c, mc); c = g.mix(mm, c, mc); H = g.m('ADD', g.m('MULTIPLY', g.ramp(v.outputs[0], 0, .12), .00010), mh); bp = g.new('Bump', Strength=1., Distance=1., Height=H)
    if 'n' in im: im['n'].colorspace_settings.name = 'Non-Color'; tn = g.new('TexImage', {'image': im['n']}); nm = g.new('NormalMap', Strength=1.15); g.set(nm, 'Color', tn.outputs[0]); g.set(bp, 'Normal', nm.outputs[0])
    p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', g.m('ADD', g.m('ADD', .36, g.m('MULTIPLY', n.outputs[0], .24)), g.m('MULTIPLY', thin, .30))); g.set(p, 'Specular IOR Level', .45); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def _weave(name, base, uvscale=None, lines=None, box=False, wool_=0., extra=None):
    """Plain woven cloth without a pattern sheet: threads, slubs, dirt, mud; lines: distance between rows of stitching across UV v."""
    m, t, out = nodes(name); g = G(t); ob = g.new('TexCoord').outputs['Object']; src = ob if box else g.new('UVMap', {'uv_map': 'UVMap'}).outputs[0]; mp = g.new('Mapping'); g.set(mp, 'Vector', src); mp.inputs['Scale'].default_value = (1 / .30,) * 3; d, h = g.new('RGBToBW'), g.new('RGBToBW'); g.set(d, 0, photo(g, 'rough_linen', 'Diffuse', mp.outputs[0], False, .25 if box else None)); g.set(h, 0, photo(g, 'rough_linen', 'Displacement', mp.outputs[0], True, .25 if box else None)); n = g.new('TexNoise', Scale=34., Detail=6., Roughness=.62); g.set(n, 'Vector', ob); geo = g.new('NewGeometry'); pt = geo.outputs['Pointiness']; c = g.mix(g.ramp(d.outputs[0], .12, .75), (*[x * .62 for x in base], 1), (*[x * 1.28 for x in base], 1)); c = g.mix(g.m('MULTIPLY', g.ramp(g.m('ADD', pt, g.m('MULTIPLY', g.m('SUBTRACT', n.outputs[0], .5), .06)), .505, .57), .55), c, (*[min(1, x * 1.8 + .015) for x in base], 1)); c = g.mix(g.m('MULTIPLY', g.ramp(pt, .49, .43), .6), c, (*[x * .30 for x in base], 1)); low = g.attr('low').outputs['Fac']; mm, thin, mc, mh, wetm = mud_layer(g, ob, low); H = g.m('MULTIPLY', h.outputs[0], .00055)
    if extra: c, H = extra(g, c, H, n)
    c = g.mix(g.m('MULTIPLY', thin, .55), c, mc); c = g.mix(mm, c, mc); bp = g.new('Bump', Strength=1., Distance=1., Height=g.m('ADD', g.m('MULTIPLY', H, g.m('SUBTRACT', 1., g.m('MULTIPLY', mm, .7))), mh)); p = g.new('BsdfPrincipled'); g.set(p, 'Base Color', c); g.set(p, 'Roughness', .88); g.set(p, 'Specular IOR Level', .28); g.set(p, 'Sheen Weight', .08 + wool_); g.set(p, 'Normal', bp.outputs[0]); t.links.new(p.outputs[0], out.inputs[0]); return m


def wrap_cloth(name, base): return _weave(name, base, box=True, wool_=.12)
def pocket_cloth(name, base): return _weave(name, base, box=True)


def cap_cloth(name, base, rows=None):
    def extra(g, c, H, n):
        q = g.new('SeparateXYZ'); g.set(q, 0, g.new('UVMap', {'uv_map': 'UVMap'}).outputs[0]); sd = g.attr('seam').outputs['Fac']; dash = g.ramp(g.m('SINE', g.m('MULTIPLY', q.outputs[0], 2 * math.pi / .0031)), -.6, -.2); st = g.m('MULTIPLY', g.ramp(g.m('ABSOLUTE', g.m('SUBTRACT', sd, .0045)), .0006, .0001), 1.); ridge = g.ramp(sd, .0058, .0050); H = g.m('ADD', H, g.m('ADD', g.m('MULTIPLY', ridge, .0006), g.m('ADD', g.m('MULTIPLY', st, -.0003), g.m('MULTIPLY', g.ramp(sd, .0012, .0), -.0007))))
        if rows: r = g.m('ABSOLUTE', g.m('SUBTRACT', g.m('FRACT', g.m('DIVIDE', q.outputs[1], rows)), .5)); a = g.ramp(r, .07, .02); H = g.m('SUBTRACT', H, g.m('MULTIPLY', a, .0005)); c = g.mix(g.m('MULTIPLY', g.m('MULTIPLY', a, dash), .5), c, (*[min(1, x * 1.8) for x in base], 1))
        sw = g.m('MULTIPLY', g.attr('sweat').outputs['Fac'], g.ramp(g.m('ADD', n.outputs[0], g.m('MULTIPLY', g.attr('sweat').outputs['Fac'], .25)), .42, .66)); c = g.mix(g.m('MULTIPLY', sw, .62), c, (*[x * .34 for x in base], 1))
        return g.mix(g.m('MULTIPLY', st, .45), c, (*[min(1, x * 1.5) for x in base], 1)), H
    return _weave(name, tuple(x * .96 for x in base), extra=extra)


def pair_of(npz, place, cap=R0 + '/work/uni2/cap3.npz', who=('south', 'north'), fine=1):
    P = json.load(open(R0 + '/paths.json')); p = body.Person(P['body'], P['h2b'], P['actors'] + '/son/base.npz'); d = np.load(npz); gr = uniform2.Ground(p, d); L = [Soldier(p, k, d, place, gr, cap, fine) for k in who]; len(L) == 2 and weep(*L); return L, gr


def weep(south, north):
    """Where the tears have fallen: dark wet spots on the shoulder under his face."""
    if getattr(north, 'nose', None) is None: return
    o = bpy.data.objects['south_jacket']; n = len(o.data.vertices); X = np.empty(n * 3, np.float32); o.data.vertices.foreach_get('co', X); X = X.reshape(-1, 3).astype(float); c = Z(np.asarray(north.nose, float)[None])[0]; w = np.zeros(n)
    for dx, dy, r in ((0, 0, .0125), (.021, -.009, .0065), (-.015, .014, .0050), (.007, .027, .0042), (-.027, -.006, .0058), (.031, .015, .0036), (-.006, -.024, .0045), (.013, .012, .0080)):
        d = np.hypot(X[:, 0] - c[0] - dx, X[:, 1] - c[1] - dy); k = np.nonzero((d < .006) & (X[:, 2] < c[2] - .004))[0]
        if len(k): p_ = X[k[np.argmax(X[k, 2])]]; w = np.maximum(w, np.exp(-(np.linalg.norm(X - p_, axis=1) / r) ** 2))
    set_attr(o, 'tearw', w); print('tears on the shoulder', int((w > .4).sum()), 'points,', 'drop height above it mm', round(float((c[2] - X[np.argmax(w), 2]) * 1000), 1), flush=True)


if __name__ == '__main__':
    # python soldiers2.py -- fine.npz out.jpg size spp cx,cy,cz dist lens az,el[,light az] ...
    import cv2, stage as T
    a = sys.argv[sys.argv.index('--') + 1:]; sc = T.fresh(); L, gr = pair_of(a[0], Matrix.Identity(4), fine=int(os.environ.get('FINE', 1))); n = 160; g = np.linspace(-1.6, 1.6, n); X, Y = np.meshgrid(g, g); H = gr(X, -Y) - .004; i = np.arange(n * n).reshape(n, n); f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4); mesh_obj('floor', np.stack([X, Y, H], -1).reshape(-1, 3), f, manview.plain('floor', (.13, .10, .075), .9)); w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; env = nt.nodes.new('ShaderNodeTexEnvironment'); hd = os.environ.get('HDR', R0 + '/assets/polyhaven/hdris'); hs = sorted(q for q in os.listdir(hd) if os.environ.get('SKY', 'kloofendal_overcast') in q); env.image = bpy.data.images.load(hd + '/' + hs[0]); nt.links.new(env.outputs[0], nt.nodes['Background'].inputs[0]); nt.nodes['Background'].inputs[1].default_value = float(os.environ.get('SKYE', .7)); l = bpy.data.lights.new('s', 'SUN'); l.energy = float(os.environ.get('SUN', 3.)); l.angle = .02; l.color = (1, .80, .58); lo = bpy.data.objects.new('s', l); sc.collection.objects.link(lo); cam = bpy.data.cameras.new('c'); cam.lens = float(a[6]); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; sc.render.engine = 'CYCLES'; sc.cycles.samples = int(a[3]); sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; sc.render.resolution_x = sc.render.resolution_y = int(a[2]); sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', 3)); sc.view_settings.view_transform = 'AgX'; I = []; c = Vector(Z(np.array(list(map(float, a[4].split(','))))))
    for k in a[7:]:
        v = list(map(float, k.split(','))); e, z = math.radians(v[1]), math.radians(v[0]); d = Vector((math.cos(z) * math.cos(e), math.sin(z) * math.cos(e), math.sin(e))); lz = math.radians(v[2] if len(v) > 2 else v[0] + 65); ld = Vector((math.cos(lz) * .85, math.sin(lz) * .85, .53)); lo.matrix_world = ld.to_track_quat('Z', 'Y').to_matrix().to_4x4(); co.matrix_world = Matrix.Translation(c + d * float(a[5])) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); sc.render.filepath = R0 + '/work/sv2_' + os.path.basename(a[1])[:-4] + '.png'; bpy.ops.render.render(write_still=True); I.append(cv2.imread(R0 + '/work/sv2_' + os.path.basename(a[1])[:-4] + '.png'))
    cv2.imwrite(a[1], np.hstack(I), [1, 93])
