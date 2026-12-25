"""score.py out.wav [part]   The film's theme, from single recorded notes of real instruments.
The letter's sentence is a melody that falls and closes on its key note: a full stop. The four syllables that are added to it (나-만-빼-고, 천-천-히-와) are four notes that rise and stay open: a comma."""
import os, sys, re, json, subprocess, numpy as np
from scipy.signal import resample, fftconvolve, butter, sosfilt, sosfiltfilt
SR = 48000; R = '/tmp/claude-0/s/673020358756/scratchpad/assets/'; N = {'C': 0, 'Cs': 1, 'C#': 1, 'D': 2, 'Ds': 3, 'D#': 3, 'E': 4, 'F': 5, 'Fs': 6, 'F#': 6, 'G': 7, 'Gs': 8, 'G#': 8, 'A': 9, 'As': 10, 'A#': 10, 'B': 11}
midi = lambda n: (lambda m: N[m[1]] + 12 * (int(m[2]) + 1))(re.match(r'([A-G][s#]?)(-?\d)', n)); hz = lambda m: 440. * 2 ** ((m - 69) / 12)


def bend(x, r):
    """Play a recording r times as fast (cubic interpolation, high tones removed first when it is played up)."""
    from scipy.ndimage import map_coordinates
    x = sosfilt(butter(4, SR * .46 / r, fs=SR, output='sos'), x, axis=0) if r > 1.06 else x; t = np.arange(0, len(x) - 2, r)[None]; return np.stack([map_coordinates(x[:, c], t, order=3, mode='nearest') for c in (0, 1)], 1)


def read(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True).stdout, np.float32).reshape(-1, 2).astype(np.float64)


def pitch(x, f0):
    """How far a recording is from the note it is named after, in semitones."""
    y = x.mean(1)[int(.35 * SR):int(1.6 * SR)]
    if len(y) < 8000: return 0.
    y = y * np.hanning(len(y)); S = np.abs(np.fft.rfft(y, 1 << 19)); f = np.arange(len(S)) * SR / (1 << 19); best, arg = -1, 0.
    for c in np.arange(-14, 14.01, .02):
        g = f0 * 2 ** (c / 12); v = sum(S[int(round(g * h * (1 << 19) / SR))] / h ** .6 for h in range(1, 7) if g * h < SR / 2.2); v *= np.exp(-(c / 9) ** 2)
        if v > best: best, arg = v, c
    return arg


class Inst:
    def __init__(s, pat, tune=True, gain=1.):
        d, r = os.path.split(pat); s.f = {}; s.c = {}; s.tune = tune; s.gain = gain
        for q in sorted(os.listdir(R + d)):
            m = re.fullmatch(r, q)
            if m: s.f[midi(m[1])] = R + d + '/' + q
        s.cache = R + '../work/audio/tune.json'; os.makedirs(os.path.dirname(s.cache), exist_ok=True)

    def raw(s, m):
        k = min(s.f, key=lambda q: (abs(q - m), q))
        if k not in s.c:
            x = read(s.f[k]); e = np.abs(x).max(1); i = max(0, int(np.argmax(e > e.max() * .02)) - 240); x = x[i:]; t = {}
            if s.tune:
                t = json.load(open(s.cache)) if os.path.exists(s.cache) else {}
                if s.f[k] not in t: t[s.f[k]] = float(pitch(x, hz(k))); json.dump(t, open(s.cache, 'w'))
            b = x[int(.15 * SR):int(2.5 * SR)]; s.c[k] = (x / (np.sqrt((b ** 2).mean()) + 1e-9) * .1, t.get(s.f[k], 0.))
        return k, *s.c[k]

    def note(s, m, dur, vel=.6, attack=.004, release=.3, detune=0., offset=0., hold=False, bright=None):
        """One note of dur seconds; held instruments are lengthened by a cross-faded loop."""
        k, x, off = s.raw(m); r = 2 ** ((m + detune - k - off) / 12); x = x[int(offset * SR):]; need = int((dur + release) * SR * r) + 2000
        if hold and len(x) < need:
            a, b = int(len(x) * .30), int(len(x) * .72); L, X = b - a, int((b - a) * .35); w = np.sin(np.linspace(0, np.pi / 2, X))[:, None]; y = x[:b].copy()
            while len(y) < need: y[-X:] = y[-X:] * w[::-1] + x[a - X:a] * w; y = np.concatenate([y, x[a:b]])
            x = y
        x = x[:need]; y = bend(x, r); n = int((dur + release) * SR); y = y[:n]; t = np.arange(len(y)) / SR; e = np.clip(t / attack, 0, 1) ** .7 if attack > .03 else np.clip(t / attack, 0, 1); e = e * np.where(t > dur, np.cos(np.clip((t - dur) / release, 0, 1) * np.pi / 2) ** 2, 1.); y = y * e[:, None]
        if bright: y = sosfilt(butter(2, min(bright, SR * .45), fs=SR, output='sos'), y, axis=0)
        return y * vel * s.gain


