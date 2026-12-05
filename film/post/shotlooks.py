"""Per-shot look: exposure, grade, fog and sun shafts.  Tuned by eye against preview stills."""
LOOKS = {}


class K(list):
    """Keyframed look value: K([(frame, value), ...]) with linear interpolation (values: scalar or tuple)."""

LOOKS[1] = dict(
    exp=0.75, sat=1.15, con=1.1, bloom=1.0, vig=0.4, streak=0.9,
    fog=dict(sigma=0.0030, H=60.0, floor=0.0004, amb=(0.20, 0.095, 0.042), sun=(0.34, 0.15, 0.055), g=0.62, tmax=9000.0),
    rays=dict(k=0.45, decay=0.955, length=0.9, tint=(1.0, 0.7, 0.4), fall=1.8),
)

LOOKS[2] = dict(
    exp=0.8, sat=1.15, con=1.1, bloom=1.0, vig=0.42, streak=0.7,
    fog=dict(sigma=0.0030, H=60.0, floor=0.0004, amb=(0.20, 0.095, 0.042), sun=(0.34, 0.15, 0.055), g=0.62, tmax=9000.0),
    rays=dict(k=0.45, decay=0.955, length=0.9, tint=(1.0, 0.7, 0.4), fall=1.8),
)

_FOG_WARM = dict(sigma=0.0030, H=60.0, floor=0.0004, amb=(0.20, 0.095, 0.042), sun=(0.34, 0.15, 0.055), g=0.62, tmax=9000.0)

LOOKS[3] = dict(
    exp=0.95, sat=1.18, con=1.12, bloom=1.0, vig=0.42, streak=0.7,
    fog=dict(sigma=0.0034, H=70.0, floor=0.0004, amb=(0.20, 0.10, 0.05), sun=(0.34, 0.15, 0.055), g=0.62, tmax=9000.0),
    rays=dict(k=0.38, decay=0.955, length=0.9, tint=(1.0, 0.7, 0.4), fall=1.8),
)

LOOKS[4] = dict(
    exp=0.62, sat=1.12, con=1.14, bloom=0.8, vig=0.45, streak=0.4,
    fog=dict(sigma=0.0030, H=50.0, floor=0.0003, amb=(0.14, 0.075, 0.035), sun=(0.22, 0.11, 0.045), g=0.6, tmax=9000.0),
    rays=dict(k=0.22, decay=0.95, length=0.85, tint=(1.0, 0.7, 0.4), fall=2.0),
)

LOOKS[5] = dict(
    exp=0.78, sat=1.12, con=1.1, bloom=0.8, vig=0.42, streak=0.3,
    fog=dict(sigma=0.0014, H=40.0, floor=0.0002, amb=(0.10, 0.06, 0.03), sun=(0.16, 0.09, 0.04), g=0.6, tmax=9000.0),
    rays=dict(k=0.18, decay=0.95, length=0.8, tint=(1.0, 0.72, 0.42), fall=2.0),
)

LOOKS[6] = dict(
    exp=K([(1, 0.50), (60, 0.55), (84, 0.52), (108, 0.50)]),
    sat=K([(1, 0.78), (62, 0.9), (90, 1.1), (108, 1.22)]),
    con=1.12, bloom=K([(1, 0.6), (108, 0.45)]), vig=0.45, streak=0.2,
    shadow=K([(1, (0.0, 0.016, 0.03)), (108, (0.01, 0.012, 0.004))]),
    hi=K([(1, (0.96, 1.0, 1.05)), (108, (1.06, 1.0, 0.90))]),
    fog=None, rays=None,
    rain=K([(1, 1.0), (60, 0.9), (80, 0.35), (92, 0.0), (108, 0.0)]),
)

LOOKS[7] = dict(
    exp=0.5, sat=1.2, con=1.1, bloom=0.5, vig=0.4, streak=0.2,
    hi=(1.06, 1.0, 0.90),
    fog=dict(sigma=0.0007, H=40.0, floor=0.0001, amb=(0.06, 0.06, 0.035), sun=(0.12, 0.09, 0.04), g=0.6, tmax=9000.0),
    rays=dict(k=0.14, decay=0.955, length=0.9, tint=(1.0, 0.8, 0.5), fall=1.8),
)


# ---- prologue (interior, shots 20-23): neutral-warm filmic grade; no atmospheric fog / sun shafts (the room is dry; dust is added later)
_ROOM = dict(tb=0.0, exp=2.2, sat=0.88, con=1.07, bloom=0.24, vig=0.32, streak=0.0, grain=0.034,
             hi=(1.02, 1.0, 0.98), shadow=(0.0, 0.008, 0.018), fog=None, rays=None)
for _s in (20, 21, 22, 23):
    LOOKS[_s] = dict(_ROOM)


# ---- ending (time-lapse, shots 8-10): original colour, lifted so the night / blue-hour parts stay readable
LOOKS[8] = dict(exp=K([(1, 1.2), (60, 2.0), (120, 1.9)]), sat=1.05, con=1.08, bloom=0.7, vig=0.38, streak=0.0, tb=0.0, fog=None, rays=None)
LOOKS[9] = dict(exp=K([(1, 2.6), (40, 2.0), (70, 1.0), (108, 1.0)]), sat=1.06, con=1.08, bloom=0.8, vig=0.38, streak=0.0, tb=0.0, fog=None, rays=None)
LOOKS[10] = dict(exp=K([(1, 1.7), (144, 1.5)]), sat=1.05, con=1.08, bloom=0.8, vig=0.40, streak=0.0, tb=0.0, fog=None, rays=None)
