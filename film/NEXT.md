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

## Prologue plan v2 - "THE LAST BROADCAST", 7.5 s = 180 frames, shots 20/21/22/23 (user: the TV must show the nuclear war bulletin; a bit longer)
Rule: fictional and generic - no real countries/leaders/news brands, a stylised fictional map, no bodies. Humanity is shown by *absence*
(set table for three, steaming cups, a chair pushed back, front door ajar, child's drawing of a tree on the wall, rubber duck on the floor).

Set (Poly Haven CC0 via the `src/vehicles.py` loader pattern): `Television_01`/`television_02` on `CoffeeTable_01`, `Sofa_01`, `standing_picture_frame_01`,
`mantel_clock_01`, `rubber_duck_toy`, `WoodenTable_01` + dining chairs; plaster walls, window with cloth curtain, door ajar; dusk key from the window + TV glow.
TV screen = generated 4:3 frame sequence (`post/prologue_tv.py`, PIL + numpy, Korean via wqy-zenhei): scanlines, phosphor bloom, curvature in the shader.

- **20 "an ordinary evening" (36f)**: black -> warm dusk room, steam from three cups, TV plays a cheerful children's programme (bouncing shapes, cartoon sun),
  child's tree drawing on the wall (foreshadows the seed). Slow dolly-in from behind the sofa. Audio: jingle, cutlery-less quiet.
- **21 "the bulletin" (60f)**: the programme is cut by static and an alert tone; red "긴급 속보" banner; stylised world map with two blobs and launch arcs;
  lines scroll: "핵미사일 발사 감지", "전 지역 공습경보", "즉시 지하 대피소로 이동하십시오"; a countdown "도달 예상 00:03:12" that runs fast;
  muffled announcer babble under the tone. Camera keeps pushing in to the screen; focus racks from the cups to the screen; a chair is pushed back (keyed),
  the front door is ajar (cold light line). The room is empty - they ran.
- **22 "the flash" (36f)**: countdown hits 00:00, screen = colour bars + "신호 끊김"; the window goes white without sound (window light x40 for 3 f + post
  whiteout `K` 0->1->0), window-bar shadows sweep the wall, cups/photo/duck tremble, 6 f shock shake; hard cut to black; 4 f silence + ringing tone.
- **23 "afterward" (48f)**: same framing, years later: dust-grey, window empty, sand drifting in, cups dry, TV dead glass with one last static flicker,
  child's drawing faded; time-lapse (day-cycle infrastructure) sweeps light through the window; camera glides out through the window frame and dissolves
  (8f) to the first frame of shot 1 (dead road, golden hour). Audio: wind, then the score starts.
- Assemble: `ORDER = [20, 21, 22, 23, 1..7, 8, 9, 10]`, fade-in moves to shot 20, score offset +7.5 s, `RENDER_ARGS[20..23] = ['--samples','28', ...]`.
  Cost ~1 h of render. Fallback if credits are short: skip the 3D room - render only the TV + screen sequence in a dark void with dust and the cups.
