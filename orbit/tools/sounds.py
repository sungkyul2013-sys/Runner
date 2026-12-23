"""Turns raw sound takes into the game's sound packs.
usage: sounds.py TAKES_DIR OUT_DIR   (TAKES_DIR holds <name>.mp3) -> snd0.json (needed first), snd1.json (later)
Loops are cut, joined to themselves in phase and given a margin on both sides, so they stay seamless whatever a browser's MP3 decoder adds in front. Interface tones and turbine whine are synthesised here."""
import sys, os, json, base64, subprocess, tempfile, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
from scipy.ndimage import uniform_filter1d
SR = 44100; SRC, OUT = sys.argv[1], sys.argv[2]; rng = np.random.default_rng(5)
def take(n, a=0, b=None, st=False):
    x, sr = sf.read(f'{SRC}/{n}.mp3', always_2d=True); assert sr == SR, (n, sr); x = x[int(a*SR):int(b*SR) if b else None]
    x = x if st else x.mean(1, keepdims=True); return x if x.shape[1] == (2 if st else 1) else np.repeat(x, 2, 1)
def filt(x, lo=None, hi=None, o=2):
    if lo: x = sosfilt(butter(o, lo, 'hp', fs=SR, output='sos'), x, axis=0)
    if hi: x = sosfilt(butter(o, hi, 'lp', fs=SR, output='sos'), x, axis=0)
    return x
def weigh(x):
    """loudness: energy with the bass turned down, loudest 0.4 s window"""
    y = x.mean(1); y = sosfilt(butter(1, 180, 'hp', fs=SR, output='sos'), y); y = y + .8*sosfilt(butter(1, 1500, 'hp', fs=SR, output='sos'), y); n = min(len(y), int(.4*SR)); e = uniform_filter1d(y**2, n, mode='nearest'); return np.sqrt(e.max()+1e-12)
def level(x, db): g = 10**(db/20)/weigh(x); y = x*g; p = np.abs(y).max(); return y*min(1, .96/p) if p > .96 else y
def even(x, win=.5):
    """evens out slow swells so that a loop does not pump"""
    n = int(win*SR); e = np.sqrt(uniform_filter1d((x**2).mean(1), n, mode='nearest')+1e-10); g = np.median(e)/e; return x*np.clip(g, .4, 2.5)[:, None]
def loop(x, fade=.35, flat=True):
    if flat: x = even(x)
    F = int(fade*SR); a = x[:F].mean(1); best, bn = -9, len(x)
    for N in range(len(x)-int(.06*SR), len(x)+1, 3):                    # the length at which end and start agree best
        b = x[N-F:N:4].mean(1); c = float((a[::4][:len(b)]*b).sum()/np.sqrt((a[::4][:len(b)]**2).sum()*(b**2).sum()+1e-12))
        if c > best: best, bn = c, N
    s = x[:bn]; k = np.linspace(0, 1, F)[:, None]; same = np.clip(best, 0, 1); w1, w0 = np.sin(k*np.pi/2)**(2-(1-same)), np.cos(k*np.pi/2)**(2-(1-same)); y = s[F:].copy(); y[-F:] = s[bn-F:bn]*w0 + s[:F]*w1; return y, round(best, 2)
def ends(x, a=.002, b=.05):
    y = x.copy(); n, m = int(a*SR), int(b*SR); y[:n] *= np.linspace(0, 1, n)[:, None]; y[-m:] *= np.linspace(1, 0, m)[:, None]**1.5; return y
