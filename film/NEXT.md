# Next steps (written so work can resume after a context or usage reset)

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

## Prologue plan (detailed) — "THE LAST BROADCAST", ~5 s = 120 frames, shots 0a (48f) / 0b (36f) / 0c (36f)
Rule: no real countries/leaders/news brands, no bodies. Humanity is shown by *absence* (set table, photo, child's toy).

Set (Poly Haven CC0, 2k glTF via `src/vehicles.py` loader pattern): `Television_01` (or `television_02`) on a `CoffeeTable_01`/shelf, `Sofa_01`,
`standing_picture_frame_01` on the TV, `mantel_clock_01`, `rubber_duck_toy` on the floor, two teacups (simple lathe) with steam on the table,
walls/floor/ceiling boxes with `facade_interior`-style plaster, a window with curtain (cloth mat), dusk light + TV glow only (low-key).
- **0a (48f) "the bulletin"**: black -> TV glow fades in; slow dolly-in from behind the sofa towards the screen (lens 35, f/2). Screen = generated frame sequence
  (`post/prologue_tv.py`: PIL/numpy, 4:3, scanlines, phosphor bloom; bulletin bars, "속보 / BREAKING", abstract radar rings, ticker "긴급 경보 — 즉시 대피하십시오").
  Image-sequence emission material (strength ~3) + glass reflection. Audio: muffled announcer babble (formant noise), then an attention tone.
- **0b (36f) "the flash"**: the alert tone rises; the screen goes to rings and "SIGNAL LOST"; the window behind turns white: keyed sun/area light spike
  (x40 for 3 f) + post whiteout `K` (0->1->0) + 6 f shock shake; shadows of the window bars sweep the wall; photo frame and cups tremble; hard cut to black,
  4 f of silence with a high ringing tone.
- **0c (36f) "afterward"**: same framing, years later: dust-grey, window empty, sand drifting in, TV dead glass with a last static flicker, duck toy and photo
  dusty; time-lapse via the day-cycle infrastructure (sun sweeping through the window); camera glides back out through the window frame and the shot dissolves
  (8f) into the first frame of shot 1 (the dead road at golden hour). Audio: wind, then the score starts.
- Assemble: prologue shots get numbers 0 (a/b/c as 20, 21, 22 if needed); `ORDER = [20, 21, 22, 1..7, 8, 9, 10]`; fade-in moves to the prologue; score offset +5 s.
- Cheaper fallback if credits are short: skip 3D interior for 0a - render only the TV (model + screen sequence) in a dark void with a dust-lit room hint.
