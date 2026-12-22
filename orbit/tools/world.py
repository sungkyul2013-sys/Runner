"""World compositor: real pieces of earth joined into one continuous frame (see DESIGN.md §2).
sample(x0, z0, n, res) returns height / rgb albedo / land cover / water signed distance for any window."""
import os, numpy as np, cv2
SRC = os.environ.get('ORBIT_SRC', '/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/src')
KZ = 110990.0
def kx(lat):
    r = np.radians(lat); return 111412.84*np.cos(r) - 93.5*np.cos(3*r)
KJ, KS = float(kx(35.547)), float(kx(37.60))

class Piece:
    """lon/lat (lon0,lat0) sits at world (x0,z0)"""
    def __init__(s, name, lon0, lat0, x0, z0, k, poly, fine, wide=None):
        s.name, s.lon0, s.lat0, s.x0, s.z0, s.k, s.fine, s.wide = name, lon0, lat0, x0, z0, k, fine, wide
        s.poly = np.array(poly, np.float64)*1000
        s.cache = {}
    def lonlat(s, x, z): return s.lon0 + (x-s.x0)/s.k, s.lat0 - (z-s.z0)/KZ
    def xz(s, lon, lat): return s.x0 + (np.asarray(lon)-s.lon0)*s.k, s.z0 - (np.asarray(lat)-s.lat0)*KZ
    def arr(s, kind, which):
        key = (kind, which)
        if key not in s.cache:
            a = np.load(f'{SRC}/{kind}_{which}.npy', mmap_mode='r')
            w, so, e, n, px = map(float, open(f'{SRC}/{kind}_{which}.txt').read().split())
            s.cache[key] = (a, w, so, e, n, px)
        return s.cache[key]
    def read(s, kind, x, z, res, interp=cv2.INTER_LINEAR):
        """remap source raster onto world coords. x,z 1-D axes"""
        out = None
        for which in ([s.wide, s.fine] if s.wide else [s.fine]):
            a, w, so, e, n, px = s.arr(kind, which)
            lon, lat = s.lonlat(x, z)
            u = (lon-w)*px-.5; v = (n-lat)*px-.5
            nb, H, W = a.shape
            if u[-1] < 0 or u[0] > W-1 or v[-1] < 0 or v[0] > H-1: 
                if out is None: out = np.zeros((nb, len(z), len(x)), np.float32)
                continue
            u0, u1 = max(int(u[0])-4, 0), min(int(u[-1])+6, W); v0, v1 = max(int(v[0])-4, 0), min(int(v[-1])+6, H)
            step = max(1, int(res/( (s.k if True else 1)/px)/1.0)) if res > 1.5*s.k/px else 1
            win = np.asarray(a[:, v0:v1, u0:u1]).astype(np.float32)
            if step > 1:
                h, w_ = win.shape[1]//step*step, win.shape[2]//step*step
                win = win[:, :h, :w_]
                if h == 0 or w_ == 0: 
                    if out is None: out = np.zeros((nb, len(z), len(x)), np.float32)
                    continue
                if kind == 'lc': win = win[:, step//2::step, step//2::step]
                else: win = np.stack([cv2.resize(b, (w_//step, h//step), interpolation=cv2.INTER_AREA) for b in win])
            mu, mv = np.meshgrid(((u-u0+.5)/step-.5).astype(np.float32), ((v-v0+.5)/step-.5).astype(np.float32))
            r = np.stack([cv2.remap(b, mu, mv, cv2.INTER_NEAREST if kind == 'lc' else interp, borderMode=cv2.BORDER_REPLICATE) for b in win])
            inside = (u >= 0) & (u <= W-1); ins2 = (v >= 0) & (v <= H-1)
            m = (ins2[:, None] & inside[None, :])
            if out is None: out = np.zeros((nb, len(z), len(x)), np.float32)
            if kind == 's2': m = m & (r.sum(0) > 0)
            out = np.where(m[None], r, out)
        return out

BAY = Piece('bay', 139.79, 35.547, 0, 0, KJ,
    [(-19,-160),(18.2,-160),(18.2,-13),(12.5,-7.2),(5.2,4),(3.8,12),(1.2,24),(-.8,34),(-.8,52),(-21.5,52),(-21.5,28),(-19,25)], 'bay', 'baywide')
FUJI = Piece('fuji', 139.205, 35.547, -18000, 0, KJ,
    [(-17,-160),(-17,26),(-20.5,29),(-20.5,160),(-160,160),(-160,-160)], 'fuji', 'fujiwide')
SEOUL = Piece('seoul', 126.76, 37.61, 18000, 2000, KS,
    [(17,-160),(17,-14.4),(18.6,-8),(18.0,1.5),(18.7,9),(21.5,15),(27,18.6),(34,20.4),(42,24),(50,27),(58,24.5),(70,27),(92,24),(118,30),(160,30),(160,-160)], 'seoul', 'seoulwide')
OSHIMA = Piece('oshima', 139.40, 34.735, 9000, 53000, KJ, [(-1,43),(19,43),(19,63),(-1,63)], 'oshima')
PIECES = [BAY, FUJI, SEOUL, OSHIMA]

# ---------- noise ----------
_rng = np.random.default_rng(7)
def _tile():
    n = np.tile(_rng.standard_normal((256, 256)).astype(np.float32), (3, 3))
    return cv2.GaussianBlur(n, (0, 0), .8)[256:512, 256:512]
_N = [_tile() for _ in range(6)]
_N = [(n-n.mean())/n.std() for n in _N]
_NP = [np.pad(n, 4, mode='wrap') for n in _N]
def noise(X, Z, wl, k=0):
    """tileable value noise, unit variance, wavelength wl metres"""
    u = (X/wl*1.0) % 256; v = (Z/wl*1.0) % 256
    return cv2.remap(_NP[k % 6], (u+4).astype(np.float32), (v+4).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
def poly_sdf(P, X, Z):
    """signed distance to polygon (positive inside)"""
    d2 = np.full(X.shape, 1e18); ins = np.zeros(X.shape, bool)
    n = len(P)
    for i in range(n):
        ax, az = P[i]; bx, bz = P[(i+1) % n]
        ex, ez = bx-ax, bz-az; wx, wz = X-ax, Z-az
        t = np.clip((wx*ex+wz*ez)/(ex*ex+ez*ez), 0, 1)
        d2 = np.minimum(d2, (wx-ex*t)**2+(wz-ez*t)**2)
        c = ((az <= Z) & (bz > Z)) | ((bz <= Z) & (az > Z))
        with np.errstate(divide='ignore', invalid='ignore'): xc = ax+(Z-az)*ex/ez if ez != 0 else X*0
        ins ^= c & (X < xc)
    return np.where(ins, 1, -1)*np.sqrt(d2)
def smooth(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def warp(X, Z, res):
    """coordinate warp shared by all domains, so joined edges move together"""
    big = np.where(X < -9000, 1.7, 1.0)
    wx = (2100*noise(X, Z, 21000, 0)+1100*noise(X, Z, 7600, 1))*big+330*noise(X, Z, 2100, 2)
    wz = 1500*noise(X, Z, 19000, 3)+800*noise(X, Z, 6900, 4)+300*noise(X, Z, 1900, 5)
    if res < 400: wx = wx+95*noise(X, Z, 520, 3); wz = wz+95*noise(X, Z, 520, 1)
    if res < 120: wx = wx+30*noise(X, Z, 150, 4); wz = wz+30*noise(X, Z, 150, 0)
    if res < 40: wx = wx+10*noise(X, Z, 46, 5); wz = wz+10*noise(X, Z, 46, 2)
    # keep the hub, the bay front and the Seoul airbase coast where they really are
    k = 1-np.exp(-((X/9000)**2+((Z-2000)/16000)**2)**2)
    k = k*(1-.85*np.exp(-(((X-49000)/6000)**2+((Z-21000)/6000)**2)))*(1-.8*np.exp(-(((X-20000)/4000)**2+((Z-6000)/7000)**2)))
    return (X+wx*k).astype(np.float64), (Z+wz*k).astype(np.float64)

from shapely.geometry import Polygon
from shapely.ops import unary_union
UNION = np.array(unary_union([Polygon(p.poly) for p in (BAY, FUJI, SEOUL)]).simplify(1).exterior.coords)[:-1]
def domains(X, Z, res):
    WX, WZ = warp(X, Z, res)
    D = [poly_sdf(p.poly, WX, WZ).astype(np.float32) if p.name != 'oshima' else poly_sdf(p.poly, X, Z).astype(np.float32) for p in PIECES]
    return D, poly_sdf(UNION, WX, WZ).astype(np.float32)

def signed_edt(water, res):
    """metres to the shoreline, positive on land"""
    w = cv2.GaussianBlur(water.astype(np.float32), (0, 0), 1.1)
    b = (w > .5).astype(np.uint8)
    if b.all(): return np.full(b.shape, -1e4, np.float32)
    if not b.any(): return np.full(b.shape, 1e4, np.float32)
    dl = cv2.distanceTransform(1-b, cv2.DIST_L2, 5); dw = cv2.distanceTransform(b, cv2.DIST_L2, 5)
    d = np.where(b > 0, -(dw-.5), dl-.5)
    # sub-pixel correction close to the edge from the blurred mask
    e = np.clip((.5-w)*2.6, -1.4, 1.4); k = np.clip(1.6-np.abs(d), 0, 1)
    return ((d*(1-k)+e*k)*res).astype(np.float32)

FUJI_TOP = tuple(float(v) for v in FUJI.xz(138.7274, 35.3606))
def sample(x0, z0, n, res, margin=48):
    """window with top-left corner x0,z0 and n*n pixels of size res. Returns dict of arrays (margin trimmed)"""
    N = n+2*margin; ax = x0+(np.arange(N)-margin+.5)*res; az = z0+(np.arange(N)-margin+.5)*res
    X, Z = np.meshgrid(ax, az); D, DU = domains(X, Z, res)
    best = np.full(X.shape, -1e9, np.float32); rgb = np.zeros((N, N, 3), np.float32); lc = np.zeros(X.shape, np.uint8)
    hs = np.zeros(X.shape, np.float64); ws = np.full(X.shape, 1e-9); pi = np.full(X.shape, -1, np.int8); sdf = np.full(X.shape, -1e4, np.float32); bh = np.zeros(X.shape, np.float32)
    for i, p in enumerate(PIECES):
        d = D[i]
        if d.max() < -1500: continue
        l = p.read('lc', ax, az, res)[0]; c = p.read('s2', ax, az, res, cv2.INTER_CUBIC if res < 12 else cv2.INTER_LINEAR).transpose(1, 2, 0)/1e4
        h = p.read('dtm', ax, az, res)[0]
        wm = ((l == 80) | (l == 0)).astype(np.uint8)
        if res <= 20:                                        # bridges and ships are not land
            k = 2*int(round(30/res))+1; wm = cv2.morphologyEx(wm, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        sw = signed_edt(wm > 0, res)
        s = np.minimum(sw, d) if p.name != 'oshima' else sw
        m = d > best; best = np.where(m, d, best)
        rgb[m] = np.clip(c, 0, 1)[m]; lc[m] = l[m].astype(np.uint8); pi[m] = i
        sdf = np.maximum(sdf, s)
        w = np.clip((d+300)/1500, 0, 1)**2; hs += w*np.maximum(h, 0); ws += w
    h = (hs/ws).astype(np.float32)
    coast = np.where(pi == 3, 1e4, DU)                       # distance to an invented coast
    ramp = smooth(0, 1500+350*noise(X, Z, 1300, 2), coast)
    h = np.where(sdf > 0, np.minimum(h*ramp, h)+np.clip(sdf, 0, 40)*.03, h*ramp)
    sea = (sdf < 0) & (h < 3.0); h = np.where(sea, 0, h)
    # invented coast: beach, then rock/scrub, then the satellite picture
    e = np.clip(coast, 0, None)+14*noise(X, Z, 60, 1) if res < 40 else np.clip(coast, 0, None)
    sand = np.array([.33, .275, .20], np.float32); scrub = np.array([.075, .088, .05], np.float32)
    g = (noise(X, Z, 90, 2)*.12+1)[..., None] if res < 60 else 1.0
    a1 = (1-smooth(24, 60, e))[..., None]; a2 = (1-smooth(70, 190, e))[..., None]
    land = (sdf > 0)[..., None] & (coast < 400)[..., None]
    rgb = np.where(land, rgb*(1-a2)+scrub*g*a2, rgb); rgb = np.where(land, rgb*(1-a1)+sand*g*a1, rgb)
    lc = np.where((coast < 60) & (sdf > 0), 60, np.where((coast < 170) & (sdf > 0), 30, lc)).astype(np.uint8)
    nod = rgb.sum(-1) < 1e-4; cut = (coast < 0) | nod
    deep = np.array([.016, .036, .046], np.float32)
    wk = np.where(cut, 1, smooth(120, 1100, -sdf))[..., None]*(sdf <= 0)[..., None]
    rgb = rgb*(1-wk)+deep*wk
    # calm water: only a slow tint survives, pulled towards teal
    w_ = (sdf < 0).astype(np.float32)
    if w_.any():
        sg = min(170/res, 20.0) if res > 2 else 20.0; sg = max(sg, 1.2)
        core = cv2.erode(w_, np.ones((3, 3), np.uint8)) if res <= 20 else w_; core = core+1e-4*w_
        den = cv2.GaussianBlur(core, (0, 0), sg)+1e-6; t = np.stack([cv2.GaussianBlur(rgb[..., c]*core, (0, 0), sg)/den for c in range(3)], -1)
        lu = t.mean(-1, keepdims=True); t = t*.5+lu*np.array([.45, 1.02, 1.12], np.float32)*.5; rgb = np.where(w_[..., None] > 0, t, rgb)
    # haze removal, then a little more life in the vegetation
    rgb = np.clip(rgb-np.array([.004, .009, .014], np.float32), .003, 1)
    lum = rgb@np.array([.25, .62, .13], np.float32); rgb = np.clip(lum[..., None]+(rgb-lum[..., None])*1.22, .003, 1)
    # Fuji: the composite is patchy above the tree line, so repaint scree and a gullied snow cap
    if abs(x0-FUJI_TOP[0]) < 12000+N*res and abs(z0-FUJI_TOP[1]) < 12000+N*res:
        rx, rz = X-FUJI_TOP[0], Z-FUJI_TOP[1]; r = np.hypot(rx, rz)
        if r.min() < 9000:
            th = np.arctan2(rz, rx)
            gul = noise(np.cos(th)*2600+5e4, np.sin(th)*2600+5e4, 95, 1)*.6+noise(np.cos(th)*2600+9e4, np.sin(th)*2600+9e4, 38, 4)*.4+.35*noise(X, Z, 240, 3)
            hh = h+gul*150
            k = smooth(2050, 2450, hh)*(r < 9000); s_ = smooth(2620, 2860, hh+60*noise(X, Z, 120, 5))*(r < 9000)
            scree = np.array([.105, .076, .064], np.float32)*(1+.22*gul[..., None]+.1*noise(X, Z, 70, 0)[..., None])
            snow = np.array([.80, .83, .87], np.float32)*(1-.05*np.clip(-gul, 0, 1)[..., None])
            rgb = rgb*(1-k[..., None])+scree*k[..., None]; rgb = rgb*(1-s_[..., None])+snow*s_[..., None]
            lc = np.where(s_ > .5, 70, np.where(k > .5, 60, lc)).astype(np.uint8)
    q = slice(margin, margin+n)
    return dict(rgb=np.clip(rgb, 0, 1)[q, q].astype(np.float32), lc=lc[q, q], h=h[q, q].astype(np.float32), sdf=sdf[q, q], piece=pi[q, q], coast=coast[q, q])
