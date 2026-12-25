# 이어서 작업하기 (HANDOVER)

오래 쉬었다가 다시 시작할 때 보는 문서입니다. 할 일과 순서는 `TODO.md`, 세계와 이야기의 설계는 `DESIGN.md`, 출처는 `CREDITS.md`에 있습니다. 아래는 개발용이라 영어로 적었습니다.

**다시 시작하는 방법:** 이 저장소를 연 새 작업에서 "orbit/HANDOVER.md와 orbit/TODO.md를 읽고 이어서 해 줘"라고 하면 됩니다.

---

## 1. State at the pause (2026-12-25)

- Live page: https://claude.ai/artifact/6jZe1svShCa4uSm8wipenz ("Zero to Orbit", public). Version `1798182634-187d`, 497 files, 191.9 MB. Always update this one page, never make a second one.
- Everything needed to go on is in this repository: code (`orbit/src`), game data as uploaded (`orbit/data`), packed map sources (`orbit/source`), models (`orbit/assets/models`, `own`), pictures, original sound takes (`orbit/assets/sound`), test scripts (`orbit/tools/dev`), hashes of the live files (`orbit/tools/uploaded.json`).
- `flight/` is the old game. Its look (`flight/src/ui`) is the root of the new design; it is not worked on any more.
- Waiting for the user: which background appears on the title when switching to ROAD. Eight choices are in the page (first screen, right of AIR/ROAD; SETUP > DESIGN). Default is the original one. Do not change the default without being told.
- First thing to do after the pause: the roads and bridges the user calls unreal (borders blocked, lanes strange), then the list in `TODO.md` from the top.
- Uploaded without a look in the browser (the user wanted it at once): hangar from play and back without loading, new minimap, larger pause gradient, new road heights while driving. Look at these first.
- Known flaw: on SKYWAY a greenish patch lies on the road behind the car (`world/stage.ts`, SKYF, last line, or the lamp map); cause not found yet.

## 2. Set up in a fresh container

```
cd /home/user/Runner && npm install
npm i --no-save --no-audit --no-fund mopt@npm:meshoptimizer@0.25.0 @gltf-transform/core@4 @gltf-transform/extensions@4 @gltf-transform/functions@4 sharp three-mesh-bvh@0.9.0    # model tools
pip install numpy scipy pillow opencv-python-headless numba shapely pyproj rasterio soundfile fonttools brotli duckdb      # what is missing of it; bpy 5.3.1 only for Blender work
W=/path/to/work/n                          # any folder outside the repository
python3 orbit/tools/keep.py load $W        # sources, data, test scripts, sounds -> work folder (paths in the scripts are changed to it)
export ORBIT_SRC=$W/src VSRC=$W            # read by the map tools (tools/world.py) and by the model converter (tools/vehicles.mjs)
cd $W && (DATA=$PWD/out2 setsid nohup node serve.mjs > serve.log 2>&1 < /dev/null &)     # 8123: page + data
cd $W && (setsid nohup node pubserve.mjs > pubserve.log 2>&1 < /dev/null &)              # 8125: the upload folder orbit/dist/p
cd /home/user/Runner/orbit && npx tsc --noEmit -p tsconfig.json && node build.mjs [--dev]
```

UI fonts come from npm: `pretendard@1.3.9`, `@fontsource/saira-condensed@5.3.1` (npm pack, unpack), then `python3 orbit/tools/fonts.py <pretendard>/dist/web/static/woff2 <saira-condensed>/files` cuts them to the characters used. Run it after every change of UI words. Fonts of the shop signs (`tools/signs.py`): fontsource packages black-han-sans, do-hyeon, gugi, jua, nanum-brush-script, noto-sans-kr, noto-sans-jp, noto-serif-jp, dela-gothic-one, pacifico, potta-one, rocknroll-one, yuji-syuku, bebas-neue, barlow-condensed, b612-mono.

Not stored, but loaded again when needed: Overture Maps extracts (`tools/dev/ov_index.py`, `ov_fetch.py`; needed by roads.py, buildings.py, airports.py only), Poly Haven models and textures (`dev/phmod.py`, `phget.py`), character library (github microsoft/microsoft-rocketbox, MIT, sparse checkout, `GIT_LFS_SKIP_SMUDGE=1`), FLUX.2-klein-4B for pictures (`dev/gen`), NASA Earth pictures (npm `three-globe@2.45.7`, `example/img`), Sentinel-2 region (`tools/earth_s2.py`, `earth_wc.py`).

