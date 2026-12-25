"""pictures of the whole Earth for the map and for flights into space: python3 -I earth.py DIR_WITH_NASA_IMAGES DIR_S2 OUT
DIR holds earth-blue-marble.jpg and earth-night.jpg (NASA Blue Marble and Black Marble, public domain), clouds.png, earth-water.png (as in the npm package three-globe)
DIR_S2 holds region.npy (earth_s2.py), wc.npy (earth_wc.py) and game.npz (the game world sampled at 256 m: rgb lc sdf)
earth0  the world by day          4096 x 2048
earth1  two grey sheets below each other: clouds; land and lights (0 water, .25 dark land .. 1 bright city)
earth2  118..152 E, 24..50 N      3264 x 2496, with the game's own land laid into the real one
earth3  land and lights of that region.  A second set ending in s has half the size"""
import sys, os
from PIL import Image, ImageFilter
import numpy as np, cv2
Image.MAX_IMAGE_PIXELS = None
D, D2, O = sys.argv[1:4]; W, H = 4096, 2048
find = lambda n: next(os.path.join(r, n) for r, _, f in os.walk(D) if n in f)
lin = lambda s: np.where(s <= .04045, s/12.92, np.power((np.maximum(s, 0)+.055)/1.055, 2.4)).astype(np.float32)
srgb = lambda x: np.where(x <= .0031308, x*12.92, 1.055*np.power(np.maximum(x, 1e-7), 1/2.4)-.055).astype(np.float32)
sm = lambda a, b, x: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1)); F = np.float32
day = np.asarray(Image.open(find('earth-blue-marble.jpg')).convert('RGB').resize((W, H), Image.LANCZOS)).astype(F)/255
night = np.asarray(Image.open(find('earth-night.jpg')).convert('RGB').resize((W, H), Image.LANCZOS)).astype(F)/255
c = Image.open(find('clouds.png')).convert('RGBA').resize((W, H), Image.LANCZOS); a = np.asarray(c).astype(F)/255; cloud = a[..., 3]*a[..., :3].max(-1) if a[..., 3].min() < .99 else a[..., :3].mean(-1)
water = np.asarray(Image.open(find('earth-water.png')).convert('L').resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))).astype(F)/255
blue = np.clip((day[..., 2]-day[..., 0])*3.2-.12, 0, 1); lum = day.mean(-1); sea = np.clip(water*1.35+blue*.75-.4, 0, 1)*np.clip(1.7-lum*2.2, 0, 1); sea = cv2.GaussianBlur(sea.astype(F), (0, 0), .8)   # the coarse water sheet is sharpened with the blue of the fine picture
li = np.clip((night[..., 0]-.17)*1.7, 0, 1)
# ------------------------------------------------------------- the region
L0, L1, B0, B1, N = 118, 152, 24, 50, 96; h, w = (B1-B0)*N, (L1-L0)*N; P = W/360
S2 = np.load(D2+'/region.npy')[..., :3].astype(F)/1e4; wc = np.load(D2+'/wc.npy').astype(F)/255; ok = S2.any(-1); land = np.where(ok, 1-wc[..., 0], 0).astype(F); built = wc[..., 1]
up = lambda A: cv2.warpAffine(A, np.array([[N/P, 0, -(L0+180)*N+.5*N/P-.5], [0, N/P, -(90-B1)*N+.5*N/P-.5]], F), (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
bm = np.clip(lin(np.clip(up(day), 0, 1)), 0, 1); sW = np.clip(up(sea)*1.25-.25, 0, 1); G = lambda A, s: cv2.GaussianBlur(A.astype(F), (0, 0), s)
def fill(C, m):                                          # colours carried on under the land from the finest scale that knows any
    out = np.zeros_like(C); have = np.zeros(C.shape[:2], F)
    for s in (3, 9, 28, 90): q = G(m, s); v = G(C*m[..., None], s)/np.maximum(q, 1e-5)[..., None]; k = np.clip(q*6, 0, 1)*(1-have); out += v*k[..., None]; have += k
    return out/np.maximum(have, 1e-5)[..., None]
strict = (sW > .97).astype(F); seaC = np.where(strict[..., None] > 0, bm, fill(bm, cv2.erode(strict, np.ones((9, 9)))))
m = land*(built < .5); mb = np.clip(1-sW*3, 0, 1)*sm(.3, .8, land); gW = (S2*m[..., None]).sum((0, 1))/m.sum()/((bm*mb[..., None]).sum((0, 1))/mb.sum()); print('Blue Marble land ×', gW.round(2))   # the old world picture is darker than the ground really is
s = N*1.0; q = lambda A, k: G(A*k[..., None], s)/np.maximum(G(k, s), 1e-4)[..., None]; ratio = np.clip(np.maximum(q(bm*gW, mb), 1e-3)/np.maximum(q(S2, m), 1e-3), .5, 2)**.5; ratio = 1+(ratio-1)*np.clip(G(m, s)*4, 0, 1)[..., None]; landC = np.clip(S2*ratio, 0, 1)
# the game's own land: seen from the middle of its map
la0, lo0 = np.radians(35.547), np.radians(139.79); lat = np.radians(B1-(np.arange(h)+.5)/N)[:, None]; lon = np.radians(L0+(np.arange(w)+.5)/N)[None, :]
E = np.cos(lat)*np.sin(lon-lo0); U = np.sin(lat)*np.sin(la0)+np.cos(lat)*np.cos(la0)*np.cos(lon-lo0); Nn = np.sin(lat)*np.cos(la0)-np.cos(lat)*np.sin(la0)*np.cos(lon-lo0); th = np.arccos(np.clip(U, -1, 1)); k = 6360000*th/np.maximum(np.hypot(E, Nn), 1e-9); X, Z = E*k, -Nn*k
Q = np.load(D2+'/game.npz'); HF, R_ = 131072., 256.; gw = (Q['sdf'] < 0).astype(F); gb = (Q['lc'] == 50).astype(F); gc = np.clip(Q['rgb'], 0, 1)
y0, y1, x0, x1 = [int(v) for v in ((B1-39.2)*N, (B1-31.6)*N, (135-L0)*N, (144.6-L0)*N)]; sl = (slice(y0, y1), slice(x0, x1)); x, z = X[sl], Z[sl]
rng = np.random.default_rng(11); nz = {}
def noise(sg, k):
    if (sg, k) not in nz: v = G(rng.standard_normal((x.shape[0]+400, x.shape[1]+400)), sg)[200:-200, 200:-200]; nz[sg, k] = v/v.std()
    return nz[sg, k]
d = np.maximum(np.maximum(np.abs(x), np.abs(z))-HF, 0)/1000; bend = lambda k: (noise(26, k)*16+noise(9, k)*6)*1000*sm(3, 40, d)
back = lambda v: np.where(np.abs(v) > HF, np.sign(v)*(2*HF-np.abs(v)), v); mp = (((back(x+bend(1))+HF)/R_-.5).astype(F), ((back(z+bend(2))+HF)/R_-.5).astype(F)); take = lambda A, s=1.9: cv2.remap(G(A, s), mp[0], mp[1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
real = land[sl]; near = sm(.25, .75, G(real, 14)); ns = (noise(24, 0)+noise(10, 0)*.8+noise(4, 0)*.5)/1.4
wE = np.where(d > 0, near*(1-sm(1, 16, d+noise(6, 3)*3*sm(1, 6, d)))+(1-near)*(1-sm(34, 44, d-noise(44, 4)*13-noise(20, 5)*9-noise(8, 6)*4-noise(3, 7)*2)), 1); gl = 1-take(gw); gC = take(gc*(1-gw)[..., None])/np.maximum(gl, .02)[..., None]
ring = (d > 0)*(d < 200)*(land[sl] > .8); inner = (d <= 0)*(gl > .8); gain = landC[sl][ring > 0].mean(0)/gC[inner > 0].mean(0); print('game colours ×', gain.round(2)); gC = np.clip(gC*gain, 0, 1)
mix = wE*gl+(1-wE)*real; L = np.where(d <= 0, gl, sm(.3, .7, mix+ns*.1*4*wE*(1-wE))); k1, k0 = wE*np.maximum(gl, 1e-3), (1-wE)*np.maximum(real, 1e-3)
landC[sl] = (gC*k1[..., None]+landC[sl]*k0[..., None])/(k1+k0)[..., None]; land = land.copy(); land[sl] = L
# lights: how much of the ground is built up, as bright as the night picture says
liU = np.clip(up(li), 0, 1); s = N*.4; lights = np.clip(built**.85*G(liU, s)/(G(built, s)+.012)*1.25, 0, 1); tokyo = np.percentile(lights[sl][built[sl] > .8], 60); glo = np.clip(take(gb, 1.6)**.9*tokyo*1.05, 0, 1); lights[sl] = glo*wE+lights[sl]*(1-wE); print('light of a built-up square in Tokyo', tokyo)
reg = seaC*(1-land[..., None])+landC*land[..., None]
# -------------------------------------------------------------
g8 = lambda A: Image.fromarray((np.clip(A, 0, 1)*255+.5).astype(np.uint8)); al = lambda ld, l: ld*(.25+.75*l)
for s, k in (('', 1), ('s', 2)):
    save = lambda im, n, q: (im.save(f'{O}/{n}{s}.webp', quality=q, method=5), print(n+s, im.size, os.path.getsize(f'{O}/{n}{s}.webp')//1024, 'KB'))
    a, b = W//k, H//k; save(g8(srgb(np.clip(lin(day)*(1+(gW-1)*(1-sea)[..., None]), 0, 1))).resize((a, b), Image.LANCZOS), 'earth0', 82); t = Image.new('L', (a, b*2))
    for i, A in enumerate((cloud, al(1-sea, li))): t.paste(g8(A).resize((a, b), Image.LANCZOS), (0, i*b))
    save(t, 'earth1', 78); a, b = w//k, h//k; save(g8(srgb(reg)).resize((a, b), Image.LANCZOS), 'earth2', 84); save(g8(al(land, lights)).resize((a, b), Image.LANCZOS), 'earth3', 82)