def hall(rt=3.0, pre=.028, seed=3):
    """A room as a decaying noise, the high tones dying first."""
    r = np.random.default_rng(seed); n = int((rt * 1.25 + pre) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2)); ed = [60, 250, 700, 1800, 4200, 9000, 16000]; k = [1.15, 1.12, 1., .80, .52, .30]
    for i in range(6): out += sosfilt(butter(2, [ed[i], ed[i + 1]], 'band', fs=SR, output='sos'), r.standard_normal((n, 2)), axis=0) * (10 ** (-3 * t / (rt * k[i])))[:, None] * [1.05, 1., .95, .85, .7, .5][i]
    out *= np.clip(t / .05, 0, 1)[:, None] ** .5; out = np.concatenate([np.zeros((int(pre * SR), 2)), out])
    for d, g in ((.013, .5), (.019, -.42), (.031, .36), (.043, -.3), (.057, .24)): out[int(d * SR), r.integers(0, 2)] += g * 9
    return out / np.sqrt((out ** 2).sum(0)).max()


class Score:
    def __init__(s, length, bpm, slow=()):
        """slow: (bar, factor) = the beat stretches towards that bar line"""
        s.n = int(length * SR); s.dry, s.wet = np.zeros((s.n, 2)), np.zeros((s.n, 2)); b = np.arange(0, 1200, .125); f = np.ones_like(b)
        for bar, k, w in slow: f += (k - 1) * np.exp(-((b - (bar - 1) * 4 + .6) / w) ** 2) * (b < (bar - 1) * 4 + .4)
        s.t = np.concatenate([[0], np.cumsum(f * .125 * 60 / bpm)]); s.b = np.concatenate([b, [b[-1] + .125]]); s.r = np.random.default_rng(11)

    def at(s, bar, beat): return float(np.interp((bar - 1) * 4 + beat - 1, s.b, s.t))

    def add(s, y, t, pan=0., send=.35):
        i = int(max(0, t) * SR); y = y[:max(0, s.n - i)]; g = np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.414; z = y * g; s.dry[i:i + len(z)] += z; s.wet[i:i + len(z)] += z * send

    def piano(s, I, bar, beat, notes, dur, vel, pan=0., send=.30, loose=.012, roll=0.):
        t0, t1 = s.at(bar, beat), s.at(bar, beat + dur)
        for j, m in enumerate(np.atleast_1d(notes)): v = vel * s.r.uniform(.93, 1.05); s.add(I(m, v).note(m, t1 - t0, v, .002, .55, bright=1800 + 9000 * v), t0 + s.r.normal(0, loose) + roll * j, pan + (m - 62) / 90, send)

    def bow(s, I, bar, beat, notes, dur, vel, pan=0., spread=.35, voices=3, attack=.7, release=.9, send=.5, bright=None):
        """A section: every player a little apart in time, pitch and place."""
        t0, t1 = s.at(bar, beat), s.at(bar, beat + dur)
        for m in np.atleast_1d(notes):
            for v in range(voices): d = s.r.normal(0, .045) if voices > 1 else 0.; s.add(I.note(m, t1 - t0 + s.r.uniform(-.03, .05), vel / voices ** .5, attack * s.r.uniform(.85, 1.15), release, d, s.r.uniform(0, .25) if voices > 1 else 0., True, bright), t0 + (s.r.uniform(0, .05) if voices > 1 else 0.), pan + (v / max(voices - 1, 1) - .5) * 2 * spread if voices > 1 else pan, send)

    def master(s, out, level=-17.):
        ir = hall(); w = np.stack([fftconvolve(s.wet[:, c], ir[:, c])[:s.n] for c in (0, 1)], 1); x = s.dry * .82 + w * .55; x = sosfiltfilt(butter(2, 28, 'high', fs=SR, output='sos'), x, axis=0); k = np.sqrt((x ** 2).mean(1)); win = int(.4 * SR); p = np.sqrt(np.convolve(k ** 2, np.ones(win) / win, 'same')); x *= 10 ** (level / 20) / np.percentile(p, 90); a = np.abs(x).max(); x = np.where(np.abs(x) > .7, np.sign(x) * (.7 + .28 * np.tanh((np.abs(x) - .7) / .28)), x); q = int(2.5 * SR); x[-q:] *= np.linspace(1, 0, q)[:, None] ** 2; subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'pcm_s24le', out], input=x.astype(np.float32).tobytes(), check=True); print(out, 'seconds', round(s.n / SR, 1), 'peak before limiter', round(float(a), 2), flush=True)


