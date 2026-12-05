"""Per-shot look: exposure, grade, fog and sun shafts.  Tuned by eye against preview stills."""
LOOKS = {}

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
