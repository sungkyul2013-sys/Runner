"""Procedural score + sound effects, synthesised with numpy only (no samples).

Timeline (24 fps, hard cuts):  S1 0-3.0 s | S2 3.0-6.5 | S3 6.5-10.5 | S4 10.5-14.5 | S5 14.5-18.5 | S6 18.5-23.0 | S7 23.0-27.5 | title 27.5-31.0
Key hits are tied to picture: leap take-off 8.375 s, landing 9.67 s, arm tears off 12.63 s, seed released 16.9 s,
power-down 17.7 s, sprout 19.0 s, sun breaks 21.0 s, eye re-opens 26.6 s.

    python score.py [out.wav]
"""
import math
import sys
import wave

import numpy as np

SR = 48000
DUR = 31.5
N = int(SR * DUR)
RNG = np.random.default_rng(11)

# ---- time warp: the main film (shots 1-7) was re-timed (src/retime.py), so every cue is placed through TW(old_seconds) -> new_seconds and
# sustained layers get their duration through DW(t0, d).  Identity unless RETIME is switched on (score_full does).
RETIME = False
_OLD_START = (0.0, 3.0, 6.5, 10.5, 14.5, 18.5, 23.0, 27.5)       # shot 1..7 starts in the original cut (seconds)
_OLD_N = (72, 84, 96, 96, 96, 108, 108)


def _rt():
    import importlib.util
    import os
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'src', 'retime.py')
    sp = importlib.util.spec_from_file_location('retime', p)
    m = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(m)
    return m


def TW(t):
    if not RETIME:
        return t
    m = _rt()
    cum = 0.0
    news = []
    for k, n in enumerate(_OLD_N):
        news.append(cum)
        cum += m.out_len(k + 1, n) / 24.0
    if t >= _OLD_START[-1]:
        return t + (cum - _OLD_START[-1])
    if t <= 0:
        return t
    k = max(i for i in range(7) if _OLD_START[i] <= t)
    pts, _ = m.knots(k + 1, _OLD_N[k])
    a = 1.0 + (t - _OLD_START[k]) * 24.0
    return news[k] + (m._map(a, pts) - 1.0) / 24.0


def DW(t0, d):
    return TW(t0 + d) - TW(t0)


# ----------------------------------------------------------------------------------------------- basics
def T(d):
    return np.arange(int(d * SR)) / SR


def hz(note):                      # MIDI -> Hz
    return 440.0 * 2 ** ((note - 69) / 12.0)


def adsr(n, a, d, s, r):
    e = np.ones(n)
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    na = min(na, n)
    e[:na] = np.linspace(0, 1, na, endpoint=False) ** 1.5 if na else e[:0]
    if nd and na + nd < n:
        e[na:na + nd] = np.linspace(1, s, nd)
        e[na + nd:] = s
    elif na < n:
        e[na:] = np.linspace(1, s, n - na)
    if nr and nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def lowpass(x, fc, order=2.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X / (1 + (f / fc) ** (2 * order)), len(x))


def highpass(x, fc, order=2.0):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    r = (f / fc) ** (2 * order)
    return np.fft.irfft(X * r / (1 + r), len(x))


def bandpass(x, lo, hi):
    return highpass(lowpass(x, hi), lo)


def noise(d):
    return RNG.standard_normal(int(d * SR))


def saw(f, t, harm=14, detune=0.0):
    out = np.zeros_like(t)
    for k in range(1, harm + 1):
        if f * k * (1 + detune) > SR * 0.45:
            break
        out += np.sin(2 * np.pi * f * k * (1 + detune) * t + k) / k
    return out * 0.55


def pluck(f, d, bright=1.0, hard=0.0):
    t = T(d)
    out = np.zeros_like(t)
    for k in range(1, 12):
        if f * k > SR * 0.45:
            break
        out += np.sin(2 * np.pi * f * k * t) / (k ** (1.0 + 0.5 / max(bright, 0.2))) * np.exp(-t * (2.2 + 1.1 * k) / (0.6 + d * 0.35))
    if hard:
        out += hard * bandpass(noise(d), 800, 6000) * np.exp(-t * 90)
    return out * adsr(len(t), 0.003, 0.0, 1.0, 0.05)