m = midi


def theme(out):
    P4, P8, P10 = (Inst(f'_audio-samples_piano-velocity{v}/package/audio/([A-G]#?\\d)v{v}\\.ogg', False) for v in (4, 8, 10)); piano = lambda n, v: P4 if v < .42 else (P8 if v < .72 else P10)
    ce, vi, cb, ho, ha = (Inst(f'inst/{k}/package/([A-G]s?\\d)\\.mp3') for k in ('cello', 'violin', 'contrabass', 'french-horn', 'harp')); s = Score(150, 60, slow=((3, 1.15, 2.), (7, 1.10, 1.6), (11, 1.45, 2.2), (13, 1.25, 1.5), (21, 1.22, 1.8), (29, 1.5, 2.6), (32, 1.4, 2.))); p = lambda *a, **k: s.piano(piano, *a, **k); q = lambda l: [midi(k) for k in l.split()]
    # the stop: one low note, and the space after it
    for b in (1, 2): p(b, 1, q('B1 B2'), 4, .30 if b == 1 else .24, send=.55)
    s.bow(vi, 1, 1, q('B5'), 9.5, .055, .2, voices=2, attack=3.5, release=3., bright=5000)
    # the letter: a sentence that falls and ends
    tune = [(3, 1, 'F#4', 1.5), (3, 2.5, 'G4', .5), (3, 3, 'F#4', 1), (3, 4, 'D4', 1), (4, 1, 'E4', 2), (4, 3, 'C#4', 2), (5, 1, 'D4', 1.5), (5, 2.5, 'E4', .5), (5, 3, 'D4', 1), (5, 4, 'B3', 1), (6, 1, 'A3', 3), (7, 1, 'B3', 1.5), (7, 2.5, 'C#4', .5), (7, 3, 'D4', 1), (7, 4, 'F#4', 1), (8, 1, 'E4', 3), (8, 4, 'D4', 1), (9, 1, 'C#4', 1.5), (9, 2.5, 'B3', .5), (9, 3, 'A#3', 1), (9, 4, 'C#4', 1), (10, 1, 'B3', 4)]
    for b, t, n, d in tune: p(b, t, q(n), d + .3, .38 + (.05 if n in ('F#4', 'G4') else 0), .05, send=.38)
    left = {3: 'B2 F#3 B3 F#3', 4: 'A2 E3 A3 E3', 5: 'G2 D3 G3 D3', 6: 'F#2 D3 F#3 D3', 7: 'E2 B2 G3 B2', 8: 'A2 E3 G3 E3', 9: 'F#2 C#3 E3 C#3', 10: 'B1 F#2 B2 -'}
    for b, l in left.items(): [p(b, 1 + j, q(n), 4 - j if j == 0 else 1.6, .24 - .02 * j, -.1, send=.35) for j, n in enumerate(l.split()) if n != '-']
    for b, n in ((7, 'G2 E3'), (8, 'A2 E3'), (9, 'F#2 C#3'), (10, 'B2 F#3')): s.bow(ce, b, 1, q(n), 4.1, .10, .25, voices=2, attack=1.1, release=1.2, bright=2600)
    # a breath; then four notes, alone, and they do not close
    four = lambda b, o, v, last=5.: [p(b, 1 + j, q(n), d, v * (1. if j < 3 else 1.12), .04, send=.45) for j, (n, d) in enumerate(((f'F#{o}', 1.05), (f'F#{o}', 1.05), (f'E{o}', 1.05), (f'A{o}', last)))]
    four(11, 4, .38); s.bow(ce, 11, 4, q('G2 D3 B3'), 5.4, .115, .2, voices=3, attack=2.2, release=1.4, bright=2400); s.bow(vi, 11, 4, q('F#4 D5'), 5.4, .075, -.3, voices=3, attack=2.6, release=1.4, bright=3800)
    # the same sentence in the light: it goes on
    ch = {13: ('D2', 'D3 A3 D4 F#4'), 14: ('C#2', 'C#3 A3 C#4 E4'), 15: ('B1', 'B2 F#3 B3 D4'), 16: ('F#2', 'F#3 A3 C#4 E4'), 17: ('G1', 'G2 D3 G3 B3'), 18: ('F#2', 'F#2 D3 A3 D4'), 19: ('E2', 'E3 B3 D4 G4'), 20: ('A1', 'A2 E3 A3 D4')}
    for b, (r, c) in ch.items(): c_ = q(c); p(b, 1, q(r), 4.2, .34, -.15); [p(b, 1 + j * .5, [c_[(0, 1, 2, 3, 2, 1, 2, 1)[j]]], 1.2, .27 + .03 * (j % 4 == 0), -.05, send=.35) for j in range(1, 8)]; s.bow(cb, b, 1, q(r), 4.15, .15, .1, voices=1, attack=.6, release=.7, bright=900); s.bow(vi, b, 1, [k for k in c_[1:] if k >= 55], 4.2, .062, -.35, voices=2, attack=1., release=1.1, bright=3600); s.piano(lambda n, v: ha, b, 1, [c_[0]], 3, .10, .4, send=.5)
    song = [(13, 1, 'A3', 1.5), (13, 2.5, 'B3', .5), (13, 3, 'A3', 1), (13, 4, 'F#3', 1), (14, 1, 'G3', 2), (14, 3, 'E3', 2), (15, 1, 'F#3', 1.5), (15, 2.5, 'G3', .5), (15, 3, 'F#3', 1), (15, 4, 'D3', 1), (16, 1, 'E3', 4), (17, 1, 'D3', 1.5), (17, 2.5, 'E3', .5), (17, 3, 'F#3', 1), (17, 4, 'A3', 1), (18, 1, 'A3', 3), (18, 4, 'F#3', 1), (19, 1, 'G3', 1.5), (19, 2.5, 'F#3', .5), (19, 3, 'E3', 1), (19, 4, 'G3', 1), (20, 1, 'E3', 4)]
    for b, t, n, d in song: s.bow(ce, b, t, q(n), d + .06, .30, .12, voices=1, attack=.11 if d < 1.2 else .2, release=.28, send=.45, bright=5200)
    # everyone: the four notes, higher each time
    big = [(21, ('F#5', 'F#5', 'E5', 'A5'), ('G1', 'G2 D3 B3 D4'), ('A1', 'A2 E3 C#4 E4')), (23, ('F#5', 'F#5', 'E5', 'B5'), ('B1', 'B2 F#3 B3 D4'), ('G1', 'G2 D3 B3 D4')), (25, ('F#5', 'F#5', 'G5', 'A5'), ('F#2', 'F#2 D3 A3 D4'), ('G1', 'G2 D3 B3 E4')), (27, ('F#5', 'E5', 'D5', 'E5'), ('E2', 'E2 B2 G3 D4'), ('A1', 'A2 E3 A3 C#4'))]
    for b, mel, c1, c2 in big:
        v = {21: .26, 23: .33, 25: .41, 27: .30}[b]
        for j, n in enumerate(mel): d = 1.04 if j < 3 else 5.05; s.bow(vi, b, 1 + j, q(n), d, v, -.3, voices=4, attack=.16 if j < 3 else .3, release=.35 if j < 3 else .9, send=.55, bright=7500); s.bow(vi, b, 1 + j, [midi(n) - 12], d, v * .75, -.1, voices=3, attack=.18, release=.4, send=.5, bright=5200)
        for bb, (r, c) in ((b, c1), (b + 1, c2)): c_ = q(c); s.bow(cb, bb, 1, q(r), 4.15, .26, .15, voices=2, attack=.45, release=.7, bright=1100); s.bow(ce, bb, 1, c_[:3], 4.15, .15 + v * .25, .35, voices=3, attack=.6, release=.8, bright=3800); s.bow(ho, bb, 1, c_[2:], 4.1, .10 + v * .3, .05, voices=2, attack=.7, release=.9, send=.6, bright=2600); p(bb, 1, [midi(r), midi(r) + 12], 4.2, .52, -.1); [p(bb, 1 + j * .5, [c_[(0, 1, 2, 3, 3, 2, 1, 2)[j]] + (12 if j in (3, 4) else 0)], 1.1, .40, 0., send=.35) for j in range(1, 8)]; [s.piano(lambda n, w: ha, bb, 1 + j * .25, [k + 12], 2.5, .10, .45, send=.5) for j, k in enumerate(c_)]
    # and then one hand at the piano again. It waits.
    four(29, 4, .34, 9.); p(29, 1, q('D2 A2 D3'), 3.4, .24, -.1, send=.45, roll=.05); p(29, 4, q('G1 D3 B3'), 9., .27, -.1, send=.5, roll=.07); s.bow(vi, 29, 4, q('D5 A5'), 9.5, .038, .2, voices=2, attack=3., release=4.5, bright=4200); s.bow(ce, 29, 4, q('G2 D3'), 8.5, .06, 0., voices=2, attack=2.6, release=4., bright=1800)
    s.n = min(s.n, int((s.at(32, 1) + 5.5) * SR)); s.dry, s.wet = s.dry[:s.n], s.wet[:s.n]; s.master(out)


if __name__ == '__main__': theme(sys.argv[1])
