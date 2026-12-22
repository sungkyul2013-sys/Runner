"""Paints the building skin: every layer is a real height field (metres) with materials, from which normal, occlusion and albedo follow.
usage: facades.py PH_DIR OUT_DIR   -> fa.webp (rgb albedo) fg.webp (glass mask) fn.webp (nx, ny, ao) fh.webp (height)  as vertical strips"""
import sys, os, numpy as np, cv2, json
PH, OUT = sys.argv[1], sys.argv[2]; S = 1024; Z = 512; rng = np.random.default_rng(11)
def tex(n, size_m, W, H, seed=0):
    f = [q for q in os.listdir(f'{PH}/{n}') if q.startswith('d.')][0]; a = cv2.cvtColor(cv2.imread(f'{PH}/{n}/{f}'), cv2.COLOR_BGR2RGB).astype(np.float32)/255; a = a**2.2
    # repeat count that keeps the layer tileable
    nx, ny = max(1, round(W/size_m)), max(1, round(H/size_m)); a = cv2.resize(a, (S//nx, S//ny), interpolation=cv2.INTER_AREA); a = np.tile(a, (ny+1, nx+1, 1))[:S, :S]; return a/a.mean((0, 1), keepdims=True)
class F:
    def __init__(s, W, H, col, t=None, ts=2., k=.6): s.W, s.H = W, H; s.h = np.zeros((S, S), np.float32); s.a = np.ones((S, S, 3), np.float32)*np.array(col, np.float32); s.g = np.zeros((S, S), np.float32); s.t = np.ones((S, S, 3), np.float32) if t is None else 1+(tex(t, ts, W, H)-1)*k; s.dirt = np.zeros((S, S), np.float32)
    def px(s, x, y): return int(round(x/s.W*S)), int(round((1-y/s.H)*S))
    def box(s, x0, y0, x1, y1, h=None, col=None, dh=None, glass=None, fn=None, rnd=0.):
        X0, Y1 = s.px(x0, y0); X1, Y0 = s.px(x1, y1)
        for ox in (-S, 0, S):
            a, b = max(0, X0+ox), min(S, X1+ox); c, d = max(0, Y0), min(S, Y1)
            if b <= a or d <= c: continue
            r = (slice(c, d), slice(a, b))
            if h is not None: s.h[r] = h
            if dh is not None: s.h[r] += dh
            if col is not None: s.a[r] = np.array(col, np.float32)*(1+rnd*(rng.random()-.5)); s.t[r] = 1+(s.t[r]-1)*.35
            if glass is not None: s.g[r] = glass
            if fn: yy, xx = np.mgrid[c:d, a:b]; fn(s, r, (xx-X0-ox)/max(1, X1-X0), (yy-Y0)/max(1, Y1-Y0))
    def window(s, x0, y0, x1, y1, depth=.12, frame=.055, mull=(1,), rail=(), fc=(.5, .5, .51), sill=True, blind=None, curt=.35):
        s.box(x0-.05, y0-.05, x1+.05, y1+.05, h=.03, col=np.array(fc)*.8); s.box(x0, y0, x1, y1, h=-depth, col=(.035, .045, .05), glass=1.)
        def fr(a, b, c, d, hh=-depth+.05): s.box(a, b, c, d, h=hh, col=fc, glass=0.)
        fr(x0, y0, x0+frame, y1); fr(x1-frame, y0, x1, y1); fr(x0, y0, x1, y0+frame); fr(x0, y1-frame, x1, y1)
        for q in mull:
            for i in range(1, q+1): c = x0+(x1-x0)*i/(q+1); fr(c-frame*.45, y0, c+frame*.45, y1, -depth+.04)
        for q in rail: c = y0+(y1-y0)*q; fr(x0, c-frame*.45, x1, c+frame*.45, -depth+.04)
        if sill: s.box(x0-.09, y0-.12, x1+.09, y0-.03, h=.09, col=(.52, .52, .5)); s.stain(x0, x1, y0-.1)
    def stain(s, x0, x1, y, L=1.3, k=.3):
        X0, Y = s.px(x0, y); X1 = s.px(x1, y)[0]; n = int(L/s.H*S); 
        for ox in (-S, 0, S):
            a, b = max(0, X0+ox), min(S, X1+ox)
            if b > a:
                w = np.repeat(rng.random((1, max(1, (b-a)//5+1))), 5, 1)[:, :b-a]**2; w = cv2.GaussianBlur(w.astype(np.float32), (0, 0), 1.2); yy = np.arange(min(n, S-Y))[:, None]/n; s.dirt[Y:Y+n, a:b] = np.maximum(s.dirt[Y:Y+n, a:b], (1-yy)**1.4*w*k) if len(yy) else 0
    def done(s, scale):
        h = s.h; hw = np.pad(h, 96, mode='wrap'); px = s.W/S; ao = np.ones_like(hw)
        for sg, k in ((2.5, .55), (7, .75), (20, .9), (48, .8)): b = cv2.GaussianBlur(hw, (0, 0), sg); ao *= 1-np.clip((b-hw)/(sg*px*2.2), 0, 1)*k
        hb = cv2.GaussianBlur(hw, (0, 0), 1.0); gx = (np.roll(hb, -1, 1)-np.roll(hb, 1, 1))/(2*px); gy = (np.roll(hb, 1, 0)-np.roll(hb, -1, 0))/(2*s.H/S)   # y up
        c = lambda q: q[96:-96, 96:-96]; gx, gy, ao = c(gx), c(gy), c(ao); l = s.t.mean(2); tb = cv2.GaussianBlur(l, (0, 0), .8); gx = gx*.6+(np.roll(tb, -1, 1)-np.roll(tb, 1, 1))*.35*(1-s.g); gy = gy*.6+(np.roll(tb, 1, 0)-np.roll(tb, -1, 0))*.35*(1-s.g)
        gx, gy = np.clip(gx, -2.2, 2.2), np.clip(gy, -2.2, 2.2); q = 1/np.sqrt(1+gx*gx+gy*gy); n = np.stack([-gx*q, -gy*q], 2)
        al = s.a*s.t*(1-s.dirt[..., None]*np.array([.75, .82, .95])); s.guide = np.clip((np.clip(al, 0, 1)*(.4+.6*ao[..., None])*(.8+.5*np.clip(n[..., 1:2], -.6, .6)))**(1/2.2), 0, 1); f = lambda q: cv2.resize(q.astype(np.float32), (Z, Z), interpolation=cv2.INTER_AREA)
        return np.clip(f(al), 0, 1), f(s.g), f(n)*.5+.5, f(ao), np.clip(f(h)/scale*.5+.5, 0, 1)
L = []; META = []; GD = os.environ.get('GUIDES')
def add(name, f, bay, nb, nf, depth=1.4):
    L.append(f.done(depth))
    if GD: os.makedirs(GD, exist_ok=True); cv2.imwrite(f'{GD}/{name}.png', cv2.cvtColor((f.guide*255).astype(np.uint8), cv2.COLOR_RGB2BGR)); np.savez_compressed(f'{GD}/{name}.npz', h=f.h.astype(np.float16), g=f.g.astype(np.float16))
    META.append(dict(name=name, bay=bay, nb=nb, nf=nf, depth=depth)); print(name, end=' ', flush=True)
FH = 3.15
def ac(f, x, y): f.box(x, y, x+.8, y+.6, h=.5, col=(.62, .62, .58)); f.box(x+.08, y+.06, x+.55, y+.54, h=.47, col=(.2, .2, .2)); [f.box(x+.08, y+.06+i*.06, x+.55, y+.085+i*.06, h=.5, col=(.55, .55, .52)) for i in range(8)]
def pipe(f, x, c=(.5, .5, .48)): f.box(x-.05, 0, x+.05, f.H, h=.12, col=c); [f.box(x-.08, y, x+.08, y+.06, h=.14, col=np.array(c)*.8) for y in np.arange(.4, f.H, 1.6)]
# 0 house siding
def house(base, t, ts, frames, seed, brick=False):
    global rng; rng = np.random.default_rng(seed); B = 2.7; f = F(4*B, 4*FH, base, t, ts, .8)
    for j in range(4):
        f.box(0, j*FH-.04, 4*B, j*FH+.08, dh=.02, col=np.array(base)*.82)
        for i in range(4):
            x, y = i*B, j*FH; u = rng.random()
            if u < .30: f.window(x+.45, y+.25, x+2.25, y+2.25, mull=(1,), fc=frames)                     # sliding door
            elif u < .62: f.window(x+.6, y+1.0, x+2.1, y+2.2, mull=(1,), fc=frames)
            elif u < .8: f.window(x+.9, y+1.25, x+1.55, y+2.2, mull=(), rail=(.5,), fc=frames)
            elif u < .9: f.window(x+.35, y+1.5, x+1.0, y+2.2, mull=(), fc=frames); ac(f, x+1.5, y+.25)
            if u < .62 and rng.random() < .35: f.box(x+.35, y+2.32, x+2.35, y+2.42, h=.55, col=(.28, .28, .29))      # canopy
            if rng.random() < .3: f.box(x+.12, y+1.9, x+.32, y+2.1, h=.12, col=(.6, .6, .58))
        if rng.random() < .8: f.box(0, j*FH, .001, j*FH, h=0)
    pipe(f, 3.98*B); return f, B
f, B = house((.62, .57, .48), 'exterior_wall_cladding_03', 2., (.55, .55, .55), 3); add('house_siding', f, B, 4, 4)
f, B = house((.66, .64, .6), 'painted_plaster_wall', 3., (.16, .15, .14), 8); add('house_plaster', f, B, 4, 4)
# 2 modern flat house / small block
rng = np.random.default_rng(5); B = 3.0; f = F(4*B, 4*FH, (.5, .5, .5), 'white_plaster_02', 4., .9)
for j in range(4):
    for i in range(4):
        x, y = i*B, j*FH; u = rng.random()
        if u < .4: f.window(x+.5, y+.12, x+2.5, y+2.45, mull=(1,), fc=(.09, .09, .1)); f.box(x+.3, y-.02, x+2.7, y+.1, h=.9, col=(.35, .35, .35)); [f.box(x+.3+k*.12, y+.1, x+.33+k*.12, y+1.1, h=.88, col=(.13, .13, .14), glass=0) for k in range(20)]; f.box(x+.3, y+1.08, x+2.7, y+1.14, h=.9, col=(.13, .13, .14), glass=0)
        elif u < .75: f.window(x+.3, y+1.3, x+2.7, y+2.1, mull=(2,), fc=(.09, .09, .1))
        else: f.window(x+1.1, y+.8, x+1.7, y+2.5, mull=(), fc=(.09, .09, .1)); [f.box(x+.1+k*.14, y+.05, x+.2+k*.14, y+3.0, dh=.05, col=(.3, .19, .11)) for k in range(6)]
pipe(f, .08); add('house_modern', f, B, 4, 4)
# 3 korean brick villa
rng = np.random.default_rng(6); B = 2.9; f = F(4*B, 4*FH, (.36, .15, .10), 'brick_wall_006', 1.6, 1.)
for j in range(4):
    f.box(0, j*FH-.12, 4*B, j*FH+.12, h=.05, col=(.55, .52, .47))
    for i in range(4):
        x, y = i*B, j*FH; u = rng.random()
        if u < .5: f.window(x+.35, y+.9, x+2.45, y+2.3, mull=(1,), fc=(.7, .7, .7)); [f.box(x+.35+k*.15, y+.9, x+.375+k*.15, y+1.6, h=.1, col=(.5, .5, .5), glass=0) for k in range(14)]
        elif u < .8: f.window(x+.7, y+1.1, x+1.9, y+2.2, mull=(1,), fc=(.7, .7, .7))
        else: f.window(x+.5, y+1.4, x+1.1, y+2.1, mull=(), fc=(.7, .7, .7)); ac(f, x+1.5, y+.5)
pipe(f, .1, (.65, .65, .62)); add('villa_brick', f, B, 4, 4)
# 4 mansion balconies (front)
def mansion(seed, base, t, ts, railc, glassrail):
    global rng; rng = np.random.default_rng(seed); B = 3.0; f = F(4*B, 4*FH, base, t, ts, .8)
    for j in range(4):
        y = j*FH; f.box(0, y-.02, 4*B, y+FH, h=-1.1, col=np.array(base)*.8)                                # recessed balcony space
        for i in range(4):
            x = i*B; f.window(x+.35, y+.1, x+2.65, y+2.25, depth=1.22, mull=(1 if rng.random() < .5 else 3,), fc=(.42, .42, .42), sill=False); f.box(x-.09, y, x+.09, y+FH, h=.02, col=np.array(base)*1.02)
            if rng.random() < .6: f.box(x+.25, y+.12, x+1.05, y+.72, h=-.62, col=(.6, .6, .57)); f.box(x+.33, y+.18, x+.8, y+.66, h=-.66, col=(.15, .15, .15))
            if rng.random() < .3: f.box(x+1.4, y+.9, x+2.4, y+2.0, h=-.5, col=rng.random(3)*.45+.25)            # laundry
        f.box(0, y-.24, 4*B, y+.1, h=.12, col=np.array(base)*.95); f.stain(0, 4*B, y-.2, 1., .35)
        if glassrail: f.box(0, y+.1, 4*B, y+1.15, h=.06, col=railc); [f.box(k*.75-.02, y+.1, k*.75+.02, y+1.15, h=.1, col=(.6, .6, .6)) for k in range(17)]; f.box(0, y+1.12, 4*B, y+1.2, h=.14, col=(.62, .62, .62))
        else: [f.box(k*.125, y+.1, k*.125+.035, y+1.12, h=.06, col=railc, glass=0) for k in range(int(4*B/.125))]; f.box(0, y+1.1, 4*B, y+1.18, h=.1, col=railc, glass=0)
    return f, B
f, B = mansion(21, (.56, .5, .43), 'rounded_square_tiled_wall', 1.4, (.36, .42, .42), True); add('mansion_glass', f, B, 4, 4)
f, B = mansion(22, (.6, .6, .57), 'concrete_wall_008', 3.2, (.12, .12, .13), False); add('mansion_rail', f, B, 4, 4)
# 6 korean apartment slab
rng = np.random.default_rng(31); B = 3.6; f = F(4*B, 4*FH, (.66, .65, .62), 'white_plaster_02', 5., .8)
for j in range(4):
    for i in range(4):
        x, y = i*B, j*FH; f.box(x+.12, y+.1, x+B-.12, y+2.75, h=-.1, col=(.5, .5, .48)); f.window(x+.2, y+.95, x+B-.2, y+2.65, depth=.18, mull=(3,), fc=(.72, .73, .74), sill=False); f.box(x+.2, y+.15, x+B-.2, y+.9, h=.03, col=(.62, .61, .58)); f.box(x+.2, y+.9, x+B-.2, y+.97, h=.08, col=(.7, .7, .7)); f.box(x-.07, y, x+.07, y+FH, h=.1, col=(.6, .59, .56))
        if rng.random() < .5: f.box(x+.5, y+.2, x+1.35, y+.85, h=.35, col=(.66, .66, .63)); f.box(x+.6, y+.26, x+1.05, y+.8, h=.32, col=(.2, .2, .2))
    f.box(0, j*FH-.1, 4*B, j*FH+.08, h=.06, col=(.58, .57, .54)); f.stain(0, 4*B, j*FH-.1, 1.2, .25)
add('apartment_kr', f, B, 4, 4)
# 7 punched concrete office
rng = np.random.default_rng(41); B = 3.2; f = F(4*B, 4*3.6, (.47, .45, .42), 'concrete_wall_008', 3.2, 1.)
for j in range(4):
    y = j*3.6; f.box(0, y-.05, 4*B, y+.05, h=-.03, col=(.33, .32, .3))
    for i in range(4): x = i*B; f.box(x-.02, 0, x+.02, f.H, h=-.03, col=(.33, .32, .3)); f.window(x+.45, y+.95, x+2.75, y+2.75, depth=.28, mull=(1,), rail=(.28,), fc=(.22, .21, .2))
add('office_punched', f, B, 4, 4)
# 8 ribbon windows with tile bands
rng = np.random.default_rng(42); B = 3.0; f = F(4*B, 4*3.6, (.58, .53, .45), 'square_tiled_wall', 1.2, .45)
for j in range(4):
    y = j*3.6; f.window(-.1, y+1.0, 4*B+.1, y+2.75, depth=.2, mull=(), fc=(.3, .3, .31), sill=False)
    for i in range(8): x = i*1.5; f.box(x-.035, y+1.0, x+.035, y+2.75, h=-.1, col=(.33, .33, .34), glass=0)
    f.box(0, y+.94, 4*B, y+1.02, h=.07, col=(.4, .4, .4)); f.box(0, y+2.74, 4*B, y+2.82, h=.05, col=(.4, .4, .4)); f.stain(0, 4*B, y+.95, .9, .3)
add('office_ribbon', f, B, 4, 4)
# 9 curtain wall, 10 fins, 11 dark tower
def curtain(seed, B, H, mc, span, fins=0., tint=(.03, .045, .055)):
    global rng; rng = np.random.default_rng(seed); f = F(4*B, 4*H, tint, None); f.g[:] = 1; f.h[:] = -.06
    for j in range(4):
        y = j*H; f.box(0, y, 4*B, y+span, h=-.06, col=np.array(tint)*2.2+.02, glass=.8); f.box(0, y-.05, 4*B, y+.05, h=0., col=mc, glass=0); f.box(0, y+span-.03, 4*B, y+span+.03, h=-.01, col=mc, glass=0)
    for i in range(8): x = i*B/2; w = .035; f.box(x-w, 0, x+w, 4*H, h=.03 if i % 2 == 0 else 0, col=mc, glass=0)
    if fins: [f.box(i*B/2-.03, 0, i*B/2+.03, 4*H, h=fins, col=np.array(mc)*1.25, glass=0) for i in range(8)]
    return f
add('curtain_blue', curtain(51, 3., 4.0, (.42, .44, .46), 1.0), 3., 4, 4); add('curtain_fins', curtain(52, 2.4, 4.0, (.62, .6, .56), .8, .38, (.04, .045, .045)), 2.4, 4, 4); add('tower_dark', curtain(53, 3.2, 4.2, (.08, .08, .09), .5, 0., (.018, .022, .026)), 3.2, 4, 4)
# 12 / 13 shop fronts: four rows of four different bays, 14 lobby
from PIL import Image, ImageDraw, ImageFont
FT = os.environ.get('FONTS', ''); FN = {}
def font(k):
    if k not in FN: d = f'{FT}/{k}'; FN[k] = [os.path.join(r, q) for r, _, fs in os.walk(d) for q in fs if q.endswith('.ttf')][0]
    return FN[k]
def words(f, x0, y0, x1, y1, t, fk, col, h=None, fill=.86):
    X0, Y1 = f.px(x0, y0); X1, Y0 = f.px(x1, y1); W, H = X1-X0, Y1-Y0; ft = ImageFont.truetype(font(fk), H*4); b = ft.getbbox(t); w, hh = b[2]-b[0], b[3]-b[1]; im = Image.new('L', (w, hh)); ImageDraw.Draw(im).text((-b[0], -b[1]), t, 255, font=ft); k = min(W*fill/w, H*fill/hh); w2, h2 = max(1, int(w*k)), max(1, int(hh*k)); m = np.asarray(im.resize((w2, h2), Image.LANCZOS), np.float32)/255; ox, oy = X0+(W-w2)//2, Y0+(H-h2)//2; r = (slice(oy, oy+h2), slice(ox, ox+w2)); m = m[:f.a[r].shape[0], :f.a[r].shape[1]]; f.a[r] = f.a[r]*(1-m[..., None])+np.array(col, np.float32)*m[..., None]
    if h is not None: f.h[r] = np.maximum(f.h[r], h*m)
def shops(seed, rows, names=None, fonts=()):
    global rng; rng = np.random.default_rng(seed); B, H = 4., 3.6; f = F(4*B, 4*H, (.34, .33, .32), 'concrete_wall_008', 3., .8); pal = [(.62, .05, .04), (.03, .16, .42), (.02, .3, .16), (.75, .42, .03), (.7, .69, .66), (.05, .05, .06), (.45, .06, .2), (.05, .33, .36)]
    for j in range(4):
        y = j*H
        for i in range(4):
            x = i*B; c = np.array(pal[rng.integers(len(pal))]); k = rows[j][i]; f.box(x+.02, y, x+B-.02, y+H, h=0., col=(.42, .41, .39) if rng.random() < .5 else (.2, .2, .2)); f.box(x+.12, y+2.62, x+B-.12, y+3.42, h=.32, col=c)
            # sign glyph bars (no real words)
            gx = x+.45; lc = (.92, .92, .9) if c.sum() < 1.4 else (.08, .08, .08)
            if names: words(f, x+.2, y+2.7, x+B-.2, y+3.36, names[j*4+i], fonts[(j*4+i) % len(fonts)], lc, .34); gx = 1e9
            while gx < x+B-.6:
                w = .22+rng.random()*.3
                for _ in range(4): a = rng.random()*w*.6; b = rng.random()*.34; f.box(gx+a, y+2.82+b, gx+a+.05+rng.random()*w*.5, y+2.87+b, h=.34, col=lc)
                f.box(gx, y+2.8, gx+.05, y+3.24, h=.34, col=lc); gx += w+.14
            if k == 'g': f.window(x+.25, y+.12, x+B-.25, y+2.5, depth=.25, mull=(3,), rail=(.86,), fc=(.16, .16, .17) if rng.random() < .6 else (.6, .6, .6), sill=False)
            elif k == 's': # shutter
                f.box(x+.25, y+.05, x+B-.25, y+2.5, h=-.15, col=(.45, .47, .48)); [f.box(x+.25, y+.05+q*.1, x+B-.25, y+.09+q*.1, h=-.11, col=(.52, .54, .55)) for q in range(24)]
            elif k == 'n': # noren restaurant
                f.box(x+.25, y+.05, x+B-.25, y+2.5, h=-.12, col=(.23, .13, .07)); f.window(x+.4, y+.7, x+1.9, y+2.2, depth=.16, mull=(3,), rail=(.33, .66), fc=(.2, .11, .06), sill=False); f.window(x+2.1, y+.08, x+3.6, y+2.3, depth=.18, mull=(1,), rail=(.4,), fc=(.2, .11, .06), sill=False); [f.box(x+2.1+q*.38, y+1.7, x+2.45+q*.38, y+2.35, h=.1, col=c*.8, glass=0) for q in range(4)]; [f.box(x+.5+q*.5, y+2.3, x+.72+q*.5, y+2.58, h=.4, col=(.75, .2, .08)) for q in range(3)]
            else: # convenience store: big glass, bright band
                f.window(x+.05, y+.1, x+B-.05, y+2.55, depth=.1, mull=(1,), fc=(.62, .62, .62), sill=False); f.box(x+.1, y+.1, x+B-.1, y+.75, h=-.06, col=(.6, .6, .58), glass=.4)
        f.box(0, y-.03, 4*B, y+.12, h=.04, col=(.3, .3, .3))
    return f
JB = ['ベーカリーこむぎ', 'くすり みどり堂', 'クリーニング白鳥', '本と文具 ひまわり', 'みなと歯科', 'カフェ 灯台', '花 はなまる', 'めがね工房', '不動産 さくら', 'まるいち商店', 'カメラ銀星堂', '美容室 ルミエ', '自転車 かぜ', '質 やまぶき', 'コインランドリー', '保険相談あおぞら']
JC = ['らーめん一番星', '居酒屋 とり政', '焼肉 炎', 'そば やまぼうし', '寿司 海人', 'カレー黄金', 'BAR 月光', 'お好み焼き まる', '天ぷら 花火', 'おでん 灯', '餃子の龍門', 'うどん白波', 'ビストロ 猫', '立ち呑み 風', '定食 ひので', 'カラオケ銀河']
KA = ['달빛 옛날통닭', '한마음 약국', '별빛 커피', '바다 횟집', '우리 세탁소', '소문난 국밥', '행복 부동산', '엄마손 분식', '24시 편의점', '헤어살롱 봄', '서울 정육점', '은하수 노래방', '새벽 베이커리', '튼튼 치과', '만두 명가', '철물 건재']
JF, KF = ['dela-gothic-one', 'noto-sans-jp', 'rocknroll-one', 'noto-serif-jp', 'potta-one', 'yuji-syuku'], ['black-han-sans', 'do-hyeon', 'jua', 'noto-sans-kr', 'gugi']
add('shops_a', shops(61, ['gcng', 'gsgg', 'ccgn', 'ngcg']), 4., 4, 4); add('shops_b', shops(62, ['ggsg', 'gsgg', 'gggs', 'gggg'], JB, JF), 4., 4, 4)
rng = np.random.default_rng(63); B, H = 4., 4.; f = F(4*B, 4*H, (.3, .29, .28), 'granite_tile_04', 1.6, 1.)
for j in range(4):
    for i in range(4):
        x, y = i*B, j*H
        if (i+j) % 3 == 0: f.window(x+.2, y+.05, x+B-.2, y+3.1, depth=.6, mull=(1,), rail=(.75,), fc=(.5, .48, .44), sill=False); f.box(x+.1, y+3.15, x+B-.1, y+3.35, h=1.1, col=(.4, .39, .37))
        else: f.window(x+.35, y+.6, x+B-.35, y+3.1, depth=.3, mull=(2,), fc=(.14, .14, .15), sill=False)
add('lobby', f, B, 4, 4)
# 15 warehouse
rng = np.random.default_rng(71); B, H = 5., 5.; f = F(4*B, 4*H, (.42, .46, .5), 'corrugated_iron_02', 2.4, .9); xx = np.arange(S)/S*4*B; f.h += (.03*np.sign(np.sin(xx/.25*np.pi*2)))[None].astype(np.float32)
for j in range(4):
    for i in range(4):
        x, y = i*B, j*H; u = rng.random()
        if j == 0 and u < .55: f.box(x+.6, y, x+4.4, y+4.1, h=-.2, col=(.3, .31, .33)); [f.box(x+.6, y+q*.2, x+4.4, y+q*.2+.05, h=-.15, col=(.38, .39, .41)) for q in range(21)]
        elif u < .6: f.window(x+.8, y+2.6, x+4.2, y+3.7, mull=(3,), fc=(.4, .4, .4), sill=False)
        f.box(x-.06, y, x+.06, y+H, h=.08, col=(.35, .38, .4))
add('warehouse', f, B, 4, 4)
# 16 school / public
rng = np.random.default_rng(81); B, H = 4.2, 3.7; f = F(4*B, 4*H, (.62, .59, .53), 'white_plaster_02', 5., 1.)
for j in range(4):
    for i in range(4): x, y = i*B, j*H; f.window(x+.3, y+.95, x+B-.3, y+3.0, depth=.22, mull=(3,), rail=(.68,), fc=(.62, .63, .63)); f.box(x-.2, y, x+.2, y+H, h=.22, col=(.55, .53, .48))
    f.box(0, j*H-.15, 4*B, j*H+.15, h=.28, col=(.57, .55, .5)); f.stain(0, 4*B, j*H-.12, 1.4, .4)
add('school', f, B, 4, 4)
# 17 blank side wall
rng = np.random.default_rng(91); B = 3.; f = F(4*B, 4*FH, (.55, .53, .49), 'concrete_wall_008', 3.2, 1.)
for j in range(4):
    f.box(0, j*FH-.015, 4*B, j*FH+.015, h=-.02, col=(.4, .39, .36))
    for i in range(4):
        u = rng.random(); x, y = i*B, j*FH
        if u < .28: f.window(x+1.0, y+1.2, x+1.7, y+2.2, mull=(), rail=(.5,), fc=(.45, .45, .45))
        elif u < .4: ac(f, x+1., y+1.2)
        elif u < .55: f.box(x+1.1, y+1.9, x+1.35, y+2.15, h=.12, col=(.6, .6, .58)); f.stain(x+1.05, x+1.4, y+1.9, 1.5, .5)
pipe(f, 2.95, (.55, .54, .5)); pipe(f, 3.2, (.55, .54, .5)); add('side_blank', f, B, 4, 4)
# 18 flat roof with machinery, 19 green membrane roof, 20 tiles, 21 metal seam   (metres, seen from above)
def roof(seed, col, t, n):
    global rng; rng = np.random.default_rng(seed); f = F(16., 16., col, t, 4., 1.); [f.box(0, q*4-.02, 16, q*4+.02, h=-.02, col=np.array(col)*.6) for q in range(4)]; [f.box(q*4-.02, 0, q*4+.02, 16, h=-.02, col=np.array(col)*.6) for q in range(4)]
    for _ in range(n):
        x, y = rng.random(2)*13+.8; u = rng.random()
        if u < .55: # condenser with fan
            for k in range(rng.integers(1, 4)):
                xx = x+k*1.15; f.box(xx, y, xx+1., y+1., h=1.0, col=(.6, .6, .57)); cv2.circle(f.h, f.px(xx+.5, y+.5), int(.38/16*S), .75, -1); X, Y = f.px(xx+.5, y+.5); cv2.circle(f.a, (X, Y), int(.38/16*S), (.12, .12, .12), -1); cv2.circle(f.a, (X, Y), int(.1/16*S), (.4, .4, .4), -1)
        elif u < .75: f.box(x, y, x+2.6, y+2.2, h=1.3, col=(.52, .5, .46)); f.box(x+.1, y+.1, x+2.5, y+2.1, h=1.36, col=(.6, .58, .54)) # stair hut
        elif u < .9: f.box(x, y, x+.18, y+5, h=.25, col=(.55, .55, .52)); f.box(x, y+5, x+3.5, y+5.18, h=.25, col=(.55, .55, .52))
        else: f.box(x, y, x+1.7, y+1.7, h=1.35, col=(.62, .64, .66)); f.box(x+.6, y+.6, x+1.1, y+1.1, h=1.4, col=(.4, .42, .44))
    return f
add('roof_grey', roof(101, (.36, .355, .34), 'concrete_floor_02', 13), 4., 4, 4); add('roof_green', roof(102, (.16, .26, .19), 'concrete_floor_02', 6), 4., 4, 4)
f = F(4., 4., (.2, .205, .215), 'grey_roof_tiles_02', 2., 1.); yy, xx = np.mgrid[0:S, 0:S]/S; row = np.floor(yy*16); f.h[:] = (.045*(yy*16 % 1)+.025*np.abs(np.sin((xx*16+(row % 2)*.5)*np.pi))).astype(np.float32); f.a *= (.75+.35*np.abs(np.sin((xx*16+(row % 2)*.5)*np.pi))[..., None]).astype(np.float32)*(1-.4*((yy*16 % 1) > .93)[..., None]); add('roof_tile', f, 1., 4, 4, .3)
f = F(4., 4., (.4, .4, .42), 'box_profile_metal_sheet', 3., .35); 
for q in range(9): f.box(q*4/9-.02, 0, q*4/9+.02, 4, h=.05, col=(.44, .44, .46))
add('roof_metal', f, 1., 4, 4, .3)
# ---- second set: more wall types, every floor line falls on a cell edge so floors can be shuffled
def cells(f, B, H, fn):
    for j in range(4):
        for i in range(4): fn(i*B, j*H, i, j)
# 22 brown tile mansion with solid parapets
rng = np.random.default_rng(121); B = 3.1; f = F(4*B, 4*FH, (.26, .16, .11), 'square_tiled_wall', 1.2, .5)
def c22(x, y, i, j):
    f.box(x, y+1.15, x+B, y+FH-.12, h=-1.1, col=(.3, .21, .15)); f.window(x+.35, y+.15, x+B-.35, y+2.3, depth=1.22, mull=(1 if rng.random() < .6 else 3,), fc=(.5, .5, .5), sill=False); f.box(x, y, x+B, y+1.15, h=.05, col=(.27, .165, .115)); f.box(x, y+1.1, x+B, y+1.18, h=.12, col=(.6, .58, .54)); f.box(x-.1, y, x+.1, y+FH, h=.08, col=(.25, .15, .1)); f.box(x, y-.12, x+B, y+.02, h=.1, col=(.55, .52, .47))
cells(f, B, FH, c22); add('mansion_brown', f, B, 4, 4)
# 23 aluminium panel office, 24 dark tile office with square windows, 25 pale curtain wall
rng = np.random.default_rng(122); B = 3.6; H = 3.8; f = F(4*B, 4*H, (.6, .62, .64), 'white_plaster_02', 6., .25)
def c23(x, y, i, j):
    f.window(x+.06, y+.95, x+B-.06, y+2.9, depth=.12, mull=(2,), fc=(.2, .21, .22), sill=False); [f.box(x+k*1.2-.012, y, x+k*1.2+.012, y+.92, h=-.03, col=(.2, .2, .21)) for k in range(4)]; [f.box(x+k*1.2-.012, y+2.93, x+k*1.2+.012, y+H, h=-.03, col=(.2, .2, .21)) for k in range(4)]; f.box(x, y-.015, x+B, y+.015, h=-.03, col=(.2, .2, .21)); f.box(x, y+2.9, x+B, y+2.98, h=.25, col=(.5, .52, .54))
cells(f, B, H, c23); add('office_panel', f, B, 4, 4)
rng = np.random.default_rng(123); B = 3.0; H = 3.5; f = F(4*B, 4*H, (.17, .13, .12), 'square_tiled_wall', 1.1, .5)
def c24(x, y, i, j):
    f.window(x+.5, y+.85, x+B-.5, y+2.75, depth=.35, mull=(1,) if (i+j) % 3 else (), fc=(.13, .12, .12), sill=False); f.box(x+.42, y+.75, x+B-.42, y+.85, h=.05, col=(.4, .38, .36)); f.box(x, y-.04, x+B, y+.04, h=.03, col=(.13, .1, .09))
    if rng.random() < .25: f.box(x+.6, y+.1, x+1.5, y+.72, h=.45, col=(.62, .62, .58)); f.box(x+.7, y+.16, x+1.2, y+.66, h=.42, col=(.2, .2, .2))
cells(f, B, H, c24); add('office_tile', f, B, 4, 4)
def pale(seed):
    f = curtain(seed, 3.0, 4.0, (.7, .72, .73), .9, 0., (.05, .062, .065)); return f
add('curtain_pale', pale(54), 3., 4, 4)
# 26 narrow mixed-use block: wide windows, brackets with condensers, film lettering, pipes
rng = np.random.default_rng(125); B = 3.2; H = 3.3; f = F(4*B, 4*H, (.5, .48, .44), 'concrete_wall_008', 3., .9)
def c26(x, y, i, j):
    u = rng.random(); f.window(x+.25, y+.85, x+B-.25, y+2.65, depth=.14, mull=(1 if u < .5 else 3,), fc=(.55, .56, .57) if rng.random() < .6 else (.12, .12, .12)); f.box(x, y-.06, x+B, y+.06, h=.06, col=(.42, .4, .37))
    if u < .4: ac(f, x+.4+rng.random()*1.4, y+.12)
    if u > .7: f.box(x+.4, y+.95, x+B-.4, y+1.5, h=-.1, col=np.array([(.6, .1, .08), (.08, .25, .5), (.85, .85, .8), (.1, .4, .25)][rng.integers(4)]), glass=0)
    if rng.random() < .2: f.box(x+.05, y+2.2, x+.2, y+H, h=.12, col=(.55, .55, .52))
cells(f, B, H, c26); pipe(f, .1); add('mixed_old', f, B, 4, 4)
# 27 side wall in tiles, 28 dark siding house, 29 house ground floors, 30 bars and restaurants at street level
rng = np.random.default_rng(126); B = 3.; f = F(4*B, 4*FH, (.55, .47, .38), 'rounded_square_tiled_wall', 1.4, .8)
def c27(x, y, i, j):
    f.box(x, y-.03, x+B, y+.03, h=-.02, col=(.35, .3, .25)); u = rng.random()
    if u < .4: f.window(x+.9, y+1.3, x+1.6, y+2.3, mull=(), rail=(.5,), fc=(.5, .5, .5))
    elif u < .55: f.window(x+1.9, y+1.0, x+2.5, y+2.4, mull=(), fc=(.5, .5, .5))
    elif u < .7: f.box(x+1.2, y+1.95, x+1.45, y+2.2, h=.12, col=(.6, .6, .58))
cells(f, B, FH, c27); pipe(f, 2.95); pipe(f, 9.1); add('side_tile', f, B, 4, 4)
f, B = house((.13, .135, .14), 'exterior_wall_cladding_03', 2., (.1, .1, .1), 14); add('house_dark', f, B, 4, 4)
f = shops(64, ['nnng', 'gnnn', 'nnnn', 'gnng'], JC, JF); add('shops_c', f, 4., 4, 4)
add('shops_k', shops(65, ['ggcg', 'ggcg', 'cggg', 'gggs'], KA, KF), 4., 4, 4)
# Korean commercial block: a sign board above every row of windows, lettering on the glass
rng = np.random.default_rng(128); B = 3.2; H = 3.4; f = F(4*B, 4*H, (.42, .4, .37), 'granite_tile_04', 1.6, .9); pal = [(.6, .04, .03), (.02, .12, .4), (.02, .28, .12), (.78, .5, .03), (.75, .75, .72), (.06, .06, .07), (.4, .1, .3), (.02, .35, .38)]
KM = ['바른 영어학원', '스타 당구장', '미소 치과', '태권도 교실', '요가 필라테스', '은빛 노래방', '한결 한의원', '수학의 숲', '피아노 음악학원', '별별 PC방', '정형외과', '스터디카페', '네일아트 봄날', '갈비 명가', '세무회계 정직', '댄스 스튜디오']
def ckr(x, y, i, j):
    t = KM[(j*4+i) % 16]; c = pal[rng.integers(8)]; lc = (.92, .92, .9) if sum(c) < 1.4 else (.07, .07, .08); f.window(x+.12, y+.2, x+B-.12, y+2.1, depth=.12, mull=(3,), rail=(.72,), fc=(.6, .6, .6) if rng.random() < .5 else (.14, .14, .14), sill=False); f.box(x+.08, y+2.32, x+B-.08, y+3.2, h=.22, col=c); words(f, x+.15, y+2.4, x+B-.15, y+3.12, t, KF[rng.integers(5)], lc, .24)
    if rng.random() < .5: f.box(x+.3, y+.55, x+B-.3, y+1.05, h=-.1, col=pal[rng.integers(8)], glass=0); words(f, x+.35, y+.58, x+B-.35, y+1.02, t, 'noto-sans-kr', (.9, .9, .88), -.1)
cells(f, B, H, ckr); add('mixed_kr', f, B, 4, 4)
# roofs from above: four different roofs per layer, each fills its quarter exactly
def roofs(seed, cols, small):
    global rng; rng = np.random.default_rng(seed); W = 24. if small else 48.; f = F(W, W, (.3, .3, .3), 'concrete_floor_02', 5., 1.); Q = W/2; k = 1. if small else 1.25
    for n in range(4):
        X, Y = (n % 2)*Q, (n//2)*Q; f.box(X, Y, X+Q, Y+Q, h=.7, col=(.5, .49, .46)); f.box(X+.35, Y+.35, X+Q-.35, Y+Q-.35, h=0., col=cols[n]); hx, hy = X+1.+rng.random()*(Q*.35), Y+1.+rng.random()*(Q*.4); w, d = (3.2, 4.2) if small else (7., 9.); f.box(hx, hy, hx+w, hy+d, h=2.8, col=(.56, .54, .5)); f.box(hx+.2, hy+.2, hx+w-.2, hy+d-.2, h=2.85, col=np.array(cols[n])*1.1)
        occ = [(hx, hy, hx+w, hy+d)]; t = 0
        while t < (7 if small else 16):
            a, b = X+.9+rng.random()*(Q-3.2), Y+.9+rng.random()*(Q-2.6); m = int(rng.integers(1, 4 if small else 6)); e = (a, b, a+m*1.15*k, b+1.1*k); t += 1
            if e[2] > X+Q-.7 or e[3] > Y+Q-.7 or any(not (e[2] < o[0] or e[0] > o[2] or e[3] < o[1] or e[1] > o[3]) for o in occ): continue
            occ.append(e)
            for q in range(m):
                xx = a+q*1.15*k; f.box(xx, b, xx+k, b+k, h=1.2, col=(.64, .64, .61)); XX, YY = f.px(xx+.5*k, b+.5*k); r = int(.38*k/W*S); cv2.circle(f.h, (XX, YY), r, .95, -1); cv2.circle(f.a, (XX, YY), r, (.1, .1, .1), -1); cv2.circle(f.a, (XX, YY), max(1, r//4), (.4, .4, .4), -1)
        if small and rng.random() < .7: c = f.px(X+Q-2.3, Y+Q-2.4); cv2.circle(f.h, c, int(1.1/W*S), 2., -1); cv2.circle(f.a, c, int(1.1/W*S), (.62, .66, .66), -1)
        f.box(X+.7, Y+Q*.5, X+.85, Y+Q-.8, h=.3, col=(.6, .6, .58)); f.box(X+.7, Y+Q-.9, X+Q*.6, Y+Q-.75, h=.3, col=(.6, .6, .58))
    return f
GREY, GREEN, RED, WHITE, DARK = (.36, .36, .35), (.12, .25, .17), (.3, .15, .12), (.6, .6, .58), (.2, .2, .2)
add('roofs_a', roofs(201, [GREY, GREEN, WHITE, GREY], True), 6., 4, 4, 3.); add('roofs_b', roofs(202, [DARK, GREY, GREEN, RED], True), 6., 4, 4, 3.); add('roofs_c', roofs(203, [GREY, WHITE, GREEN, DARK], False), 12., 4, 4, 3.)
os.makedirs(OUT, exist_ok=True); A = np.concatenate([q[0] for q in L]); G = np.concatenate([q[1] for q in L]); N = np.concatenate([q[2] for q in L]); O = np.concatenate([q[3] for q in L]); Hh = np.concatenate([q[4] for q in L])
u8 = lambda a: np.clip(a*255+.5, 0, 255).astype(np.uint8); np.savez(f'{OUT}/facades.npz', a=u8(A**(1/2.2)), g=u8(G), n=u8(N), o=u8(O), h=u8(Hh)); json.dump(META, open(f'{OUT}/facades.json', 'w'))
n = len(L); c = 8; r = -(-n//c); im = np.zeros((r*256, c*256, 3), np.uint8)
for i, q in enumerate(L): im[i//c*256:i//c*256+256, i % c*256:i % c*256+256] = cv2.resize(cv2.cvtColor(u8((q[0]*(.35+.65*q[3][..., None])*(.75+.5*(q[2][..., 1:2]-.5)))**(1/2.2)), cv2.COLOR_RGB2BGR), (256, 256), interpolation=cv2.INTER_AREA)
cv2.imwrite(f'{OUT}/sheet.jpg', im, [1, 88]); print(n, 'layers')
