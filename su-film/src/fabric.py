"""Fabric tiles (height + shade) drawn from yarn geometry, and Blender materials for them. Tile sizes in millimetres."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.dirname(__file__))


def knit(path, res=1024, nx=6, ny=8, seed=2):
    """Stockinette: rows of V stitches with plied yarn. One tile is nx by ny stitches."""
    if os.path.exists(path): return
    rng = np.random.default_rng(seed); y, x = np.mgrid[0:res, 0:res].astype(np.float32); x = (x + .5) / res * nx; y = (y + .5) / res * ny; H = np.zeros((res, res), np.float32); A = np.zeros_like(H); jx, jy, jw = (rng.normal(0, s, (nx, ny, 2)) for s in (.022, .03, .05))
    for i in range(nx):
        for j in range(ny):
            for k, sg in enumerate((-1, 1)):
                cx, cy = i + .5 + sg * .235 + jx[i, j, k], j + .5 + jy[i, j, k]; dx = (x - cx + nx / 2) % nx - nx / 2; dy = (y - cy + ny / 2) % ny - ny / 2; t = np.radians(25) * sg; asp = .82; u = (dx * asp * np.cos(t) + dy * np.sin(t) * -1); v = (dx * asp * np.sin(t) + dy * np.cos(t)); L, w = .92, .215 * (1 + jw[i, j, k]); r = np.abs(u + .05 * sg * np.cos(v / L * 2.4)) / w; e = np.clip(1 - (v / L) ** 2, 0, 1); prof = np.sqrt(np.clip(1 - r ** 2, 0, 1)) * e ** .45; ply = .5 + .5 * np.cos((v * 8.5 + u * 9 * sg) * 2 * np.pi * .55); fib = .5 + .5 * np.cos((v * 3.2 - u * 30 * sg) * 2 * np.pi); h = prof * (.80 + .13 * ply + .05 * fib) + .10 * (v / L) * prof; m = h > H; H = np.where(m, h, H); A = np.where(m, .75 + .25 * ply, A)
    H = cv2.GaussianBlur(np.tile(H, (3, 3)), (0, 0), res / 700)[res:2 * res, res:2 * res]; cv2.imwrite(path, np.dstack([np.clip(A, 0, 1), np.clip(cv2.GaussianBlur(np.tile(H, (3, 3)), (0, 0), res / 90)[res:2 * res, res:2 * res], 0, 1), np.clip(H, 0, 1)])[..., ::-1] * 65535 .astype(np.uint16) if False else (np.dstack([np.clip(H, 0, 1), np.clip(cv2.GaussianBlur(np.tile(H, (3, 3)), (0, 0), res / 90)[res:2 * res, res:2 * res], 0, 1), np.clip(A, 0, 1)]) * 65535).astype(np.uint16))


def material(name, tile, size, col, depth, rough=.85, sheen=.35, melange=.10, sss=.0):
    """size: tile size in mm (x, y). depth: relief in metres. UVs of the garment are millimetres of cloth."""
    from actor import nodes, G
    m, t, out = nodes(name); g = G(t); tc = g.new('TexCoord'); sc = g.new('Mapping', {'vector_type': 'POINT'}); g.set(sc, 'Vector', tc.outputs['UV']); g.set(sc, 'Scale', (1 / size[0], 1 / size[1], 1)); im = g.img(tile, True, 'Cubic', 'REPEAT', sc.outputs[0]); sp = g.new('SeparateColor'); g.set(sp, 0, im.outputs[0]); ply, soft, H = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    n1 = g.new('TexNoise', Scale=.055, Detail=3.); g.set(n1, 'Vector', tc.outputs['UV']); n2 = g.new('TexNoise', Scale=1.4, Detail=2.); g.set(n2, 'Vector', tc.outputs['UV']); c = tuple(col); dark = tuple(x * .30 for x in c)
    base = g.mix(g.ramp(H, .05, .75), (*dark, 1), (*c, 1)); base = g.mix(g.m('MULTIPLY', g.ramp(n2.outputs[0], .35, .75), melange), base, (*[min(1, x * 1.9) for x in c], 1)); base = g.mix(g.ramp(n1.outputs[0], .3, .7, 0, .16), base, (*[x * .72 for x in c], 1)); bp = g.new('Bump', Strength=1., Distance=1., Height=g.m('MULTIPLY', H, depth))
    b = g.new('BsdfPrincipled'); [g.set(b, k, v) for k, v in (('Base Color', base), ('Roughness', rough), ('Sheen Weight', sheen), ('Sheen Roughness', .45), ('Specular IOR Level', .25), ('Normal', bp.outputs[0]))]
    if sss: g.set(b, 'Subsurface Weight', 1.); g.set(b, 'Subsurface Radius', (1, .8, .6)); g.set(b, 'Subsurface Scale', sss)
    t.links.new(b.outputs[0], out.inputs[0]); return m