def onset(x, th=.02): p = np.abs(x).max(1); return x[max(0, int(np.argmax(p > th*p.max()))-40):]
def rate(x, r): n = int(len(x)/r); t = np.arange(n)*r; i = np.minimum(t.astype(int), len(x)-2); f = (t-i)[:, None]; return x[i]*(1-f)+x[i+1]*f
# ---- made here
def T(s): return np.arange(int(s*SR))/SR
def tone(f, s, d, h=((1, 1), (2, .3), (3, .12)), a=.003): t = T(s); y = sum(g*np.sin(2*np.pi*f*k*t*(1+.0004*k))*np.exp(-t/d*(1+.5*(k-1))) for k, g in h); return (y*np.clip(t/a, 0, 1))[:, None]
def hiss(s, lo, hi, d): t = T(s); return filt(rng.standard_normal((len(t), 1))*np.exp(-t/d)[:, None], lo, hi)
def sweep(s, f0, f1, q=1.2, up=True):
    """air passing: noise through a moving band"""
    t = T(s); n = rng.standard_normal(len(t)); f = f0*(f1/f0)**(t/s); y = np.zeros(len(t)); l = b = 0.
    for i in range(len(t)): g = 2*np.sin(np.pi*min(f[i], 9000)/SR); l += g*b; h = n[i]-l-q*b; b += g*h; y[i] = b
    e = np.sin(np.pi*np.clip(t/s, 0, 1))**1.4 if up else np.exp(-t/s*3); return (y*e)[:, None]
def mix(*p):
    """(sound, start in s, gain) …"""
    n = max(int(o*SR)+len(x) for x, o, g in p); y = np.zeros((n, max(x.shape[1] for x, _, _ in p)))
    for x, o, g in p: i = int(o*SR); y[i:i+len(x)] += x*g
    return y
E = lambda n: 164.81*2**(n/12)     # the interface speaks in one key: E minor pentatonic
def ui():
    click = lambda g=1: mix((hiss(.03, 2500, 9000, .004), 0, .8*g), (tone(1900, .05, .008, ((1, 1),)), 0, .35*g)); u = {}
    u['ui_tick'] = mix((click(), 0, 1), (tone(E(31), .09, .02), .002, .28)); u['ui_back'] = mix((click(.7), 0, 1), (tone(E(24), .16, .04), .002, .4), (tone(E(19), .2, .05), .055, .4))
    thump = tone(58, .34, .09, ((1, 1), (2, .4)), .002); u['ui_go'] = mix((sweep(.42, 500, 6000), 0, .5), (thump, .2, 1.1), (hiss(.2, 1500, 9000, .03), .2, .5), (tone(E(24), .7, .16), .2, .3), (tone(E(31), .7, .2), .2, .3), (tone(E(36), .7, .22), .2, .22))
    u['ui_wipe'] = mix((sweep(.5, 300, 5200), 0, .9), (sweep(.34, 5200, 900), .22, .5)); u['ui_done'] = mix(*[(tone(E(n), 1.1, .3, ((1, 1), (2, .25), (4, .1))), .11*i, .5) for i, n in enumerate((24, 31, 36, 43))], (thump, 0, .7))
    u['ui_feat'] = mix((tone(E(36), .6, .16), 0, .55), (tone(E(43), .8, .22), .09, .55), (hiss(.4, 5000, 12000, .08), .09, .12)); u['ui_up'] = mix(*[(tone(E(n), 1.3, .34, ((1, 1), (2, .3), (3, .1), (5, .05))), .085*i, .45) for i, n in enumerate((24, 27, 31, 36, 39, 43))], (sweep(.6, 700, 8000), 0, .3))
    u['ui_gate'] = mix((tone(E(36), .5, .12, ((1, 1), (2.01, .5), (4.02, .15))), 0, .6), (sweep(.2, 2000, 7000), 0, .25)); u['ui_trap'] = mix((click(1.3), 0, 1), (hiss(.05, 1200, 8000, .012), .07, .9), (tone(E(43), .4, .1), .08, .3)); u['ui_warn'] = mix((tone(880, .13, .2, ((1, 1), (3, .2))), 0, .6), (tone(660, .2, .2, ((1, 1), (3, .2))), .13, .6))
    return u
def whine():
    """turbine tones with a little unsteadiness; the game turns them up with the engine's speed"""
    n = int(4*SR); t = np.arange(n)/SR; y = np.zeros(n); P = 4.
    for f, g in ((2310, 1), (3170, .55), (4830, .3), (1155, .25), (6340, .12)):
        f = round(f*P)/P; w = sum(a*np.sin(2*np.pi*k/P*t+p) for k, a, p in ((1, .5, 0), (3, .4, 1), (7, .25, 2), (19, .15, 3))); y += g*np.sin(2*np.pi*f*t+w*.9)*(1+.12*np.sin(2*np.pi*5/P*t+f))
    return y[:, None]