## 3. Rules set by the user (still valid)

- Work through `TODO.md` in order, one group after the other, without asking questions back. After each group: upload the page, commit and push, tell the user in Korean, short and plain; tick the items.
- Answer the user's questions in the text itself.
- Highest quality everywhere (AAA, photoreal), UI design first, phones (portrait and landscape) as important as PC, no overlapping UI, no sudden blur.
- ElevenLabs: never more than half of the monthly credits in total (limit 5,000; about 1,620 used so far). Sound effects cost about 3.3 credits a second, music 15 a second.
- No other paid service without asking (Runway, paid Hugging Face jobs).
- Cars keep their logos, badges, lettering and plates exactly as in the models; new Korean plates use syllables that are never issued. Everything else in the game has invented names (teams, airlines, shops, circuits).
- Default flight control is the round stick in one piece; the first machine on the title is an aeroplane; the new designs are the default, old green ones selectable; words such as STALL, PULL UP, GEAR, FLAPS in English.
- The game stays free of charge: the five fighters by bohmerang are CC BY-NC-SA (approved by the user). Every asset is credited in `CREDITS.md`, `assets/MODELS.md` and `src/ui/credits.ts`.
- Never put tokens, e-mail addresses or account details into the page or this public repository.
- Commits only on the work branch, no pull request unless asked, no force push.

## 4. Upload

1. Words changed: `tools/fonts.py`. Then `node build.mjs`, `node tools/pub.mjs $W/out2` (prints what changed; list in `dist/calls.json`; limits 511 files and 256 MB in a version, 256 files and 64 MB in a call).
2. Test the folder: `cd $W; NODE_PATH=$(npm root -g) timeout 115 node pubtest.cjs p` and `l` side by side, `node pubghost.cjs`.
3. `publish_files` with the changed files from `orbit/dist/p` (data first, `index.html` in the last call), `base_version` = the live version, `shared_live: "public"`, `artifact_title: "Zero to Orbit"`.
4. `node tools/pub.mjs $W/out2 --done`, copy the changed files from `dist/p` to `orbit/data`, commit.

Page rules: a complete document up to 16 MB with `<title>` and `<meta name="claude:search">`; no alert, print or service worker; audio only after a click; storage in try/catch; scripts inline; audio MP3/WAV, pictures JPG/PNG/WebP, binary data as base64 text in `.json`. Capabilities declared: ui (claims all) and motion.

## 5. World

Metres, x east, z south, y up, origin = Haneda 35.5470 N 139.7900 E. Projection: 90676.6 m per degree of longitude (Japan), 88307.5 (Seoul), 110990 m per degree of latitude. Pieces: BAY lon0 139.79 lat0 35.547 at (0,0); FUJI lon0 139.205 lat0 35.547 at (−18000,0); SEOUL lon0 126.76 lat0 37.61 at (18000,2000); OSHIMA lon0 139.40 lat0 34.735 at (9000,53000). World ±131072 m, land reaches the north, west and east borders. Detailed terrain in cells (8192 m) ci 7..24, cj 12..22. Heading a: forward (sin a, −cos a), right (cos a, sin a). Traffic on the left in BAY/FUJI/OSHIMA, on the right in SEOUL (`X > 17500 && Z < 45000`).

`tools/world.py` `sample(x0,z0,n,res)` → rgb, lc, h, sdf, piece, coast. Water levels: sea 0, Han river 3.50, lakes 981.5/831/899. Airport elevations haneda 6, gimpo 9, seoulab 19, oshima 32. Runway ends (field name length heading): haneda 34L 3040 330°, 16R 3040 150°, 34R 3355 330°, 16L 3355 150°, 05 2492 43°, 23 2492 223°, 04 2495 35°, 22 2495 215°; gimpo 32R 3600 315°, 14L 3600 135°, 32L 3198 315°, 14R 3198 135°; seoulab 19 3246 188°, 01 3246 8°, 20 2742 182°, 02 2742 2°; oshima 03 1800 25°, 21 1800 205°. Map sheets `map0` 2048² px from (−131072,−131072) at 128 m/px, `map1` 2560×1792 px from (−24576,−36864) at 32 m/px.

