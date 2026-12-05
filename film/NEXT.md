# Next steps (written so work can resume after a context or usage reset)

## CURRENT STATE (update this block first)
- Film order (post/assemble.py): prologue 20,21,22,23 -> main 1..7 -> ending 8,9,10 -> end card (title page + credits page). Total 1662 frames = 69.25 s.
- `pipeline.py` renders every missing shot in ORDER (prologue first, room shots use RENDER_ARGS scale 0.7 / 24 spp, others 0.667 / 20 spp), grades, encodes
  `out/film.mp4`, copies to `renders/the_last_seed.mp4` and pushes.  `out/STATUS.txt` = log, `out/STOP` stops it.  Never change START of existing shots after
  they were graded without `rm out/final/g_*.png` (global frame numbers shift).
- Score: `audio/score_full.py` -> `out/score.wav` (prologue + original score for shots 1-7 offset 19.75 s + ending + end card). Already generated.
- Post: `post/film.py` (fog/rays/bloom/grade); teal-and-blue split-tone exists but is OFF (`tb=0.0`, user wanted the original colour); streak bloom disabled;
  black-band (sky sliver clamp), out-of-focus edge speckle and ragged distant-edge fixes are in.  `post/shotlooks.py`: LOOKS[20..23] room look (exp 2.2),
  LOOKS[8..10] ending looks.
- Prologue: `src/prologue.py` (cameras, timeline, lights), `src/roomhq.py` (PBR shell, real Poly Haven props, hall behind the door, realism pass, air volume),
  `src/blast.py` (deterministic master-time physics: glass shards, books, frames, plants, mugs, curtains, plaster chips), TV footage `post/prologue_tv.py`
  -> `assets/gen/tv` (git-ignored, regenerate with `python post/prologue_tv.py --out assets/gen/tv --frames 0-155`).
- Known open items: robot-eye reflection continuity S21 -> S8 is only approximate; room sofa area slightly brighter via `sofafill` light; resolution is
  low by design (Cycles 852x356 / 896x375 upscaled to 1920x804 scope in a 1080p canvas) - re-render selected shots at higher scale if desired.


## State
- `pipeline.py` runs unattended (render -> grade -> title -> encode -> commit/push `film/renders/the_last_seed.mp4`).
  It reloads `post/assemble.py` every loop: add shots to `ORDER` / `LEN` there (and an optional `RENDER_ARGS[shot]`) and it renders them.
  `out/STATUS.txt` is its log. Create `out/STOP` to stop it. Restart: `setsid nohup <venv python> pipeline.py >> out/pipeline.log &`.
- Shots 1-7 + title card = film v1 (744 frames, 31 s). Score: `audio/score.py` -> `out/score.wav`.

## To add (user requests)
1. **Prologue (short, ~4-5 s, shots 0a/0b, before shot 1)**: a dim living room, a CRT TV shows a fictional emergency news bulletin
   (generic text, no real places/people), alert tones, then a white flash through the window, the TV dies to static and goes dark,
   dust settles on the empty room, then cut to the empty dead road of shot 1. Shows humanity gone in a few seconds.
2. **Ending (shots 8-10, ~11 s)**: *shot 8 starts on the reflection in the robot's eye* (the green, living world seen in the pupil), then the
   camera pulls back from the face while time-lapses: sun cycles, clouds, leaf seasons, tree 1x -> 2.5x, grass/meadow spreading, robot rusts and
   grows moss. Shot 9: crane up over the valley (moss on towers, houses, turbines, bird flock, lights come on at dusk).
   Shot 10: blue hour, lantern strings and a swing left by people, the old rusted robot turns his head, smile-lids, ears up, seed light warm; pull back.
3. **End card**: seed icon, rising warm light particles, tagline, credits (CC0 assets by Poly Haven, Blender Cycles, numpy-synthesised score).
4. **Score**: extend `audio/score.py` for prologue (TV hiss, alert tone, blast, silence) and ending (clock ticks, swell, resolution).

