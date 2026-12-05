"""Final assembly: grade every rendered frame, add fades + title card, encode with the score.

    python assemble.py frames [shot ...]     grade EXR frames -> out/final/g_NNNN.png   (skips frames already done)
    python assemble.py title                 write the end-card frames
    python assemble.py encode [out.mp4]      ffmpeg (needs score.wav in out/)
    python assemble.py contact [dest.png]    contact sheet of the finished film (every Nth frame)
"""
import glob
import json
import os
import sys
from multiprocessing import Pool

os.environ.setdefault('OPENCV_IO_ENABLE_OPENEXR', '1')
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import film  # noqa: E402

ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, 'out')
FIN = os.path.join(OUT, 'final')
FPS = 24
LEN = {20: 60, 21: 60, 22: 36, 23: 318, 1: 114, 2: 125, 3: 143, 4: 143, 5: 172, 6: 161, 7: 161, 8: 120, 9: 108, 10: 144}      # shots 1-7: retimed (src/retime.py)
ORDER = [20, 21, 22, 23, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
ORDER_RENDER = [1, 2, 3, 4, 5, 6, 7, 20, 21, 22, 23, 8, 9, 10]       # render priority (the film order above is unchanged): the re-timed main film first       # prologue (TV news, blast, walk into the light) first, then the main film
START = {}
_n = 0
for s in ORDER:
    START[s] = _n
    _n += LEN[s]
BODY = _n                      # 660
TITLE_PAGE1 = 84
TITLE_PAGE2 = 72
TITLE_FRAMES = TITLE_PAGE1 + TITLE_PAGE2        # title page + credits page
TOTAL = BODY + TITLE_FRAMES
_ROOM_ARGS = ['--scale', '0.7', '--samples', '24', '--min-samples', '4', '--threshold', '0.05']
RENDER_ARGS = {20: _ROOM_ARGS, 21: _ROOM_ARGS, 22: _ROOM_ARGS, 23: _ROOM_ARGS}   # per-shot overrides for the autonomous pipeline
FADE_IN = 12
FADE_OUT = 10                  # at the end of shot 7


def gain_for(shot, f):
    g = 1.0
    gi = START[shot] + f       # 1-based global frame
    if gi <= FADE_IN:
        g *= (gi - 1) / FADE_IN
    if shot == 7:
        g *= min(1.0, max(0.0, (LEN[7] - f) / 8.0))
    if shot == 8:
        g *= min(1.0, f / 6.0)
    if shot == 10:
        g *= min(1.0, max(0.0, (LEN[10] - f) / 14.0))
    return g


def _job(args):
    shot, f = args
    dest = os.path.join(FIN, f'g_{START[shot] + f:04d}.png')
    if os.path.exists(dest):
        return dest
    cj = json.load(open(os.path.join(OUT, f's{shot:02d}', 'camera.json')))
    img = film.process(OUT, shot, f, seed=START[shot], cj=cj).astype(np.float32)
    g = gain_for(shot, f)
    if g < 1.0:
        img *= g ** 1.6
    if shot == 1 and f <= 20:                         # the prologue ends in white light: the film proper fades up out of it
        w = ((21 - f) / 21.0) ** 1.5
        img = img * (1 - w) + 255.0 * w
    cv2.imwrite(dest, np.clip(img + 0.5, 0, 255).astype(np.uint8)[..., ::-1])
    return dest


def frames(shots, procs=2):
    os.makedirs(FIN, exist_ok=True)
    jobs = []
    for s in shots:
        have = sorted(int(os.path.basename(p)[2:6]) for p in glob.glob(os.path.join(OUT, f's{s:02d}', 'f_*.exr')))
        for f in have:
            if f <= LEN[s] and not os.path.exists(os.path.join(FIN, f'g_{START[s] + f:04d}.png')):
                jobs.append((s, f))
    print('grading', len(jobs), 'frames')
    with Pool(procs) as p:
        for i, _ in enumerate(p.imap(_job, jobs, chunksize=2)):
            if i % 40 == 0:
                print(' ', i, '/', len(jobs), flush=True)


# --------------------------------------------------------------------------------------- title card
def _font(path, size):
    from PIL import ImageFont
    return ImageFont.truetype(path, size)


def _spaced(draw, xy, text, font, fill, tracking):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += draw.textlength(ch, font=font) + tracking
    return x


def _text_w(draw, text, font, tracking):
    return sum(draw.textlength(c, font=font) + tracking for c in text) - tracking


def title_frames():
    from PIL import Image, ImageDraw
    os.makedirs(FIN, exist_ok=True)
    inter = glob.glob('/usr/share/fonts/**/Inter*Display*ExtraLight*.ttf', recursive=True) or glob.glob('/usr/share/fonts/**/Inter*Light*.ttf', recursive=True)
    latin = inter[0] if inter else '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'
    kor = '/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'
    W, H = 1920, 1080
    base = Image.new('RGB', (W, H), (0, 0, 0))
    d = ImageDraw.Draw(base)
    f1, f2, f3 = _font(latin, 84), _font(kor, 34), _font(latin, 20)
    t1, t2, t3 = 'THE LAST SEED', '마지막 씨앗', 'A SHORT FILM'
    w1 = _text_w(d, t1, f1, 26)
    _spaced(d, ((W - w1) / 2, H / 2 - 92), t1, f1, (246, 232, 204), 26)
    w2 = _text_w(d, t2, f2, 14)
    _spaced(d, ((W - w2) / 2, H / 2 + 36), t2, f2, (214, 190, 150), 14)
    d.line([(W / 2 - 60, H / 2 + 14), (W / 2 + 60, H / 2 + 14)], fill=(190, 150, 90), width=1)
    w3 = _text_w(d, t3, f3, 10)
    _spaced(d, ((W - w3) / 2, H - 120), t3, f3, (120, 104, 82), 10)
    txt = np.asarray(base).astype(np.float32) / 255.0
    glow = cv2.GaussianBlur(txt, (0, 0), 14) * 0.55
    # page 2: credits
    base2 = Image.new('RGB', (W, H), (0, 0, 0))
    d2 = ImageDraw.Draw(base2)
    fh, fb, fs = _font(latin, 26), _font(kor, 26), _font(latin, 19)
    lines = [('RENDERED WITH BLENDER CYCLES', fh, (226, 204, 164), 8),
             ('3D MODELS AND TEXTURES  POLY HAVEN (CC0)', fh, (186, 164, 128), 6),
             ('TYPEFACES  BLACK HAN SANS (SIL OFL)  INTER', fh, (186, 164, 128), 6),
             ('MUSIC AND SOUND  SYNTHESISED IN CODE', fh, (186, 164, 128), 6),
             ('이 영화의 모든 방송, 인물, 사건은 허구입니다', fb, (214, 190, 150), 6)]
    y = H / 2 - 118
    for (t_, f_, c_, tr) in lines:
        w_ = _text_w(d2, t_, f_, tr)
        _spaced(d2, ((W - w_) / 2, y), t_, f_, c_, tr)
        y += 52
    txt2 = np.asarray(base2).astype(np.float32) / 255.0
    glow2 = cv2.GaussianBlur(txt2, (0, 0), 10) * 0.45
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = np.exp(-(((xx - W / 2) / (W * 0.55)) ** 2 + ((yy - H / 2) / (H * 0.55)) ** 2))[..., None]
    bg = np.array([0.045, 0.030, 0.016], np.float32) * vig
    rng = np.random.default_rng(5)
    for i in range(TITLE_FRAMES):
        if i < TITLE_PAGE1:
            t, dur, tx, gl = i / FPS, TITLE_PAGE1 / FPS, txt, glow
        else:
            t, dur, tx, gl = (i - TITLE_PAGE1) / FPS, TITLE_PAGE2 / FPS, txt2, glow2
        a = float(np.clip((t - 0.7) / 1.3, 0, 1)) * float(np.clip((dur - 0.2 - t) / 0.9, 0, 1))
        a = a * a * (3 - 2 * a)
        n = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.75)[..., None] * 0.028
        img = bg * (0.4 + 0.6 * min(1.0, (i / FPS) / 0.6)) + (tx + gl) * a
        img = np.clip(img + n * (1.0 - img.mean(-1, keepdims=True)), 0, 1)
        cv2.imwrite(os.path.join(FIN, f'g_{BODY + i + 1:04d}.png'), (img * 255 + 0.5).astype(np.uint8)[..., ::-1])
    print('title frames written')