def bell(f, d, amp=1.0):
    t = T(d)
    out = np.zeros_like(t)
    for r, a, dec in ((1.0, 1.0, 1.1), (2.0, 0.55, 1.6), (2.76, 0.35, 2.2), (5.4, 0.18, 3.2), (8.93, 0.08, 4.5)):
        out += a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * dec * (3.5 / d + 0.6))
    return out * amp * adsr(len(t), 0.002, 0.0, 1.0, 0.04)


def pad(freqs, d, a=1.2, r=1.5, cutoff=1800.0, spread=0.0035):
    t = T(d)
    out = np.zeros_like(t)
    for f in freqs:
        for dt in (-spread, 0.0, spread):
            out += saw(f, t, 10, dt)
    out = lowpass(out, cutoff, 2.0)
    return out / (len(freqs) * 3) * adsr(len(t), a, 0.0, 1.0, r)


def thump(f0, f1, d, drive=1.0):
    t = T(d)
    f = f1 + (f0 - f1) * np.exp(-t * 18)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.tanh(np.sin(ph) * (1 + drive)) * np.exp(-t * (7 + 20 / d * 0.1)) * adsr(len(t), 0.001, 0, 1, 0.02)


class Mix:
    def __init__(self):
        self.L = np.zeros(N)
        self.R = np.zeros(N)
        self.wL = np.zeros(N)
        self.wR = np.zeros(N)       # reverb send

    def add(self, sig, t0, gain=1.0, pan=0.0, send=0.0):
        i0 = int(t0 * SR)
        if i0 >= N or i0 + len(sig) <= 0:
            return
        s0 = max(0, -i0)
        i0 = max(0, i0)
        s = sig[s0:s0 + N - i0]
        a = (pan + 1) * math.pi / 4
        gl, gr = math.cos(a) * gain, math.sin(a) * gain
        self.L[i0:i0 + len(s)] += s * gl
        self.R[i0:i0 + len(s)] += s * gr
        if send:
            self.wL[i0:i0 + len(s)] += s * gl * send
            self.wR[i0:i0 + len(s)] += s * gr * send

    def env(self, shape):
        """Apply a gain curve (len N) to the dry mix"""
        self.L *= shape
        self.R *= shape


def reverb_ir(rt60, seed):
    r = np.random.default_rng(seed)
    n = int(rt60 * SR)
    t = np.arange(n) / SR
    ir = r.standard_normal(n) * np.exp(-t * 6.9 / rt60)
    ir = lowpass(ir, 6500.0, 1.5) * (1 - np.exp(-t * 80))
    return ir / np.sqrt(np.sum(ir ** 2))


def fconv(x, ir):
    n = len(x) + len(ir)
    m = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, m) * np.fft.rfft(ir, m), m)[:len(x)]


def curve(points, n=None):
    """Piecewise-linear gain curve from [(sec, gain), ...] sampled over the whole film"""
    n = N if n is None else n
    xs = [p[0] * SR for p in points]
    ys = [p[1] for p in points]
    return np.interp(np.arange(n), xs, ys)


