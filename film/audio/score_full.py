"""Full-film score: prologue (TV broadcast, alert, blast, aftermath) + the original score for shots 1-7 + ending (time-lapse, warm swell) + end card.

Timeline at 24 fps (frames -> seconds):
    prologue 0 - 19.75 s | main film 19.75 - 62.21 s | ending 62.21 - 77.71 s | end card 77.71 - 84.21 s   (main film re-timed: see SH)
Picture anchors in the prologue: alert text 4.0 s, countdown beeps 4.0 / 4.5 / 5.0, flash at 5.54 s (master frame 133), the robot walks 11.7 - 17.9 s,
the front door floods the room with light from 17.9 s to the cut at 19.75 s.

    python score_full.py [out.wav]
"""
import math
import sys

import numpy as np

import score as S

SR = S.SR
OFF_MAIN = 19.75
S.RETIME = True                                                      # shots 1-7 were re-timed (src/retime.py): the original score is warped to follow them
SH = S.TW(31.5) - 31.5                                               # seconds the main film grew by (everything after it moves later)
TOT = 69.5 + SH
N2 = int(SR * TOT)


class Mix2(S.Mix):
    def __init__(self):
        self.L = np.zeros(N2)
        self.R = np.zeros(N2)
        self.wL = np.zeros(N2)
        self.wR = np.zeros(N2)


def cv(points):
    return S.curve(points, N2)


def env_sig(d, a, r):
    return S.adsr(int(d * SR), a, 0.0, 1.0, r)


def siren(d, f_lo, f_hi, period):
    t = S.T(d)
    ph = (t / period) % 1.0
    tri = 1 - np.abs(2 * ph - 1)                                     # up and down wail
    f = f_lo + (f_hi - f_lo) * tri
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.35 * np.sin(4 * np.pi * np.cumsum(f) / SR)
    return S.lowpass(sig, 2600.0, 1.5) * 0.5


def babble(d):
    """Faceless newsreader murmur: formant-filtered noise chopped at syllable rate."""
    n = S.noise(d)
    out = np.zeros_like(n)
    for lo, hi, g in ((300, 700, 1.0), (1000, 1900, 0.6), (2300, 3200, 0.3)):
        out += g * S.bandpass(n, lo, hi)
    t = S.T(d)
    syl = np.clip(np.sin(2 * np.pi * 4.3 * t + 1.7 * np.sin(2 * np.pi * 0.7 * t)), 0, 1) ** 1.5
    word = np.clip(np.sin(2 * np.pi * 0.9 * t + 0.4), -0.2, 1) * 0.5 + 0.5
    return out * syl * word