def encode(dest):
    wav = os.path.join(OUT, 'score.wav')
    missing = [i for i in range(1, TOTAL + 1) if not os.path.exists(os.path.join(FIN, f'g_{i:04d}.png'))]
    if missing:
        print('missing frames:', len(missing), missing[:10])
        return
    # crf 17 with a bitrate cap keeps a ~45 s film well under 100 MB; apad + shortest -> the video length decides if the score is short
    cmd = (f'ffmpeg -y -loglevel error -framerate {FPS} -i {FIN}/g_%04d.png -i {wav} -af apad -c:v libx264 -preset slow -crf 17 -maxrate 10M -bufsize 20M '
           f'-pix_fmt yuv420p -profile:v high -movflags +faststart -c:a aac -b:a 256k -shortest "{dest}"')
    print(cmd)
    os.system(cmd)


def contact(dest, step=24):
    ims = []
    for i in range(1, TOTAL + 1, step):
        im = cv2.imread(os.path.join(FIN, f'g_{i:04d}.png'))
        if im is None:
            continue
        ims.append(cv2.resize(im[138:942], (320, 134), interpolation=cv2.INTER_AREA))
    cols = 4
    while len(ims) % cols:
        ims.append(np.zeros_like(ims[0]))
    rows = [np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)]
    cv2.imwrite(dest, np.vstack(rows))


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'frames':
        frames([int(x) for x in sys.argv[2:]] or ORDER)
    elif cmd == 'title':
        title_frames()
    elif cmd == 'encode':
        encode(sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, 'film.mp4'))
    elif cmd == 'contact':
        contact(sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, 'contact.png'))