Places: Tokyo station (−2070,−14890), Shibuya (−8100,−12480), Shinjuku (−8890,−15820), Odaiba (−1330,−8850), Rainbow Bridge (−2439,−9945), Tokyo Tower (−4044,−12386), Hangang Daegyo (35530,12270), 세빛섬 (38838,12827) (38738,12818) (38591,13124). Banpo: upper decks class 2 (38711,12157)→(39069,13095) and back; lower Jamsu bridge class 4 (38548,12068)…(39055,13042), deck 6.6–7.2 m. Planned: GP circuit on landfill about 7 km north-east of Haneda, launch platform about 12 km south-east, carrier in the south bay, fictional mountain range beyond the west or north border.

Test island (`world/island.ts`, `site.ts`, "HELION PROVING GROUND"): centre (6500,−500), ground 5 m. Banked oval 7,641 m; brake lanes z −336 dry, −328 wet, −320 split, −312 tile, −304 gravel, −296 snow, −288 ice; comfort lanes z −262 CITY, −250 WAVES, −238 PAVE; slalom, drag strips z −55/−45, wet pad (−330,330) R150, hills z 78/130/182, side slope z 240, off-road park x −925…−525 z 372…682, drift course 1,801 m, gymkhana x 20…262 z −738…−562, handling circuit 4,686 m, paddock with tower, workshop, wind tunnel, fuel, helipad. Spots in `isl.spots[]`. The user finds it too crude: make it much larger, more varied (rock crawl, washboard, stairs, logs, articulation ramps, jump and crash pads, steep climbs, mud, water crossing, large off-road land), add more suspension lanes, floating name tags, real look on the map; keep the lanes and courses that work.

### Terrain (`world/terrain.ts`)
Clipmap N=64 cells per tile, 9 levels, spacing 4·2^g m; levels g<3 are synthesised from 32 m data (`synth` → `cubic` + `shore` + `carver.carve`), g≥3 come from `w.json`, `m_*`, `n_*`. Heights in RG32F `uH`; `gmin` by height above ground and speed. `ready` = number of waiting tiles, `loaded`, `has`, `touch(x0,z0,x1,z1)`, `height()` (0 when nothing is loaded), `mask`, `bed`, `coast`. GLSL lines are long one-liners: never append `//` comments inside them.

### City and roads
Streaming (`world/city.ts`): chunk 1024 m, cells 8192 m (`c_ci_cj.json` = [roads, buildings]); far chunks hold simplified decks. `RAD` low [1000,2300], mid [1400,3600], high [2000,5200], ultra [2700,7000]. One worker makes tiles, cells, chunks, flora, dress, motor sounds. `c.m` kinds: 0 boxes, 1 polygons, 2 roads and decks, 3 tunnel tubes. Collision data `c.d`: `ob` 7 per box, `po/pn`, `pr` 8, `wl` 6, `mo` 8.
Road building in the worker: `world/build.ts` (`roads()`), `world/line.ts` (centre lines, bends, knots), `world/sunk.ts` (cuts, tunnels, portals), `world/lane.ts` (`laneAt`). Classes 0 motorway … 6 small; `SPEC` [[4,2,3.5,1.6],[4,2,3.4,.9],[4,2,3.3,.7],[2,2,3.25,.6],[2,1,3.1,.5],[2,1,2.7,.3],[1,1,4.4,.3]], `LSPEC` for ramps, `halfW(c, one, link)`. `WALK` [0,0,2.6,2.4,1.9,0,0]. Edge bytes: A = c | link<<3 | one<<4 | f<<5 | hasy<<7 (f 0 ground, 1 deck, 2 tunnel); B = (lev+8) | pc<<4 | 64 heights +2048 | 128 guest; end flags 1 zebra, 2 main junction, 4 signal, 8 dead end, 16 plain continuation, 32 junction plate, 64 tunnel mouth. Shader `world/citymat.ts`: aA Int16 (t·64, hw·64, d0·16, d1·16), aB Uint8 (kind, code, layer, seed); kinds <200 carriageway, 200 pavement, 201 kerb, 202 deck concrete, 203 verge, 204 retaining wall, 205 gutter, 206 vault, 207 headwall, 208 tunnel side wall.
Railings: per side a list of closed pieces found by sampling every 2.5 m and halving; they end .5 m clear of a crossing lane with a slope from .16 to full height over 7 m, and with an end cap at another deck. Lamps, trees and signals stand only where a parapet stands and no lane runs.
Physics side `game/ground.ts`: `ground(x,z,y,o,lite)`, a road counts when its surface is not more than .95 m above; pavement height .15·clamp((min(d0,d1)−1)/4,0,1); `collide()`, `inside()`, `cave()`, `sea()`.