def build():
    S.DUR = S.TW(31.5)
    S.N = int(SR * S.DUR)
    base_L, base_R = S.build()                                       # the original 31.5 s score, time-warped to the re-timed shots 1-7 + title tail
    S.N = N2                                                         # Mix.add clips to the module-level N
    M = Mix2()
    rng = S.RNG

    # ======================================================================= PROLOGUE 0 - 19.75 s
    # the TV: hiss + a hint of line whine + murmuring bulletin voice, until the picture dies at 5.9 s
    hiss = S.bandpass(S.noise(6.0), 1500, 9000) * 0.05
    M.add(hiss * env_sig(6.0, 0.4, 0.3), 0.0, 1.0, 0.25, 0.1)
    t6 = S.T(6.0)
    M.add(np.sin(2 * np.pi * 15734 * t6) * 0.004 * env_sig(6.0, 0.5, 0.3), 0.0, 1.0, 0.25, 0.0)
    M.add(babble(3.7) * 0.09 * env_sig(3.7, 0.3, 0.8), 0.15, 1.0, 0.2, 0.25)
    # tension drone under the news, rising towards the alert
    M.add(S.pad([S.hz(n) for n in (26, 33, 38)], 5.6, 2.5, 0.2, 520.0), 0.0, 0.26, 0.0, 0.4)
    M.add(S.pad([S.hz(n) for n in (38, 45, 50, 53)], 3.0, 1.6, 0.1, 1400.0), 2.6, 0.17, 0.0, 0.5)
    # the alert: wail from 3.0 s that grows, countdown beeps, then a sustained tone that the blast cuts through
    sw = siren(2.6, 430, 760, 1.5) * np.linspace(0.0, 1.0, int(2.6 * SR)) ** 1.4
    M.add(sw, 2.95, 0.20, -0.1, 0.3)
    for t0 in (4.0, 4.5, 5.0):
        tb = S.T(0.12)
        M.add(np.sin(2 * np.pi * 1000 * tb) * np.sin(np.pi * tb / 0.12) ** 0.5 * 0.9, t0, 0.20, 0.0, 0.15)
    # --- the blast at 5.54 s (master frame 133)
    TB = 133 / 24.0
    M.add(S.thump(62, 24, 3.2, 2.5), TB, 1.1, 0.0, 0.25)
    M.add(S.thump(110, 30, 1.2, 2.0), TB, 0.7, 0.0, 0.1)
    crash = S.lowpass(S.noise(3.0), 7000.0, 1.0) * np.exp(-S.T(3.0) * 2.2)
    M.add(crash, TB, 0.95, 0.0, 0.35)
    for k in range(34):                                              # window glass: bright ticks and pings
        t0 = TB + 0.02 + rng.uniform(0.0, 1.3) ** 1.3
        d = rng.uniform(0.04, 0.30)
        tt = S.T(d)
        ping = np.sin(2 * np.pi * rng.uniform(3500, 8200) * tt) * np.exp(-tt * rng.uniform(18, 50))
        tick = S.bandpass(S.noise(d), 2500, 9500) * np.exp(-tt * 60)
        M.add(ping * 0.5 + tick, t0, rng.uniform(0.05, 0.16), rng.uniform(-0.9, 0.9), 0.6)
    for k in range(42):                                              # books, frames, pots, mugs hitting the floor
        t0 = TB + 0.12 + rng.uniform(0.0, 2.6) ** 1.2
        f = rng.uniform(70, 190)
        M.add(S.thump(f * 1.6, f * 0.7, rng.uniform(0.10, 0.28), 1.0), t0, rng.uniform(0.10, 0.34), rng.uniform(-0.9, 0.9), 0.3)
        M.add(S.bandpass(S.noise(0.07), 500, 4000) * np.exp(-S.T(0.07) * 60), t0, rng.uniform(0.05, 0.16), rng.uniform(-0.9, 0.9), 0.3)
    # ears ringing, fading; the world goes muffled
    tr = S.T(9.0)
    ring = np.sin(2 * np.pi * 4300 * tr) * np.exp(-tr * 0.45) * (0.8 + 0.2 * np.sin(2 * np.pi * 5.0 * tr))
    M.add(ring, TB + 0.1, 0.075, 0.0, 0.0)
    M.add(np.sin(2 * np.pi * 2900 * tr) * np.exp(-tr * 0.7), TB + 0.15, 0.03, 0.2, 0.0)
    # wind and settling dust through the broken window, then a lonely pad and a few bell notes
    wind = S.lowpass(S.noise(12.0), 900.0, 1.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * S.T(12.0) + 1.0))
    M.add(wind, 6.3, 0.07, -0.3, 0.35)
    M.add(S.pad([S.hz(n) for n in (38, 45, 50, 53)], 11.0, 3.5, 3.0, 800.0), 7.6, 0.20, 0.0, 0.6)
    for i, (t0, n) in enumerate(((9.5, 74), (10.4, 69), (11.6, 65), (13.0, 69), (14.4, 62), (15.6, 65))):
        M.add(S.bell(S.hz(n), 3.5, 0.5), t0, 0.22, -0.3 + 0.12 * i, 0.9)
    for k in range(13):                                              # his steps across the wrecked room (11.7 - 17.9 s)
        t0 = 11.7 + k * 0.5
        M.add(S.thump(96, 52, 0.16, 0.6), t0, 0.16, 0.2 if k % 2 else -0.2, 0.25)
        M.add(S.bandpass(S.noise(0.06), 300, 2200) * np.exp(-S.T(0.06) * 60), t0, 0.04, 0.0, 0.2)
    # the door: a brightening swell into the cut
    sw2 = S.pad([S.hz(n) for n in (45, 52, 57, 61, 64, 69)], 2.5, 1.9, 0.12, 4200.0)
    M.add(sw2, 17.4, 0.45, 0.0, 0.7)
    rs = S.bandpass(S.noise(2.2), 1500, 9000) * np.linspace(0, 1, int(2.2 * SR)) ** 2.2
    M.add(rs, 17.55, 0.20, 0.0, 0.4)

    # ======================================================================= ENDING 47.25 - 62.75 s
    E0 = 47.25 + SH
    # time-lapse: wood ticks that accelerate (days passing), then dissolve into the swell
    t_, k_ = 0.0, 0
    while t_ < 5.6:
        pitch = 900 + 700 * (t_ / 5.6)
        tt = S.T(0.05)
        M.add(np.sin(2 * np.pi * pitch * tt) * np.exp(-tt * 75) + S.bandpass(S.noise(0.05), 1500, 5000) * np.exp(-tt * 90) * 0.5,
              E0 + 0.1 + t_, 0.10 * (1 - 0.6 * t_ / 5.6), -0.3 + 0.6 * (k_ % 2), 0.4)
        t_ += 0.5 * (1.0 - 0.72 * (t_ / 5.6))
        k_ += 1
    # warm progression D - A - Bm - G - D  (D major, the dead world gone green)
    prog = [((50, 57, 62, 66), 49.0 + SH, 3.6), ((45, 52, 57, 61, 64), 52.5 + SH, 3.6), ((47, 54, 59, 62, 66), 56.0 + SH, 3.6), ((43, 50, 55, 59, 62), 59.3 + SH, 3.6), ((50, 57, 62, 66, 69), 62.6 + SH, 7.0)]
    for notes, t0, d in prog:
        g = 0.30 if t0 < 62 + SH else 0.34
        M.add(S.pad([S.hz(n) for n in notes], d + 1.5, 1.8, 2.5, 2600.0), t0, g, 0.0, 0.65)
        M.add(S.pad([S.hz(notes[0] - 12)], d + 1.0, 1.2, 2.0, 400.0), t0, 0.18, 0.0, 0.3)
    arp = (74, 78, 81, 86, 81, 78)
    for k in range(22):                                              # gentle pluck arpeggio under shots 9-10
        t0 = 53.2 + SH + k * 0.42
        M.add(S.pluck(S.hz(arp[k % len(arp)]), 1.4, 1.0), t0, 0.10 + 0.05 * min(1.0, k / 10.0), -0.4 + 0.8 * ((k % len(arp)) / (len(arp) - 1)), 0.6)
    for t0 in [x + SH for x in (53.0, 55.4, 57.1, 58.3, 59.9, 60.8)]:                  # birdsong as the valley wakes
        tt = S.T(0.35)
        f0 = 3100 + 700 * rng.random()
        bs = np.sin(2 * np.pi * np.cumsum(f0 + 900 * np.sin(2 * np.pi * 9 * tt)) / SR) * np.sin(np.pi * tt / 0.35) ** 2
        M.add(bs * 0.06, t0, 1.0, rng.uniform(-0.8, 0.8), 0.7)
    M.add(S.lowpass(S.noise(14.0), 700.0, 1.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * S.T(14.0))), 49.0 + SH, 0.035, 0.3, 0.4)   # soft breeze
    # the finale: bell on the title, one last seed tick
    M.add(S.bell(S.hz(86), 6.0, 0.9), 62.75 + SH, 0.30, 0.0, 1.0)
    M.add(S.bell(S.hz(74), 6.5, 0.9), 62.8 + SH, 0.24, 0.1, 1.0)
    M.add(S.bell(S.hz(93), 5.0, 0.6), 65.0 + SH, 0.16, -0.2, 1.0)

    # ---- mix down: original score placed at 19.75 s, reverb, master
    L = M.L * 1.35
    R = M.R * 1.35
    i0 = int(OFF_MAIN * SR)
    n0 = min(len(base_L), N2 - i0)
    L[i0:i0 + n0] += base_L[:n0]
    R[i0:i0 + n0] += base_R[:n0]
    irL, irR = S.reverb_ir(3.6, 3), S.reverb_ir(3.6, 4)
    rvL = S.fconv(M.wL * 1.35, irL)[:N2]
    rvR = S.fconv(M.wR * 1.35, irR)[:N2]
    # the blast dips everything for a moment (the 'silence' after a shock), then the room returns
    duck = cv([(0, 1), (TB - 0.02, 1), (TB + 0.05, 0.8), (TB + 1.4, 0.5), (TB + 3.0, 0.7), (TB + 6.0, 1.0), (TOT, 1.0)])
    L = L * duck + rvL * 0.7
    R = R * duck + rvR * 0.7
    fin = cv([(0, 0), (0.7, 1), (TOT - 4.5, 1), (TOT, 0)])
    L, R = L * fin, R * fin
    pk = max(np.abs(L).max(), np.abs(R).max())
    L, R = np.tanh(L / pk * 1.7) / np.tanh(1.7) * 0.89, np.tanh(R / pk * 1.7) / np.tanh(1.7) * 0.89
    return L, R


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'score_full.wav'
    L, R = build()
    S.write_wav(out, L, R)
    print('wrote', out, f'{len(L) / SR:.1f}s', 'peak', round(float(max(np.abs(L).max(), np.abs(R).max())), 3))
