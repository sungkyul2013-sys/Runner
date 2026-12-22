# ZERO TO ORBIT / 제로 투 오빗 — design bible

One person, one continuous world, every speed from 0 km/h (on foot) to 28,000 km/h (orbit).
Walk → street car → formula car → propeller plane → fighter → supersonic airliner → rocket → space → land back on the first runway.
Replaces the old flight-only game in `flight/` (kept until this one reaches parity).

## 1. Pillars
1. **Seamless**: no level loads. Get out of any vehicle anywhere, walk, get into another.
2. **Real earth**: terrain, imagery, roads and buildings come from open geodata; fiction only in how the pieces are joined.
3. **Speed is the story**: a single speed numeral + log scale (0→28,000) is the identity of HUD, menu and progression.
4. **Phone first**: designed for thumbs in portrait and landscape; every mode has its own control layout.

## 2. World frame
Metres, x east, z south, y up, origin = main airport reference point (35.5470 N, 139.7900 E).
Pieces (all real data, translated, never rotated or scaled):

| piece | real area | placement |
|---|---|---|
| bay   | Tokyo, Haneda, Kawasaki, Yokohama, Miura | identity, used for -18 km < x < ~+17 km (Chiba south of the bay removed) |
| seoul | Seoul, Gimpo, Han river, Bukhansan | lon 126.76 → x=+18 km, lat 37.61 → z=+2 km. River mouth opens into the bay |
| fuji  | Tanzawa, Hakone, Fuji, Izu, Southern Alps | shifted +35 km east (lon 139.205 → x=-18 km) |
| oshima| Izu Oshima volcano island | centre at about (+4, +52) km |

Outside ±131 km: ocean and the globe. Joins are noise-warped, blended ~2 km wide; artificial coasts get beach/cliff treatment.
Hub = Haneda island: city N/W, port + GP circuit on the landfill 7 km NE, bridge 18 km E to Seoul, mountains 20 km W, open sea S.

## 3. Data (see tools/)
Sources: Sentinel-2 cloud-free composite and land cover (ESA WorldCover, CC BY 4.0), Copernicus DEM GLO-30, Overture Maps buildings/roads (ODbL), NASA Blue Marble.
Quadtree levels: L0 tile = 2048 m, 256 px imagery (8 m/px), 65² heights (32 m). L1..L6 double each time.
Bundles: one file per 8192 m cell (L2) holding its L0/L1/L2 tiles + roads + buildings; one `world` file with L3+ and the main road graph.
Files are base64 text in `.json` so public links work (binary types are not served to outside viewers).

## 4. Engine
three.js (WebGL2) with own shaders and pipeline. Shared GLSL library: atmosphere, shadow, fog, BRDF.
- Sky: transmittance / multi-scatter / sky-view LUTs + aerial perspective volume, valid from ground to space.
- Clouds: ray-marched, low resolution, temporally accumulated; cloud shadow map.
- Terrain: quadtree, instanced patches, texture arrays; near field re-meshed at 8 m with roads cut in.
- City: footprints extruded in workers, facade texture arrays, interior-mapped windows, night lights.
- Water, vegetation impostors, soft particles, 3-cascade shadows, HDR → bloom, auto exposure, lens, grade.
- Floating origin: world positions are JS doubles; GPU only sees camera-relative floats.
- Tiers auto-selected from frame time: resolution scale, cloud steps, shadow size, draw distance. Never a sudden blur: changes are gradual.

## 5. Modes
| mode | view | touch |
|---|---|---|
| foot | third person | left stick, right look, run/jump/action/phone |
| car / GP | chase, hood, cockpit | left steer (slider, stick or tilt), right pedals, boost, camera |
| plane / jet | chase, cockpit, cinematic | right stick pitch/roll (split or combined), left throttle+rudder, weapons, system toggles as text |
| drone | FPV | two sticks |
| rocket | chase, porthole | stage, throttle, pitch program assist, orbit map |
| parachute / wingsuit | third person | one stick, flare |