### Road data pipeline (`tools/dev/world.sh [net]`, 3–6 min in the background, last line ALLDONE in wall.log)
1. `roads_build.py OUT` (road_*.npz + hgrid.npz + aside.npz → net.npz, ~200 s; `DUMP=file.npz` writes the state before the height solver). Order: load, snap, bay bridge, seams, trim, afloat, crossings, merge chains, displacement, smoothing, constraints, over/under passes, tunnels, relax, `roads_settle.settle()`.
2. `roads_settle.py`: height solver with pairs "level", "≥5.4 m apart", "let go"; decides every pair in 18 rounds.
3. `roads_mouths.py SRC` (tunnel mouths; stops if net.npz has them), `roads_aside.py SRC` (parallel roads give way sideways up to 4.5 m; run roads_build again afterwards). `dev/net2.sh` runs all of this in order.
4. `roads_pack.py OUT` → r_*.json, graph.json, road.idx; `lines.ts`; `buildings_pack.py OUT` → b_*.json, tall.json; `spans_pack.py OUT` → spans.json; `node tools/pub.mjs OUT --cells` → c_*.json.
Map of the roads as a picture: `dev/roadmap.py OUT.jpg x0 z0 x1 z1 metres_per_px [net.npz]`; clashes: `dev/clashes.py net.npz`. `hgrid.bin` for the Node tests = raw H of hgrid.npz (float32).
Heights at the pause: roads without a common junction closer than they should be by more than .3 m: 1,745 places (originally 4,404). Known leftovers: steps 5.6 m at (−42011,45716); seams (−17083,9977) (−17171,23741) (−17582,24630) (−6493,−14727) (46691,−4712); steps onto decks (34955,10839) (40777,11775) (42216,10566) (44424,10456) (41765,9459) (28821,8873) (29057,9890) (30406,9860) (31529,11243) (233,−9800) (2009,−11193) (6867,−10752); ramp deck too low (47848,15046); fuji hole (−26019,29904); 3,791 deck points below the land.
Offline checks: `dev/chk1.sh` (reach, steps, lanes, joints, through, clashes → chk/*.txt), `dev/chk2.sh` (cars driven along lanes: RAIL).

### Design for clean junction corners (to do, first part of the road work; put into `world/corner.ts`, used by `build.ts` and `ground.ts`)
Per node take the arms of `knot.w` (same height group, f 0 only, no open cut), sorted by the angle atan2(z,x) of their outward direction; the next arm in increasing angle lies on the right (right of (dx,dz) = (−dz,dx)). For each neighbouring pair build border lines from the strips' own vertices with a straight extension backwards by the half width and intersect them: corner C at distances s_i, s_j. Angle below 172°: T = r/tan(θ/2), r by the smaller street's class [14,12,9,7,5.5,4,3], at most 16 m and about 42 % of the arm; A = border_i(s_i+T), B = border_j(s_j+T); quadratic curve A–C–B with 4–7 segments: asphalt fan from C (kind 0, d −9), kerb strip 201 and pavement band 200 between the curve and an outer curve, verge 203 on unpaved streets; if only one arm is paved the band tapers to .35 m; heights = knot plane blended to the arms' edges. 172–188°: nothing. Above 188°: ring sector of pavement. Pavement strips of the arms are clipped at max(0, s+T). Junction disc radius hw instead of 1.12·hw. Kerbs keep their height round corners and drop only at the zebra. Physics: inside the triangle (C,A,B) barycentric a,b,c ≥ 0 with c² ≥ 4ab is asphalt; the pavement-height formula must match.
Ground beside streets looks like a patchwork of draped cloth: plan per near chunk a 512² map at 2 m (distance to building and road, angle, type) → planting strip, pavement, parking rows, yards.

### Water
Sea, river and lakes are water in the physics (`game/swim.ts`, wading depths per car). Still to do: reflections (previous frame, half resolution, ~12 steps, tiers mid and high), foam round piers, look at night and at sunset.

## 6. Earth and the 3D map (pictures done, no page code yet)

Pictures in `assets/pictures/earth`: `earth0` world by day 4096×2048; `earth1` grey, two sheets below each other: clouds, land+lights; `earth2` 118–152 E 24–50 N by day 3264×2496 with the game's own land laid in; `earth3` land+lights of that region; `…s` half size. Land/light coding: value = land·(.25+.75·light), 0 = water. Made by `tools/earth_s2.py`, `earth_wc.py`, `earth.py`. Credits when used: NASA Blue Marble and Black Marble, ESA WorldCover / Copernicus Sentinel-2 (CC BY 4.0).
Shader: local frame at the camera nadir, lat0 = 35.547 − cam.z/110990, lon0 = 139.79 + cam.x/(111320·cos lat); region mixed in with a 1.5° soft edge; sea colour mostly `uDeep` with .22 of the picture; merge into RGBA8 mip-mapped targets by a pass and free the sources. Extend the ground branch of the sky shader (`sky/sky.ts` BG, placeholders `uGlobe`, `uGlobeOn`) so land continues beyond the map border, loaded above ~2.5 km; own space shader above 45–60 km (the sky table ends at 60 km) with `ATMO_MARCH` from `sky/atmosphere.ts`; constant sun, night lights on the dark side, sun glint on water only, cloud shadows; volumetric clouds out and globe clouds in between 30 and 80 km; own terrain fades out at 120–200 km.
3D map: use the engine as the pane: `G.director` = map camera, game paused, `G.blind` false. Scale shared with the 2D map: dist = (height px/k)/(2·tan(fov/2)). One finger pans, pinch zooms, twist rotates, two fingers up/down tilt; mouse left pans, right rotates and tilts, wheel zooms to the cursor; tilt by distance (straight down when far, 45–55° when near); 150 m … 20,000 km. Setting `map3d` (default on) with a 2D/3D switch. Opened from the round minimap = close-up, from the menu = overview (`MapPane.near` exists). Daylight, no clouds, less haze; restore on close. Overlay with pins, names, arrow, route; navigation mode: pick a place → `guide(p)` + turn hints; list of places on phones.

## 7. Engine

Three.js r169, TypeScript, one page. Hillaire sky tables, ray-marched clouds (`CLOUD_U`), three shadow cascades plus one for the player's machine, HDR + MSAA, automatic exposure, distance packed into the HDR alpha (`encD`; the player's own machine and the cockpit write it NEGATIVE → readers use abs). Everything is drawn relative to the camera (`cam` in doubles; `matrixAutoUpdate=false`, `frustumCulled=false`). Tiers low/mid/high/ultra in `core/engine.ts`, chosen in `main.ts guess()`; goal 58 fps, ≤250–300 draw calls, ~1M triangles; tier low 90–140 calls.
Frame: view uniforms, light, clouds, atmosphere, terrain, city, `onWorld[]`, `onUpdate[]`, lamps, mask, occlusion, probe, shadows, `onPre[]`, main scene, fx, cockpit, clouds, film, post. `Engine.dark` = behind a closed curtain nothing is drawn. `Engine.grade`, `time`, `dayRate`, `fixedScale`, `resScale`, `maxPx`.
`Engine.stage` = the world set aside (only layer 1 drawn). `world/stage.ts` = the six road backgrounds (`STAGES`), `core/stage.ts` their light; `ui/show.ts` = title and hangar scene: `go` (with the way), `setAt` (at once), `restage`, `where`/`fits` (NO CHANGE keeps cars on the deck in the sky), `pickKind`; setting `road` in `game/store.ts`; choices in `ui/design.ts ROADS`; quick switch `.scn` in `ui/app.ts` (`nextRoad`, `sceneName`).
Shader library `core/glsl.ts`: `Surf`, `shade`, `sunShadow`, `ambientCube`, `envMap`, `skyOcc`, `lamps`, `applyAP`, noises. three declares `position` as vec3 → own attribute name for vec4. Call `r.state.reset()` after raw GL.
Dev parameters: `?tier=`, `?go=<start>,<ride>`, `?p=x,y,z,yaw,pitch,fov,hour&manual=1`, `fq=` size of facade pictures (≥2; 1 gives a GL warning).

## 8. Vehicles

Pack v3 (`veh/pack.ts`, `veh/model.ts`): forward −z, right +x, metres, ground at y=0; material kinds pbr 0, paint 1, rubber 2, chrome 3, lamp 4, screen 5, glass 6, glow 7, leather 8, carbon 9, wood 10; lamps head 1, tail 2, brake 3, left 4, right 5, rev 6, nav 7, strobe 8, cabin 9, drl 10, beacon 11, navr 12, navg 13; colour slots 1 paint, 2 second, 3 leather, 4 second leather, 5 rims, 6 calipers; ≤48 materials. Header `x.wheels` = [x,y,z,R,W]×4, `x.bt`.
Converter: `cd orbit/tools; AO=0 node vehicle.mjs OUT name` (quick), `dev/conv.sh name…` (final with ambient shading). Settings `vehicles.mjs`; material rules `c.m` are applied in order, every match overwrites, later rules must reset `lamp: ''`. Fighters are read from `flight/src/assets/models/*.skm` by `air.mjs`. Viewer `dev/pv.cjs`, originals `dev/ov.cjs`, thumbnails `tools/thumbs.mjs`.
Cars (13): ghost gls turbo rover monster ray kei kiri coupe goblin ranger formula formula2 (`game/cars.ts`). Aircraft (8): cessna a320 f16 f22 f15e su57 rafale sst (`game/planes.ts`). Models in the repository, not converted: b2 manta an26 chinook quad drone cargo carrier carrier2 capsule station balloon apollo bus lorry civil/cars container catering; older packs without use: xb70 heli police boat ski racer.
To do on models: `th_ghost` picture shows purple glass; final ambient shading of the eight aircraft; paint slots of kiri/ray/coupe/fighters; fan blades; fin paint edge of the sst; suspension parts where missing; car bodies smoother; the Rolls-Royce emblem check.
Car cabins `veh/pit/cabin.ts`, `cabs.ts`, `dash.ts`, `cpages.ts` (instrument pages: to be unified, one design with small differences by car). Aircraft cockpits `veh/pit/{kit,parts,shell,jets,deck,light,pages,pit}.ts`.
X-ray view plan (`game/xray.ts`): ghost body with rim light; arm r .015 #d5dce4, tie rod .009 #f2c94c, anti-roll bar .011 #4a8fe7, subframe .016 #4b525c, coil radius .052 wire .0065 seven turns, damper r .024 #23272d, rod .0095 #eef2f6, knuckle #8a929c.
Character plan: Rocketbox avatars through Blender into compact JSON (8–10k triangles, 1024 textures), bone matrices in a texture.

## 9. Physics

`game/body.ts`, 240 steps a second. Cars: `game/car.ts` (`Car`, `as` = abs, tc, esc, steer, auto, drift, lsd), `game/tyre.ts`, `game/drive.ts CarRide`; in reverse the brake pedal is the throttle; `game/clash.ts` boxes between machines (15 axes), `game/swim.ts` water, `world/bumps.ts` humps and road roughness (more kinds of speed bumps to do: round, raised crossing, rubber, cushions, painted only).
Aircraft: `game/plane.ts`, `game/aero.ts` (`needle()` = calibrated airspeed), `game/planes.ts`, `game/pilot.ts` (autopilot, judge), `game/fly.ts PlaneRide`. Signs p=−ωz, q=+ωx, r=−ωy; α = atan2(−uy, −uz). Laws 'easy', 'std', 'real'. The new law for 'real' with high angles of attack: full request in `SPEC_FLIGHT_REAL.md`.
Benches: `npx esbuild test/fly.ts --bundle --platform=node --format=cjs --outfile=$W/fly.cjs --log-level=error && node $W/fly.cjs f16`; the same way `test/polar.ts`, `test/measure.ts` (`DATA=$W/out2 node measure.cjs ghost ray`), `test/car.ts`.
Values measured before the pause (the "before" column for the new law): f22 take-off roll 400 m at 174 kt, stall 121/116 kt, M1.38 low, 1.55 dry high, 2.17 with afterburner, climb 215 m/s, roll 221°/s, turn 8.9 g, glide 9.7, landing 143 kt 679 m; cessna 293 m/62 kt, stall 51/45 kt, 122 kt, 722 fpm, 65°/s, 9.6, 111 m; a320 1066 m at 151 kt, stall 156/110 kt, M.86; f16 M1.25 low, M2.01 at 11.5 km, 217 m/s, 272°/s; f15e M2.19 (goal 2.5); su57 M2.05; rafale M1.83; sst M1.70 at 300 m (unreal), M1.96 at 17.5 km (goal 1.7).
Real figures: Cessna 172S stall 48–50/40 kt, 126 kt, 730 fpm, 293 m, landing 175 m, glide 9; A320 stall 148/108 kt at 64 t, MMO .82, 1500–1800 m, landing 1000–1400 m; F-16C M1.2 low, M2.0 high, 254 m/s, 240–324°/s; F-22 M1.76 dry, M2.25; F-15E M2.5; Su-57 M2.0; Rafale M1.8; SST M1.7 at 60,000 ft; XB-70 246 t, S 585, b 32, 6×84/128 kN, M3.1.
Cars 0–100 s / 400 m s / top km/h: ghost 4.69/12.82/250, gls 5.35/13.57/250, turbo 2.90/10.65/338, rover 5.03/13.25/250, monster 4.45/14.80/121, ray 16.42/20.71/161, kei 18.42/20.95/134, kiri 5.30/13.45/282, goblin 2.57/10.11/339, ranger 13.75/19.65/180, formula 2.82/9.10/357, formula2 3.20/10.03/269.

## 10. UI

One system: slanted vermilion PLAY with white slashes, hatched bar, chevrons, big condensed English word with a small Korean gloss; no boxes, words and thin lines over the picture; slant −14°. Palette `ui/ink.ts`: INK #0B0E14, BONE #F4F1EA, VER #FF4B2B, AMB #FFB23D, SKY #56D4FF, OK #5CF2B0, green HUD #6CFF9C. Type Saira Condensed + Pretendard. Selectable designs (`game/store.ts`): direction control, pedals, dials, flight HUD, lever, road background.
Files: `ui/app.ts` (screens, travel, activities, swap), `show.ts`, `worldmap.ts`, `mini.ts`, `pause.ts`, `settings.ts`, `hud.ts`, `flight.ts`, `green.ts`, `touch.ts`, `stick.ts`, `opt.ts`, `where.ts`, `garage.ts`, `swap.ts`, `lost.ts`, `activities.ts`, `manual.ts`, `keys.ts`, `credits.ts`, `ui.css`. A class name in `ui.css` is global: look whether it exists before using a new one (`.ctr` belongs to the flight HUD).
Storage keys `orbit.set.1`, `orbit.save.1`, `orbit.live.1`, `orbit.lean.1`.

## 11. Sound

`game/audio.ts` (buses, one-shots, music with `mus0.mp3`, loop 18.462–55.386 s), `game/motor.ts` (11 synthesised engine voices). Packs: `python3 orbit/tools/sounds.py orbit/assets/sound/nm $W/out2` → snd0.json, snd1.json, mus0.mp3. 43 named takes in `assets/sound/nm`, originals in `raw` (`labels.json` id → name). Paid for already, so never generate them again. Not generated yet: engine textures (v8 high/low), several crash/scrape/glass/metal impacts, bomb release, missile hit, building collapse, rubble, flares, bullet hits, falling bomb, rain, rain on canopy, thunder near and far, catapult, arresting wire, engine start and restart, cockpit warning voice, helicopter rotor, rocket, boats.

## 12. Test tools (in the work folder after `keep.py load`)

- `rp.sh "name|step;;step" …` runs steps on pages that stay open (first letter: p,q portrait 390×844 touch; l,m landscape 844×390 touch; d desktop 1280×720). `BUILD=1` builds first, `TL` seconds, output live in `live_<page>`; run long ones in the background. Steps: `open:query[@scale]`, `js:`, `file:`, `wait:`, `shot:label` → `r_<page>_<label>.jpg`, `click:`, `tap:`, `mouse:sel`, `drag:`, `wheel:`, `key:KeyW:ms`, `shut:p,l`. `c6.py PAGE cols w h label…` makes a contact sheet. Opening a page takes 31–60 s (software rendering).
- Page helpers: `w.js` (`UP()` start the drive, call it twice; `TK(sec)`), `stg.js` (`STG(kind,car,sec)` road backgrounds, `SHARP(k)`, `NOUI(1)`, `FRZ(n)`), `scn.js` (`RDY()`, `TAP('road')` timed way, `SCN('hex')` quick switch), `hg.js` (`HGI()` into the hangar from play, `HGO('계속')` back; written, not run yet), `uit.js` (`OVR()` overlapping controls, empty = none), `chk.js`, `dive.js`, `dip.js`, `lmp.js` (lamps by night), `rv.js` (reversing), `tun.js` (tunnels), `ray.js`, `cr.js` (crashes), `gx.js`, `perf.js`, `cost.js`.
- World without a browser: `wd.sh "mode args" …` modes `drive`, `rail <area> <car> runs sec vmax`, `wild`, `spot <car> x z yaw sec`, `stream`; `slow.sh` low-speed handling; `cl.sh` clashes; `dive.sh` water; `ct.sh`, `at.sh`, `atk.sh` activity robots; `mem.cjs` memory; `guard.cjs` coming back after the page was thrown out.
- Pictures of places: `go.sh W H frames "tier=mid&fq=128" "x,y,z,yaw,pitch,fov,hour" …`; start pictures `pics.sh id…`; numbered sheets of the road backgrounds `sheet_road.py`.
- While `world.sh` repacks the data, open test pages cannot travel ("no move").

## 13. Known issues and things not looked at yet

Pictures: blue phone-box or vending prop on pavements; patchwork ground beside streets, odd grey corner pieces; far towers with uniform walls; clouds as soft blobs with flat bottoms, night clouds dark with bright rims; stars too many; very orange dusk at 18:00; rivers without reflections; striped walls beside the Fuji south road; trees on navy ground at (−20000,900,3000); seam between Fuji and bay on the map sheet; second line of the minimap dim; deck rim makes AIR/ROAD hard to read in portrait; ground texture smears at flat angles; building walls reach only 4 m below their base; no traffic and no parked cars; crashed aeroplane still looks complete.
Behaviour: page loads 103 files / 43.7 MB before the title (make it less); first frames after boarding slow; city run robot reaches 3 of 20 gates; a car dropped on another creeps; kei jitters at full lock at 30 km/h.
Never looked at: ray and kei wheels rolling, credits page, desktop design panel, settings pages in portrait except the main ones, steering by buttons/wheel/tilt, touchdown smoke, blast at full quality, start lights, layout editor, bump close-ups, drift course, hills, island at night, result cards, deliveries, GOALS tab, water at night and sunset, tunnel lighting while driving, wind and cloud settings, sounds renewed after returning on a real phone.
Reported twice by the user as not solved: the page being thrown out on phones, sound gone after coming back. Code for both is live, but only a real phone can show it.

## 14. Older unfinished code worth a look

`notes/old_spaceplane_drone_wip.patch`: unfinished change to the old game (`flight/`), never applied: spaceplane, fast drone and supersonic airliner with thin-air flight, reaction control, heating and a drone camera. Useful for the rare craft and the spaceship.

## 15. Candidates for further assets (check the licence again before use)

Sketchfab ids: 737 cockpit d463256f98654b36af019d2d88bd5bbe, knobs and dials 57a2d1021915495bac14cd880d52390e, UH-1Y d4b8bcdb83df4335883b238ea167ee4a, Alouette II ebfc77d41a0641d6a4f422f23e8a4a36, Range Rover L405 69710b943776432b9f7b9f75842c15ff, 1975 911 8568d9d14a994b9cae59499f0dbed21e, street props e9a1050ada83417592fc3233cb6a4c0a 5849c107ecb7472bb1eef028f5b97f0d 188e5d8dd2cb4f098871b5dd5f6fa990 fc52f80909ba466c8b786bb2dada5dab 6dfa32e7ec614362a29fd950b87212ca cbb20b6c0e0f4312bce9ceb0a6bedcd8. PLATEAU (3D city models of Tokyo) needs its hosts allowed in the environment first; ask the user.
Rocketbox picks: hero Male_Adult_09 or Female_Adult_08/13; story people Construction_Male_02/05, Female_Adult_07/08, Pilot_Male_01, Male_Adult_18, Business_Female_02/04; ramp staff Construction_Male_07/08, Pilot_Female_01; pedestrians Female_Adult_01,02,05,07,09,12–14, Male_Adult_02,05,06,08,10–12,14,16,17,20.
