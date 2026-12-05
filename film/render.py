"""Render driver.   python render.py --shot 1 [--frames 1-72] [--still 36] [--scale 0.5] [--samples 16] [--out DIR]

Each shot is built in its own fresh Blender session (own process) so the BVH only holds what the shot needs.
"""
import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from src import core  # noqa: E402
from src.core import bpy  # noqa: E402


def export_cameras(sc, n, outdir):
    import json
    cam = sc.camera
    out = {'w': sc.render.resolution_x, 'h': sc.render.resolution_y, 'sensor': cam.data.sensor_width, 'frames': []}
    for f in range(1, n + 1):
        sc.frame_set(f)
        cam = sc.camera
        m = cam.matrix_world
        rec = {'pos': list(m.translation), 'R': [list(r) for r in m.to_3x3()], 'lens': cam.data.lens}
        rec.update(core.FRAME_EXTRA.get(f, {}))
        out['frames'].append(rec)
    sc.frame_set(1)
    suns = [o for o in bpy.data.objects if o.type == 'LIGHT' and o.data.type == 'SUN']
    if suns:
        from mathutils import Vector
        out['sun'] = list(suns[0].matrix_world.to_3x3() @ Vector((0, 0, 1)))
    with open(os.path.join(outdir, 'camera.json'), 'w') as fh:
        json.dump(out, fh)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shot', type=int, required=True)
    ap.add_argument('--frames', default=None, help='a-b (1-based local frames)')
    ap.add_argument('--still', default=None, help='frame or comma-separated frames')
    ap.add_argument('--scale', type=float, default=1.0)
    ap.add_argument('--samples', type=int, default=16)
    ap.add_argument('--min-samples', type=int, default=4)
    ap.add_argument('--threshold', type=float, default=0.04)
    ap.add_argument('--out', default=os.path.join(HERE, 'out'))
    a = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

    from src import shots, shots_b  # noqa: F401
    for _m in ('ending', 'prologue'):
        try:
            __import__('src.' + _m)
        except ImportError as e:
            print('optional module', _m, 'not loaded:', e)
    sc = core.reset()
    core.setup_render(sc, a.scale, a.samples, a.min_samples, a.threshold)
    n = shots.SHOTS[a.shot](sc)
    from src import retime
    n = retime.apply(bpy, sc, a.shot, n)           # slower action, continuous camera (shots 1-7)
    sc.frame_start, sc.frame_end = 1, n
    outdir = os.path.join(a.out, f's{a.shot:02d}')
    os.makedirs(outdir, exist_ok=True)
    core.DEPTH_NODE.directory = outdir
    export_cameras(sc, n, outdir)
    t0 = time.time()
    if a.still is not None:
        for fr in [int(x) for x in str(a.still).split(',')]:
            sc.frame_set(fr)
            sc.render.filepath = os.path.join(outdir, f'still_{fr:04d}')
            bpy.ops.render.render(write_still=True)
            print(f'STILL {fr} done in {time.time() - t0:.1f}s ({sc.render.filepath}.exr)')
        return
    f0, f1 = 1, n
    if a.frames:
        f0, f1 = [int(x) for x in a.frames.split('-')]
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.filepath = os.path.join(outdir, 'f_')
    bpy.ops.render.render(animation=True)
    print(f'SHOT {a.shot} frames {f0}-{f1} done in {time.time() - t0:.1f}s ({(time.time() - t0) / max(1, f1 - f0 + 1):.2f}s/frame)')


if __name__ == '__main__':
    main()
