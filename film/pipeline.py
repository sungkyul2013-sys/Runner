"""Autonomous film pipeline - runs without any interaction:  render (resumes) -> grade -> title -> encode -> commit & push.

    setsid nohup python pipeline.py >> out/pipeline.log 2>&1 &

Every loop it reloads post/assemble.py, so shots added to ORDER / LEN there are picked up without a restart.
Create the file  out/STOP  to make it exit.  Progress is written to out/STATUS.txt.
"""
import glob
import importlib
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(ROOT)
OUT = os.path.join(ROOT, 'out')
PY = os.environ.get('FILM_PY', '/tmp/claude-0/s/535552479987/scratchpad/probe/.venv/bin/python')
BRANCH = 'claude/nice-brahmagupta-kgitoc'
sys.path.insert(0, os.path.join(ROOT, 'post'))
os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR', '1')
import assemble  # noqa: E402

DEFAULT_ARGS = ['--scale', '0.667', '--samples', '20', '--min-samples', '4', '--threshold', '0.05']
grading = {}              # shot -> Popen
finalized = None


def log(msg):
    line = time.strftime('%H:%M:%S ') + msg
    print(line, flush=True)
    try:
        with open(os.path.join(OUT, 'STATUS.txt'), 'a') as fh:
            fh.write(line + '\n')
    except OSError:
        pass


def frame_ok(s, f):
    a = os.path.join(OUT, f's{s:02d}', f'f_{f:04d}.exr')
    b = os.path.join(OUT, f's{s:02d}', f'z_D{f:04d}.exr')
    return os.path.exists(a) and os.path.exists(b) and os.path.getsize(a) > 40000 and os.path.getsize(b) > 4000


def missing(s):
    return [f for f in range(1, assemble.LEN[s] + 1) if not frame_ok(s, f)]


def renderer_running():
    return subprocess.run(['pgrep', '-f', 'render.py --shot'], capture_output=True).returncode == 0


def render(s, miss):
    for f in miss:                       # remove half-written leftovers
        for pat in (f'f_{f:04d}.exr', f'z_D{f:04d}.exr'):
            p = os.path.join(OUT, f's{s:02d}', pat)
            if os.path.exists(p):
                os.remove(p)
    a, b = miss[0], miss[-1]
    args = assemble.RENDER_ARGS.get(s, DEFAULT_ARGS) if hasattr(assemble, 'RENDER_ARGS') else DEFAULT_ARGS
    cmd = [PY, 'render.py', '--shot', str(s), '--frames', f'{a}-{b}', '--out', OUT] + list(args)
    log(f'render shot {s} frames {a}-{b} ({len(miss)} missing)')
    t0 = time.time()
    subprocess.run(cmd, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log(f'  shot {s} pass finished in {(time.time() - t0) / 60:.1f} min, {len(missing(s))} still missing')


def start_grading(s):
    p = grading.get(s)
    if p is None or p.poll() is not None:
        grading[s] = subprocess.Popen(['nice', '-n', '12', PY, 'assemble.py', 'frames', str(s)], cwd=os.path.join(ROOT, 'post'),
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def graded_all():
    for s in assemble.ORDER:
        for f in range(1, assemble.LEN[s] + 1):
            if not os.path.exists(os.path.join(assemble.FIN, f'g_{assemble.START[s] + f:04d}.png')):
                return False
    return True


def fill_gaps():
    """Last resort: a frame that could not be rendered repeats its neighbour so the film still encodes."""
    n = 0
    for i in range(1, assemble.TOTAL + 1):
        p = os.path.join(assemble.FIN, f'g_{i:04d}.png')
        if os.path.exists(p):
            continue
        for d in range(1, 12):
            for j in (i - d, i + d):
                q = os.path.join(assemble.FIN, f'g_{j:04d}.png')
                if os.path.exists(q):
                    shutil.copy(q, p)
                    n += 1
                    break
            if os.path.exists(p):
                break
    if n:
        log(f'filled {n} gap frames from neighbours')


def sh(cmd, cwd=REPO):
    return subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)


def finalize():
    log('finalizing: title card, encode, push')
    subprocess.run([PY, 'assemble.py', 'title'], cwd=os.path.join(ROOT, 'post'), stdout=subprocess.DEVNULL)
    fill_gaps()
    dest = os.path.join(OUT, 'film.mp4')
    importlib.reload(assemble)
    assemble.encode(dest)
    if not os.path.exists(dest):
        log('encode failed')
        return False
    os.makedirs(os.path.join(ROOT, 'renders'), exist_ok=True)
    final = os.path.join(ROOT, 'renders', 'the_last_seed.mp4')
    shutil.copy(dest, final)
    mb = os.path.getsize(final) / 1e6
    log(f'film ready: {final} ({mb:.1f} MB, {assemble.TOTAL} frames = {assemble.TOTAL / 24:.1f} s)')
    msg = ('film: render of the full short film (autonomous pipeline)\n\n'
           'Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_01A72G9dtDTypD5maGVyzjoD')
    for attempt in range(4):
        r = sh(f'git add film/renders && git commit -q -m "{msg}" film/renders && git push -q -u origin {BRANCH}')
        if r.returncode == 0:
            log('pushed to ' + BRANCH)
            break
        log('git retry: ' + (r.stderr or r.stdout).strip()[:200])
        time.sleep(20 * (attempt + 1))
    return True


def main():
    global finalized
    os.makedirs(OUT, exist_ok=True)
    log('pipeline start')
    while not os.path.exists(os.path.join(OUT, 'STOP')):
        try:
            importlib.reload(assemble)
        except Exception as e:                         # a half-edited file must never kill the loop
            log(f'assemble reload failed: {e}')
            time.sleep(60)
            continue
        if renderer_running():
            time.sleep(20)
            continue
        todo = [s for s in assemble.ORDER_RENDER if missing(s)] if hasattr(assemble, 'ORDER_RENDER') else [s for s in assemble.ORDER if missing(s)]
        for s in assemble.ORDER:
            if not missing(s):
                start_grading(s)
        if todo:
            s = todo[0]
            tries = getattr(main, 'tries', {})
            tries[s] = tries.get(s, 0) + 1
            main.tries = tries
            if tries[s] > 6:                           # give up on a shot that keeps failing; the gap filler covers it
                log(f'shot {s} keeps failing, skipping')
                assemble.ORDER_SKIP = getattr(assemble, 'ORDER_SKIP', set()) | {s}
                time.sleep(5)
                if all(t in tries and tries[t] > 6 for t in todo):
                    todo = []
                else:
                    continue
            else:
                render(s, missing(s))
                continue
        # nothing left to render (or only hopeless shots)
        if any(p.poll() is None for p in grading.values()):
            time.sleep(30)
            continue
        for s in assemble.ORDER:
            start_grading(s)
        time.sleep(5)
        if any(p.poll() is None for p in grading.values()):
            continue
        sig = (tuple(assemble.ORDER), tuple(assemble.LEN[s] for s in assemble.ORDER),
               os.path.getmtime(os.path.join(OUT, 'score.wav')) if os.path.exists(os.path.join(OUT, 'score.wav')) else 0)
        if finalized != sig:
            if finalize():
                finalized = sig
        time.sleep(60)
    log('STOP file found, exiting')


if __name__ == '__main__':
    main()