### Rare craft (user request, everything obeys physics)
- Micro: `mite` single-seat jet (4.4 m span, 170 kg), `jetwing` rider with four micro turbines (no gear, parachute landing).
- Missiles flown by the player: `needle` cruise missile (terrain following, 25 min fuel), `comet` interceptor (9 s motor, then glide; turn costs speed).
- Lighter than air: `lantern` hot-air balloon (envelope temperature, wind changes with height), `whale` airship (static lift, thrust vectoring).
- Rockets: `spark` sounding rocket, `ladder` two-stage orbital rocket (mass falls as fuel burns, staging, gravity turn, Isp rises in vacuum).
- Giants: `titan` 8-engine freighter (118 m span, 1100 t), `leviathan` ground-effect ship-plane (lift grows within half a span of the water), `nest` flying carrier that launches and recovers fighters.
- Concepts: `manta` blended wing body, `frame` box wing, `sparrow` tiltrotor, `disc` ducted-fan disc, `sunleaf` solar high flyer (72 m span, 12 m/s), `icarus` human-powered.
- Extreme speed: `raven` Mach 3.3 (ramjet share grows with Mach), `lance` Mach 10 scramjet waverider (works only at 25-75 kPa dynamic pressure above Mach 4.5, skin heats up).

### Sea and rotor (user request)
- `dart` 12 m fast boat (planing hull, 75 kn), `reef` jet ski, carrier `HANBADA` that the player can sail from the bridge (30 kn, launches and recovers aircraft while moving), harbour boats and ferries as traffic.
- `heron` light helicopter, `anvil` heavy lifter: collective, cyclic, tail rotor torque, ground effect, translational lift, autorotation.
- Land, step out, walk to a car and drive off: every craft can be left and entered anywhere, nothing loads in between.
- Every craft has a finished interior with working instruments (first-person view), including the bridge, the cars and the capsule.
- From the air the ground keeps a sharp texture at every height (fields, canopy, rock, sand, blocks); water shows waves, shore foam, wakes, depth colour and sun glitter.

## 6. Story (Korean voice)
Player: **한이수**, test driver/pilot whose licence was revoked three years ago after a crash nobody would explain. Works nights as a ramp hand at the bay airport.
A radio burst comes from an abandoned station, **등대**: the voice is the older sister **한이안**, reported dead with the crash. The operator **헬리온** denies the station still has crew.
Crew: **오만석** (mechanic, 60s), **윤하린** (race/data engineer), **강태오** (ex-fighter instructor), **제이** (17, drone hacker), rival **류세라**.
- Prologue 0 km/h – night ramp, the signal, first drive out.
- Act 1 200 km/h – street and formula racing: prize money and a telemetry computer.
- Act 2 900 km/h – licence back, cargo, jet training, first dogfight against 헬리온 security.
- Act 3 2,200 km/h – drone infiltration, supersonic airliner heist, truth about the crash.
- Act 4 28,000 km/h – defend the launch, ascend, dock, bring the sister home.
- Epilogue 0 km/h – re-entry, glide, land at dawn on the first runway.

## 7. Open world
GP season, street races, mountain time attack, drift zones, air races, aerobatics, landing challenges, cargo, dogfight contracts, bombing range, skydive/wingsuit, drone races, speed traps, stunt jumps, lookouts, photo mode, garage/hangar with paint, traffic, pedestrians, day/night, weather.

## 8. Look
Ink #070B14, cloud white #F3F5F7, International Orange #FF4F00. Pretendard (Korean/body), Barlow Condensed (numerals), B612 Mono (instruments).
Lighting is physical and slightly warm; golden hour is the default first impression. UI is thin, quiet and moves with speed; no boxes around everything.

## 9. Rules
Original names, liveries and circuits; no real teams, insignia or brands. Every external asset is credited in CREDITS.md. No secrets in the repo.