## Already prepared (infrastructure, untested visually)
- `src/sky.py` returns `sky_nodes`, `cloud_z`; `src/core.py` `FRAME_EXTRA` -> per-frame `sun`, `fog_amb`, `fog_sun`, `rays` in camera.json;
  `post/film.py` uses them. (`expo` per-frame exposure is NOT wired yet.)
- `src/mats.py`: `moss` and `lit` Value nodes on facade materials, `season` HueSaturation on leaf, `sand(meadow=True)`.
- `src/shots_b.py` `hill_world(..., meadow, sky_over)` and `hill_world.gfn` (terrain height incl. far dunes).
- Design notes: tree = same `grow_tree` call as shot 7, root empty scale keyed 1 -> 2.5; robot rust/moss via keyed Value in each robot material;
  grass reveal by keyed radius in the grass material; the world (houses, turbines, lights) lies SOUTH of the hill (y < 86); in shots 9-10 the robot
  yaw faces south (theta = pi - 0.45) and the camera sits behind-right of him.

## PLAN v3 (supersedes v2) - story spine: the child's tree drawing + a seed in a jar -> the robot keeps both -> the tree he plants matches the drawing
Total target ~57 s: prologue 10.5 s, shots 1-7 27.5 s, ending 15.5 s, end card 5 s.  Every cut is motivated; see the continuity rules below.

