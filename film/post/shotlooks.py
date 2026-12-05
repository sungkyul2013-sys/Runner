"""Per-shot look: exposure, grade, fog and sun shafts.  Tuned by eye against preview stills."""
LOOKS = {}


class K(list):
    """Keyframed look value: K([(frame, value), ...]) with linear interpolation (values: scalar or tuple)."""

# ---- main film (shots 1-7): the Cycles render as it is - NO fog / sun shafts / edge processing (they made white halos and noise).
# Only a colour grade: warm golden-hour highlights, neutral-to-slightly-warm shadows (no teal / blue), gentle contrast and saturation, a soft vignette,
# a hint of bloom, a very fine grain.  Look values keyed with K() are in ANIMATION frames (film.look_for maps the retimed output frame back).
_GRADE = dict(tb=0.0, sat=1.12, con=1.10, bloom=0.30, vig=0.34, streak=0.0, grain=0.010, ca=0.0008, sharp=0.10, fog=None, rays=None,
              hi=(1.10, 1.0, 0.84), shadow=(0.012, 0.006, 0.0))
LOOKS[1] = dict(_GRADE, exp=1.0)
LOOKS[2] = dict(_GRADE, exp=1.0)
LOOKS[3] = dict(_GRADE, exp=0.95)
LOOKS[4] = dict(_GRADE, exp=1.05, sat=1.10)
LOOKS[5] = dict(_GRADE, exp=1.0)
LOOKS[6] = dict(_GRADE, exp=K([(1, 0.9), (60, 0.95), (84, 1.0), (108, 1.0)]),
                sat=K([(1, 0.9), (62, 1.0), (90, 1.12), (108, 1.2)]),
                hi=K([(1, (1.04, 1.0, 0.93)), (108, (1.12, 1.0, 0.82))]),
                bloom=K([(1, 0.3), (108, 0.4)]), rain=K([(1, 1.0), (60, 0.9), (80, 0.35), (92, 0.0), (108, 0.0)]))
LOOKS[7] = dict(_GRADE, exp=1.0, sat=1.16)


# ---- prologue (interior, shots 20-23): neutral-warm filmic grade; no atmospheric fog / sun shafts (the room is dry; dust is added later)
_ROOM = dict(tb=0.0, exp=2.2, sat=0.88, con=1.07, bloom=0.24, vig=0.32, streak=0.0, grain=0.034,
             hi=(1.02, 1.0, 0.98), shadow=(0.0, 0.008, 0.018), fog=None, rays=None)
for _s in (20, 21, 22, 23):
    LOOKS[_s] = dict(_ROOM)


# ---- ending (time-lapse, shots 8-10): original colour, lifted so the night / blue-hour parts stay readable
LOOKS[8] = dict(exp=K([(1, 1.2), (60, 2.0), (120, 1.9)]), sat=1.05, con=1.08, bloom=0.7, vig=0.38, streak=0.0, tb=0.0, fog=None, rays=None)
LOOKS[9] = dict(exp=K([(1, 2.6), (40, 2.0), (70, 1.0), (108, 1.0)]), sat=1.06, con=1.08, bloom=0.8, vig=0.38, streak=0.0, tb=0.0, fog=None, rays=None)
LOOKS[10] = dict(exp=K([(1, 1.7), (144, 1.5)]), sat=1.05, con=1.08, bloom=0.8, vig=0.40, streak=0.0, tb=0.0, fog=None, rays=None)