def tones():
    """warnings: a car's horn if there is no take, a stall horn, a lock tone, a two-tone alarm"""
    P = 1.; t = np.arange(int(P*SR))/SR; r = lambda f, h: sum(g*np.sin(2*np.pi*f*k*t) for k, g in h); o = {}; reed = ((1, .5), (2, 1), (3, .8), (4, .5), (5, .5), (6, .3), (7, .25), (9, .15)); o['stall_horn'] = (r(720, reed)*(1+.18*np.sin(2*np.pi*37*t)))[:, None]; o['tone_warn'] = (r(1000, ((1, 1), (3, .25)))*(np.sin(2*np.pi*4*t) > 0))[:, None]; o['tone_over'] = (r(1568, ((1, 1), (2, .3)))*(np.sin(2*np.pi*10*t) > -.2))[:, None]; o['seek'] = (r(780, ((1, 1), (2, .5), (3, .3)))*(.55+.45*np.sin(2*np.pi*24*t)))[:, None]; o['lock'] = (r(1480, ((1, 1), (2, .4), (3, .2))))[:, None]; return o
def gun():
    """a six-barrel cannon fires a hundred shots a second: single shots of the take, set close"""
    x = take('gun'); p = np.abs(x[:, 0]); s = [int(1.075*SR+i*.0815*SR) for i in range(4)]; shots = [onset(x[a:a+int(.07*SR)], .1) for a in s]; n = int(1.2*SR); y = np.zeros((n+SR, 1)); k = 0; i = 0
    while k < n:
        q = rate(shots[i % 4], 1.25+.12*rng.standard_normal()*.5)[:int(.055*SR)]; q = q*np.exp(-np.arange(len(q))/SR/.016)[:, None]; y[k:k+len(q)] += q*(1+.2*rng.standard_normal()); k += int(SR/98*(1+.05*rng.standard_normal())); i += 1
    y[:SR] += y[n:n+SR]*0; return y[int(.1*SR):n]
