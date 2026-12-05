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