### Prologue "THE LAST BROADCAST" (shots 20-23, 252 f = 10.5 s), one room, one camera axis, same set in every shot
Set: living room at dusk. Poly Haven CC0 (loader like `src/vehicles.py`): Television_01/television_02 on CoffeeTable_01, Sofa_01, WoodenTable_01 + chairs,
mantel_clock_01, rubber_duck_toy; window with a cloth curtain; front door; on the wall the child's **tree drawing** (user-supplied image, `film/assets/user/child_drawing.png`);
on the sill a **jar with a bean/seed** and cotton (child's experiment). The little teal robot (our hero, factory-fresh paint, dusty) sits on the sofa as the child's companion.
No people shown: three place settings with steaming cups, one chair pushed back, front door ajar.
TV = user-supplied news stills (`film/assets/user/tv_*.png`, see prompts) with slow push, broadcast overlay made in `post/prologue_tv.py`
(scanlines, phosphor bloom, curvature in the shader). **Text is minimal**: only the first banner "속보"; later only alarm screens carry text ("공습경보 / 즉시 대피") and a countdown.
- **20 (60f) evening news**: black -> dusk room + TV glow; the news starts at once (no children's programme): banner "속보", skyline footage; the robot watches, antenna
  up; slow dolly-in from behind the sofa; drawing on the wall and the jar on the sill are visible in the frame edges (plants for later).
- **21 (60f) escalation**: footage cuts: distant cloud over a city, jammed highway of fleeing cars, siren tower; the alert tone; red alarm screen with the countdown; the robot's head
  turns to the door then back; chair pushed back, door ajar (cold line of light); camera keeps pushing in, focus racks cups -> screen.
- **22 (36f) the flash**: countdown 00:00, colour bars; the window goes white silently (window light x40 for 3 f + post whiteout K 0->1->0), shadows of the window bars sweep the wall,
  shock shake, the **drawing is torn off the wall and drifts/falls to the floor** (hand-keyed fall with paper flutter), cups slide, the TV tips, the robot is knocked back. The flash is the
  transition (no hard cut): the white fades *into* the next shot's window light.
- **23 (96f) years later -> he leaves**: same framing; the white resolves into a dusty room, sand drifting in, TV dead glass; day-cycle time-lapse sweeps the light; the robot (half-buried
  in dust, eye dark) reboots: eye lights, ears up; stands, picks the drawing off the floor, shakes off dust, folds it into his backpack, takes the seed jar from the sill (the seed starts to glow
  warm in his hand - this is the glowing seed of shot 1), walks out through the open door; camera follows behind him into the light; the doorway light dissolves (12f, light-on-light) into shot 1's golden
  dead road. Robot animation reuses the rig: sit_pose -> stand -> handR IK (pick up) -> `R.speed_cad` gait.
- Assemble: `ORDER = [20,21,22,23,1..7,8,9,10]`, fade-in moves to shot 20, score offset +10.5 s, per-shot `RENDER_ARGS[20..23] = ['--samples','28', ...]` (interior GI).

### Ending (shots 8-10 + drawing finale, 372 f = 15.5 s) + end card (120 f = 5 s)
- **8 (120f)**: opens on the *reflection in the robot's eye* (extreme close-up: the living world mirrored in the pupil), pull back from the face while time-lapses
  (sun cycles, clouds, leaf seasons, tree 1x -> 2.5x, grass/meadow, robot rusts + moss). **9 (108f)**: crane up over the valley (moss on towers, houses, turbines, birds, lights come on at dusk).
- **10 (144f)**: blue hour, lantern strings + swing left by people; the old rusted robot turns his head, smile-lids, ears up, seed light warm; he takes the folded drawing from his
  backpack, unfolds it with rusty fingers and holds it up beside the real tree - the drawn tree and the real tree **match** (camera and drawing scale aligned) - push in until the drawing
  fills the frame; the world fades away (it is the drawing's paper that remains) -> **the drawing becomes the end card**: paper texture, warm vignette, drifting light motes,
  title "THE LAST SEED / 마지막 씨앗", tagline, credits (CC0 assets by Poly Haven, Blender Cycles, numpy-synthesised score). Last render frame == first end-card frame.

### Quality bar (applies to all new shots)
- Path-traced GI, interior 28-32 spp + OIDN, indirect clamp (no fireflies), motivated light only (window dusk key, TV glow, door light), small volume box for window dust shafts, DOF rack focus,
  motion blur on, no unmotivated shake (shake only on the blast), film grain/bloom/ACES grade like shots 1-7.
- Poly Haven assets at 2k, drawing at 4k as a material (paper bump + crayon wax sheen + fold lines), TV glass reflections of the room, scanlines/phosphor/curvature, no moire.
- Continuity: same camera axis and set dressing 20->23 (cup/chair/door/duck positions logged in code), progressive dust (keyed, never popping), lighting direction consistent with the window,
  object permanence (the drawing is on the wall until it falls, then on the floor until he lifts it, then in his pack until the end), 180-degree rule, no cut without a match (action, light or graphic).
- Checks before render: low-res stills of first/last frame of every shot against its neighbour; EXR check for fireflies; contact sheet review of the full film.

### Image prompts for the user (files go to `film/assets/user/`)
1. `child_drawing.png` (hero asset, portrait 3:4, >= 2048x2730, flat scan, no perspective): "A child's crayon and colored-pencil drawing on slightly yellowed, lined-free white paper: a big
   round green tree with an orange-brown trunk, a bright yellow sun in the corner, blue sky stripe and green grass stripe, a small boy and a small teal round-headed robot with a red scarf and two antennae
   holding hands under the tree, wobbly innocent lines, waxy crayon texture, paper grain, tiny torn tape marks at the top corners, no text, no border, evenly lit flat scan, top-down."
2. `tv_skyline.png` (4:3, 1600x1200): "Documentary news footage, telephoto shot from a rooftop at dusk of a huge modern city skyline with a distant towering mushroom cloud rising on the horizon, orange glow, heat haze,
   slightly shaky broadcast video look, soft interlaced video softness, no text, no logos."
3. `tv_highway.png` (4:3): "News helicopter aerial view of a multi-lane highway completely jammed with thousands of cars at sunset, everyone fleeing the city, smoke on the horizon, broadcast video look, no text."
4. `tv_siren.png` (4:3): "A civil defense air-raid siren tower on a rooftop against a blood-red dusk sky, empty street below, grainy news footage look, no text."
5. optional `tv_map.png` (4:3): "Dark blue stylised world map on a news graphic, no country names, glowing red arcs of missile trajectories between two unnamed continents, broadcast graphics, no text."