def grains(x, parts, dur=5., g=.26, over=5):
    """an endless texture out of the good parts of a take: many short overlapping pieces, wrapped round"""
    n = int(dur*SR); G = int(g*SR); w = np.sin(np.linspace(0, np.pi, G))[:, None]; y = np.zeros((n, x.shape[1])); L = [b-a for a, b in parts]
    for i in range(int(dur/g*over)):
        a, b = parts[rng.choice(len(parts), p=np.array(L)/sum(L))]; s = int((a+rng.random()*max(.001, b-a-g*1.05))*SR); q = x[s:s+G]; q = q*(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean())/(np.sqrt((q**2).mean())+1e-6))**.6; k = (int(i*G/over)+int(rng.integers(0, G//over)))%n; m = min(len(q), n-k); y[k:k+m] += (q*w[:len(q)])[:m]; y[:len(q)-m] += (q*w[:len(q)])[m:]
    return y
def fade(x, d): return x*np.exp(-np.arange(len(x))/SR/d)[:, None]
def chirp(r): return mix((onset(take('chirp1')), 0, 1), (fade(rate(take('squeal', .4+.5*r, .9+.5*r), 1.22+.25*r), .05), .004, .9), (fade(rate(take('squeal', 1.2, 1.6), 1.6), .03), .045+.03*r, .4))
def pops():
    p = onset(take('pops'), .1)[:int(.32*SR)]; p = fade(p, .06); return mix((p, 0, 1), (rate(p, 1.35), .075, .5), (rate(p, 1.12), .135, .75), (rate(p, 1.6), .2, .35), (rate(p, 1.25), .3, .5), (rate(p, 1.8), .41, .22))
def bov():
    t = T(.55); f = hiss(.55, 1300, 8000, .15)*(.45+.55*np.sin(2*np.pi*(31*t-14*t*t)))[:, None]; return mix((onset(take('bov')), 0, 1), (f, .015, .35*np.abs(take('bov')).max()/np.abs(f).max()))
def shift(): d = onset(take('door')); return mix((fade(rate(d, 2.3), .035), 0, .8), (fade(rate(onset(take('gear_lock')), 2.1), .03), .035, .9), (hiss(.02, 2500, 9000, .003), 0, .25), (hiss(.02, 2500, 9000, .003), .036, .3))
NEED = {'chirp2': 'chirp1'}
have = lambda n: os.path.exists(f'{SRC}/{NEED.get(n, n)}.mp3')
# name: (pack, loop?, loudness dB, how, stereo). what is not recorded yet is left out, and the game goes on without it
R = {
 'jet_mil': (0, 1, -17, lambda: take('jet_mil', st=True)), 'ab': (0, 1, -15, lambda: take('ab', 3.3, 6.6, True)), 'jet_idle': (0, 1, -20, lambda: take('jet_idle')), 'fan': (0, 1, -18, lambda: take('fan')), 'prop': (0, 1, -18, lambda: take('prop')), 'prop_idle': (0, 1, -20, lambda: take('prop_idle')), 'wind': (0, 1, -20, lambda: take('wind', st=True)), 'cabin': (0, 1, -24, lambda: take('cabin')),
 'gear_move': (0, 1, -24, lambda: take('gear_move')), 'gear_lock': (0, 0, -18, lambda: onset(take('gear_lock'))), 'flap': (0, 1, -25, lambda: take('flap', .3, None)), 'chirp1': (0, 0, -15, lambda: chirp(0)), 'chirp2': (0, 0, -15, lambda: chirp(1)), 'roll': (0, 1, -20, lambda: take('roll')), 'buffet': (0, 1, -18, lambda: take('buffet')), 'sonic': (0, 0, -9, lambda: mix((onset(take('sonic', 0, .78)), 0, 1), (onset(take('sonic', .8, None)), .13, .9))),
 'squeal': (0, 1, -17, lambda: grains(take('squeal'), [(.12, 2.85)], 4., .5, 4)), 'road': (0, 1, -22, lambda: take('road', st=True)), 'gravel': (0, 1, -19, lambda: grains(take('gravel'), [(.02, .72), (4.55, 5.95)])), 'scrape': (0, 1, -16, lambda: grains(take('scrape'), [(.05, 1.55), (2.0, 3.95)])), 'thump': (0, 0, -16, lambda: onset(take('thump'))), 'bump1': (0, 0, -16, lambda: onset(take('bump1'))), 'shift': (0, 0, -20, shift), 'bov': (0, 0, -20, bov), 'pops': (0, 0, -15, pops), 'horn': (0, 1, -14, lambda: take('horn', .62, 1.46)), 'start_car': (0, 0, -17, lambda: ends(onset(take('start_car', 0, 2.5)), .002, 1.1)), 'door': (0, 0, -18, lambda: onset(take('door'))),
 'crash1': (0, 0, -10, lambda: onset(take('crash1'))), 'crash2': (0, 0, -8, lambda: onset(take('crash2'))), 'glass': (0, 0, -14, lambda: onset(take('glass'))), 'splash': (0, 0, -12, lambda: onset(take('splash', st=True))), 'boom1': (0, 0, -7, lambda: onset(take('boom1', 0, 8, True))), 'fire': (1, 1, -20, lambda: take('fire')), 'flyby': (1, 0, -12, lambda: take('flyby', .5, None, True)), 'boom2': (1, 0, -7, lambda: onset(take('boom2', st=True))), 'boom_far': (1, 0, -14, lambda: onset(take('boom_far', st=True))), 'missile': (1, 0, -11, lambda: onset(take('missile', st=True))), 'gun': (1, 1, -11, gun), 'city': (1, 1, -26, lambda: grains(take('city', st=True), [(.1, 3.75), (6.2, 8.1)], 9., 1.5, 3)), 'sea': (1, 1, -24, lambda: take('sea', st=True)), 'woods': (1, 1, -26, lambda: filt(take('woods', st=True), 240)), 'night': (1, 1, -28, lambda: filt(take('night', st=True), 1100)),
}
def music(n, a, bars, bpm, lift=0.):
    """title music: plays from the top, then repeats from bar a for `bars` bars. The seam is a crossfade between two places of the same phase"""
    with tempfile.TemporaryDirectory() as d: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{SRC}/{n}.mp3', '-ar', str(SR), d+'/a.wav'], check=True); x, _ = sf.read(d+'/a.wav', always_2d=True)
    x = filt(x, 38); x = x-.5*filt(x, None, 85, 1)+.55*filt(x, 2600, None, 1)      # less sub bass, which small speakers cannot give back, and more air
    B = 240/bpm; s0 = a*B; N0 = bars*B*SR; F = int(.25*SR); i0 = int(s0*SR); ref = x[i0-F:i0].mean(1); best = (-9, 0)
    for k in range(-1200, 1201, 3):
        i1 = int(i0+N0)+k; b = x[i1-F:i1].mean(1); c = float((ref*b).sum()/np.sqrt((ref**2).sum()*(b**2).sum()+1e-12)); best = max(best, (c, k))
    i1 = int(i0+N0)+best[1]; m = int(.12*SR); w = np.linspace(0, 1, F)[:, None]; y = np.vstack([x[:i1-F], x[i1-F:i1]*np.cos(w*np.pi/2)+x[i0-F:i0]*np.sin(w*np.pi/2), x[i0:i0+m]]); g = np.ones(len(y)); k = int((s0-1.2)*SR); g[:k] = 10**(lift/20); e = int(1.2*SR); g[k:k+e] = 10**(np.linspace(lift, 0, e)/20); y = level(y*g[:, None], -15)
    with tempfile.TemporaryDirectory() as d: sf.write(d+'/a.wav', y, SR, subtype='PCM_24'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', d+'/a.wav', '-c:a', 'libmp3lame', '-b:a', '112k', f'{OUT}/mus0.mp3'], check=True)
    print(f'music {len(y)/SR:.1f}s loop {s0:.3f}..{i1/SR:.3f} match {best[0]:.2f}', os.path.getsize(f'{OUT}/mus0.mp3')//1024, 'KB'); return [round(i0/SR, 5), round(i1/SR, 5)]
packs = [[], []]; rep = []; mus = music('music', 8, 16, 104, 4.) if have('music') else 0
def enc(x, lp):
    st = x.shape[1] == 2; br = (112 if st else 72) if lp else (112 if st else 72)
    with tempfile.TemporaryDirectory() as d: sf.write(d+'/a.wav', x, SR, subtype='PCM_24'); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', d+'/a.wav', '-c:a', 'libmp3lame', '-b:a', f'{br}k', '-ar', str(SR), d+'/a.mp3'], check=True); return open(d+'/a.mp3', 'rb').read()
def put(p, n, lp, db, x):
    c = 0
    if lp:
        y, c = loop(filt(x, 25), min(.35, len(x)/SR*.2)); y = level(y, db); m = int(.07*SR); z = np.vstack([y[-m:], y, y[:m]]); s = [round(.07, 5), round(.07+len(y)/SR, 6)]
    else: z = level(ends(filt(x, 25)), db); s = 0
    b = enc(z, lp); packs[p].append(({'n': n, 's': s}, b)); rep.append(f"{n:11s} {'loop' if lp else 'shot'} {len(z)/SR:5.2f}s {len(b)/1024:5.0f} KB  match {c}")
for n, (p, lp, db, f) in R.items():
    if have(n): put(p, n, lp, db, f())
for n, x in ui().items(): put(0, n, 0, {'ui_tick': -24, 'ui_go': -15, 'ui_wipe': -19, 'ui_done': -17, 'ui_up': -17}.get(n, -20), x)
put(0, 'whine', 1, -24, whine())
for n, x in tones().items(): put(0, n, 1, -19, x)
for i, p in enumerate(packs):
    o = 0; M = []
    for m, b in p: M.append({**m, 'o': o, 'l': len(b)}); o += len(b)
    json.dump({'m': M, **({'mus': mus} if i == 0 and mus else {}), 'd': base64.b64encode(b''.join(b for _, b in p)).decode()}, open(f'{OUT}/snd{i}.json', 'w'), separators=(',', ':'))
print('\n'.join(rep)); print([round(os.path.getsize(f'{OUT}/snd{i}.json')/1e6, 2) for i in (0, 1)], 'MB')