# ----------------------------------------------------------------------------------------------- the piece
def build():
    M = Mix()
    _add0 = M.add
    M.add = lambda sig, t0, gain=1.0, pan=0.0, send=0.0: _add0(sig, TW(t0), gain, pan, send)
    beat = 0.5                                   # 120 bpm grid for the tense middle
    # --- chords (MIDI): Dm-ish dead world, then B minor / G / D / A for the warm part
    Dm = [38, 45, 53, 57]
    Bm = [47, 54, 59, 62, 66]
    G = [43, 50, 55, 59, 62]
    D = [50, 57, 62, 66, 69]
    A = [45, 52, 57, 61, 64]

    # ======================================================================= S1-S2  the dead world
    M.add(pad([hz(n) for n in (38, 45, 50)], DW(0.0, 7.0), 2.5, 2.5, 700.0), 0.0, 0.34, 0.0, 0.5)
    M.add(pad([hz(n) for n in (38, 41, 45, 50)], DW(3.0, 5.0), 1.5, 2.0, 900.0), 3.0, 0.22, 0.0, 0.5)
    for i, (t0, n) in enumerate(((0.9, 74), (1.9, 69), (2.6, 65), (3.6, 62))):          # lonely glass motif
        M.add(bell(hz(n), 3.2, 0.55), t0, 0.28, -0.35 + 0.2 * i, 0.9)
    # footfall pulse of the courier (S2-S3)
    for k in range(int((10.5 - 3.0) / 0.35)):
        t0 = 3.0 + k * 0.35
        g = (0.30 if k % 2 == 0 else 0.22) * min(1.0, (t0 - 3.0) / 1.0)
        M.add(thump(90, 48, 0.18, 0.8), t0, g, -0.1 if k % 2 else 0.1, 0.1)
        M.add(bandpass(noise(0.05), 400, 2400) * np.exp(-T(0.05) * 70), t0, 0.05, 0.0, 0.1)

    # ======================================================================= S3  storm and the leap (6.5 - 10.5)
    for k in range(int((12.6 - 6.5) / (beat / 2))):
        t0 = 6.5 + k * beat / 2
        note = (38, 38, 41, 38, 36, 38, 41, 43)[k % 8]
        e = min(1.0, (t0 - 6.5) / 2.5)
        M.add(lowpass(saw(hz(note), T(0.24), 12), 420 + 1400 * e) * adsr(int(0.24 * SR), 0.004, 0.0, 1.0, 0.1), t0, 0.20 + 0.12 * e, 0.0, 0.25)
    for k in range(int((12.6 - 6.9) / beat)):                                           # deep pulse, snare-ish noise on 2 & 4
        t0 = 6.9 + k * beat
        M.add(thump(70, 38, 0.35, 1.5), t0, 0.5, 0.0, 0.15)
        if k % 2:
            M.add(bandpass(noise(0.22), 700, 5000) * np.exp(-T(0.22) * 20), t0 + 0.0, 0.16, 0.2, 0.5)
    M.add(pad([hz(n) for n in (50, 53, 57, 62)], DW(6.5, 6.5), 3.0, 0.4, 2200.0), 6.5, 0.20, 0.0, 0.5)
    # riser into the leap
    d_rs = DW(6.5, 1.9)
    rs = bandpass(noise(d_rs), 400, 6000) * np.linspace(0, 1, int(d_rs * SR)) ** 2.5
    M.add(rs, 6.5, 0.22, 0.0, 0.4)
    M.add(highpass(noise(0.9), 300) * np.concatenate([np.linspace(0, 1, int(0.5 * SR)), np.linspace(1, 0, int(0.4 * SR))]), 8.0, 0.14, 0.0, 0.3)
    # take-off hit & landing impact
    M.add(thump(110, 40, 1.4, 2.0), 8.375, 0.9, 0.0, 0.3)
    M.add(bandpass(noise(1.0), 80, 1800) * np.exp(-T(1.0) * 5), 8.375, 0.22, 0.0, 0.4)
    M.add(thump(85, 30, 1.8, 2.5), 9.67, 1.0, 0.0, 0.35)
    M.add(bandpass(noise(1.4), 60, 3000) * np.exp(-T(1.4) * 4), 9.67, 0.38, 0.0, 0.5)
    for k in range(40):                                                                   # debris pattering
        M.add(bandpass(noise(0.03), 600, 5000) * np.exp(-T(0.03) * 120), 9.8 + RNG.random() * 0.9, 0.03 + RNG.random() * 0.04, RNG.uniform(-0.8, 0.8), 0.2)

    # ======================================================================= S4  climb and the torn arm (10.5 - 14.5)
    M.add(pad([hz(n) for n in (38, 45, 50, 53)], DW(10.5, 2.2), 0.6, 0.15, 1100.0), 10.5, 0.24, 0.0, 0.5)
    TEAR = 12.625
    M.add(np.concatenate([np.zeros(10), highpass(noise(0.12), 1500) * np.exp(-T(0.12) * 38)]), TEAR - 0.01, 0.5, 0.2, 0.4)    # snap
    t = T(1.4)
    M.add(np.sin(2 * np.pi * 1180 * t + 6 * np.sin(2 * np.pi * 260 * t)) * np.exp(-t * 7) * adsr(len(t), 0.001, 0, 1, 0.1), TEAR, 0.22, 0.3, 0.7)   # ringing metal
    M.add(thump(120, 34, 1.6, 3.0), TEAR, 0.95, 0.0, 0.3)
    for k in range(34):                                                                   # sparks crackle
        M.add(highpass(noise(0.02), 2500) * np.exp(-T(0.02) * 160), TEAR + 0.03 + k * RNG.uniform(0.012, 0.03), RNG.uniform(0.05, 0.15), RNG.uniform(-1, 1), 0.3)
    t = T(0.9)
    M.add(np.sin(2 * np.pi * np.cumsum(3600 * np.exp(-t * 3.2)) / SR) * np.exp(-t * 4) * 0.12, TEAR + 0.05, 1.0, 0.1, 0.8)        # electrical whine falling away
    M.add(bell(hz(62), 3.8, 0.7), TEAR + 0.9, 0.2, 0.0, 0.9)                                                                        # a sad note after the silence
    M.add(bell(hz(57), 3.8, 0.7), TEAR + 1.5, 0.17, 0.0, 0.9)

    # ======================================================================= S5  planting (14.5 - 18.5)
    for k, (t0, ch) in enumerate(((14.5, Bm), (16.0, G), (17.2, D))):
        M.add(pad([hz(n) for n in ch], DW(t0, 2.8), 0.8, 1.4, 1500.0), t0, 0.17 + 0.03 * k, 0.0, 0.7)
    arp = ((14.6, 59), (15.1, 62), (15.6, 66), (16.1, 62), (16.6, 67), (17.0, 71), (17.4, 74))
    for t0, n in arp:
        M.add(pluck(hz(n), 1.8, 0.9, 0.1), t0, 0.25, RNG.uniform(-0.4, 0.4), 0.8)
    M.add(bell(hz(86), 4.0, 0.8), 16.04, 0.20, 0.0, 0.9)                                                 # the seed leaves the chest
    for k in range(10):                                                                  # motes streaming
        M.add(bell(hz(81 + (k * 5) % 12), 1.6, 0.4), 16.1 + k * 0.1, 0.07, RNG.uniform(-0.7, 0.7), 0.9)
    # heartbeat that slows and stops
    for k, tb in enumerate((14.6, 15.5, 16.5, 17.55, 18.2)):
        M.add(thump(75, 45, 0.3, 1.2), tb, 0.55 * (1 - 0.15 * k), 0.0, 0.2)
        M.add(thump(65, 42, 0.3, 1.0), tb + 0.22, 0.32 * (1 - 0.15 * k), 0.0, 0.2)
    t = T(1.0)
    M.add(np.sin(2 * np.pi * np.cumsum(520 * np.exp(-t * 2.8) + 40) / SR) * np.exp(-t * 2.5) * 0.3, 17.7, 0.5, 0.0, 0.8)    # power-down sweep
    M.add(bandpass(noise(1.0), 300, 1500) * np.exp(-T(1.0) * 6), 17.7, 0.05, 0.0, 0.3)

    # ======================================================================= S6  rain, sprout, tree (18.5 - 23.0)
    dl = DW(18.4, 5.0)
    rain = highpass(lowpass(noise(dl), 9000), 1800)
    drops = np.zeros(int(dl * SR))
    for _ in range(int(900 * dl / 5.0)):
        i = RNG.integers(0, len(drops) - 600)
        drops[i:i + 600] += RNG.random() * np.exp(-np.arange(600) / 60.0) * np.sin(np.arange(600) * RNG.uniform(0.15, 0.7))
    rain = rain * 0.55 + highpass(drops, 1200) * 0.9
    rt = np.arange(len(rain)) / SR + TW(18.4)
    rain = rain * np.interp(rt, [TW(18.4), TW(19.0), TW(20.8), TW(22.5)], [0.0, 1.0, 0.9, 0.0])
    M.add(rain, 18.4, 0.24, 0.0, 0.2)
    M.add(pad([hz(n) for n in (47, 54, 59, 62)], DW(18.5, 3.4), 1.2, 1.6, 1200.0), 18.5, 0.16, 0.0, 0.8)
    M.add(bell(hz(79), 3.2, 0.8), 19.05, 0.16, 0.15, 0.9)                                                # first leaf
    M.add(bell(hz(83), 3.0, 0.8), 19.45, 0.14, -0.15, 0.9)
    dg = DW(19.3, 4.0)
    sf = dg / 4.0
    gl = np.zeros(int(dg * SR))
    for j, nn in enumerate((62, 66, 69, 74, 78, 81, 86)):                                                 # growth shimmer rising
        tt = T(dg)
        gl += np.sin(2 * np.pi * hz(nn) * tt) * np.clip((tt - 0.28 * j * sf) / (0.9 * sf), 0, 1) ** 2 * np.exp(-np.clip(tt - 3.0 * sf, 0, None) * 2.2 / sf)
    M.add(gl * 0.045, 19.3, 1.0, 0.0, 0.8)
    for t0, ch, g in ((20.1, G, 0.20), (21.0, D, 0.30), (22.0, A, 0.30)):
        M.add(pad([hz(n) for n in ch], DW(t0, 3.0), 0.35, 1.4, 2600.0), t0, g, 0.0, 0.8)
    M.add(thump(60, 40, 0.8, 1.0), 21.0, 0.4, 0.0, 0.4)                                                    # the sun breaks
    M.add(bell(hz(74), 4.0, 0.9), 21.0, 0.22, 0.0, 0.9)
    M.add(highpass(noise(2.0), 2000) * np.exp(-T(2.0) * 1.4) * 0.15, 20.9, 0.2, 0.0, 0.5)

    # ======================================================================= S7  the reveal (23.0 - 27.5) + title
    prog = ((23.0, Bm), (24.15, G), (25.3, D), (26.45, A), (27.6, D))
    for k, (t0, ch) in enumerate(prog):
        dur = 4.2 if k == 4 else 1.9
        M.add(pad([hz(n) for n in ch], DW(t0, dur), 0.45, 1.8 if k == 4 else 0.9, 2800.0 if k < 4 else 3200.0), t0, 0.30 if k < 4 else 0.38, 0.0, 0.8)
        for j, nn in enumerate(ch[1:]):
            M.add(pluck(hz(nn + 12), 1.8, 1.0, 0.05), t0 + j * 0.16, 0.20, RNG.uniform(-0.5, 0.5), 0.8)
    for t0 in (23.2, 24.0, 24.5, 25.1, 25.6, 25.9):                                                         # butterfly sparkle
        n = int(RNG.choice([86, 88, 91, 93, 95]))
        M.add(bell(hz(n), 2.0, 0.6), t0 + RNG.random() * 0.2, 0.10, RNG.uniform(-0.8, 0.8), 0.9)
    for k in range(7):                                                                                      # wing flutter
        M.add(bandpass(noise(0.18), 900, 3500) * (np.sin(2 * np.pi * 22 * T(0.18)) * 0.5 + 0.5) * adsr(int(0.18 * SR), 0.05, 0, 1, 0.08), 25.0 + k * 0.11, 0.03, 0.5, 0.4)
    M.add(np.concatenate([np.zeros(10), bandpass(noise(0.2), 600, 4000) * np.exp(-T(0.2) * 26)]), 26.25, 0.12, 0.0, 0.2)      # servo tick
    t = T(0.5)
    M.add(np.sin(2 * np.pi * np.cumsum(300 + 900 * t / 0.5) / SR) * adsr(len(t), 0.02, 0, 1, 0.2) * 0.08, 26.28, 1.0, 0.0, 0.5)   # eye whirrs open
    for nn, dly in ((74, 0), (78, 0.07), (81, 0.14), (86, 0.21)):                                            # the eye opens: chime
        M.add(bell(hz(nn), 6.0, 0.9), 26.6 + dly, 0.24, 0.0, 1.0)
    M.add(thump(55, 36, 1.2, 1.0), 26.6, 0.35, 0.0, 0.3)

    # ======================================================================= atmosphere beds
    wind = bandpass(noise(DUR), 120, 1000)
    wind *= 0.6 + 0.4 * lowpass(noise(DUR), 0.8, 1.0) / (np.std(lowpass(noise(DUR), 0.8, 1.0)) + 1e-6) * 0.4
    wind = wind[:N] if len(wind) >= N else np.pad(wind, (0, N - len(wind)))
    wind_env = curve([(TW(a_), g_) for a_, g_ in ((0, 0.0), (1.0, 0.5), (3, 0.6), (6.5, 0.8), (10.5, 1.0), (12.5, 1.0), (13.2, 0.35), (14.5, 0.3), (17.5, 0.18), (18.5, 0.1), (21.5, 0.05), (23, 0.0))] + [(DUR, 0.0)])
    M.add(wind * wind_env * 0.11, 0.0, 1.0, 0.0, 0.1)
    birds = np.zeros(N)                                                                                     # a few distant calls in the green end
    for t0 in (24.2, 25.2, 26.9):
        tt = T(0.35)
        birds_sig = np.sin(2 * np.pi * np.cumsum(3200 + 900 * np.sin(2 * np.pi * 9 * tt)) / SR) * np.sin(np.pi * tt / 0.35) ** 2
        M.add(birds_sig * 0.05, t0, 1.0, RNG.uniform(-0.8, 0.8), 0.7)

    # ---- the "silence" after the arm tears (duck everything except the tear sounds) then bring the world back
    duck = curve([(0, 1), (TW(TEAR + 0.12), 1), (TW(TEAR + 0.4), 0.55), (TW(TEAR + 0.9), 0.65), (TW(TEAR + 1.6), 0.95), (DUR, 1.0)])
    # reverb
    irL, irR = reverb_ir(3.2, 1), reverb_ir(3.2, 2)
    rvL = fconv(M.wL, irL)[:N]
    rvR = fconv(M.wR, irR)[:N]
    L = M.L * duck + rvL * 0.75
    R = M.R * duck + rvR * 0.75
    # master: gentle low shelf cut, soft clip, fades, loudness
    fin = curve([(0, 0), (0.8, 1), (DUR - 3.0, 1), (DUR, 0)])
    L, R = L * fin, R * fin
    pk = max(np.abs(L).max(), np.abs(R).max())
    L, R = np.tanh(L / pk * 1.7) / np.tanh(1.7) * 0.89, np.tanh(R / pk * 1.7) / np.tanh(1.7) * 0.89
    return L, R


def write_wav(path, L, R):
    x = np.stack([L, R], 1)
    pcm = (np.clip(x, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'score.wav'
    L, R = build()
    write_wav(out, L, R)
    print('wrote', out, f'{len(L) / SR:.1f}s', 'peak', round(float(max(np.abs(L).max(), np.abs(R).max())), 3))
