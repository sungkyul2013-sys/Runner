"""posesheet.py pose.npz out.jpg   the user's reference picture beside the solved pose, four more views and the measured contact numbers"""
import sys, os, json, textwrap, numpy as np, cv2
os.environ.setdefault('BUILD', 'soldier'); os.environ.setdefault('TWIST', '1'); sys.path[:0] = ['/home/user/Runner/su-film/src', '/tmp/claude-0/s/673020358756/scratchpad/scripts']
import body, hug, headmesh as hm, clothview as cv
from PIL import Image, ImageDraw, ImageFont
S = '/tmp/claude-0/s/673020358756/scratchpad/'; Q = json.load(open(S + 'paths.json')); p = body.Person(Q['body'], Q['h2b'], f"{Q['actors']}/son/base.npz"); H = np.load(sys.argv[1]); own = p.own; q = p.quads; F = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; A, B = H['south_V'].astype(float), H['north_V'].astype(float); V = np.r_[A, B]; T = np.r_[F, F + len(p.V)]; C = np.r_[np.tile([.30, .47, .36], (len(F), 1)), np.tile([.34, .47, .64], (len(F), 1))]
def view(az, el, w, h, span, at): I = np.clip(cv.shade(V, T, C, az, el, W=w * 2, H=h * 2, c=at, span=span), 0, 1) ** (1 / 2.2); I = cv2.resize(I.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA); return Image.fromarray((I[..., ::-1] * 255).astype(np.uint8))
fnt = lambda k, s: ImageFont.truetype(S + 'fonts/pretendard/package/dist/public/static/Pretendard-%s.otf' % k, s); W = 1600; ref = Image.open('/root/.claude/uploads/81034998-e33a-525f-9622-6d84287aef15/aa6f7ce9-image.jpg').convert('RGB'); h = 1000; r = ref.resize((int(ref.width * h / ref.height), h), Image.LANCZOS); wl = min(r.width, 790); r = r.crop(((r.width - wl) // 2, 0, (r.width + wl) // 2, h)); wr = W - wl - 20; mid = (V[:, 0].min() + V[:, 0].max()) / 2 * .4
big = view(180, 2, wr, h, 1.22, (mid, 1.16, 0)); sw = (W - 60) // 4; small = [view(a, e, sw, 470, 1.30, (0, 1.10, -.10)) for a, e in ((145, 4), (90, 3), (270, 3), (0, 3))]
d = {}; trunk = np.isin(own, ['hips', 'spine_1', 'spine_2', 'spine_3', 'left_shoulder', 'right_shoulder', 'neck', 'left_leg', 'right_leg']) & ~p.isHead; X = dict(south=A, north=B); ins, elb = {}, {}
for k, o in (('south', 'north'), ('north', 'south')):
    n = hm.normals(X[o], q); e = hug.Field.exact(X[o], n, X[k]) * 1000; ins[k] = max(0., -float(e.min())); d[k] = e
    for sd in ('left', 'right'): m = np.isin(own, [sd + '_elbow', sd + '_arm']) & (np.linalg.norm(p.V - p.J[p.j(sd + '_elbow')], axis=1) < .055); me = hug.Field.exact(X[k][trunk], hm.normals(X[k], q)[trunk], X[k][m]) * 1000; elb[k, sd] = min(float(e[m].min()), float(me.min())) / 10
print({'inside mm': ins, 'elbow cm': {f'{a} {b}': round(v, 1) for (a, b), v in elb.items()}})
rows = json.loads(os.environ.get('ROWS', '[]')) or ['네 팔 모두 상대 몸을 뚫고 들어간 깊이: %.1f mm (피부의 점 3만 7천 개를 전부 잼)' % max(ins.values()), '팔꿈치와 가장 가까운 몸 사이: 덕수 왼팔 %.1f cm, 오른팔 %.1f cm / 선생 왼팔 %.1f cm, 오른팔 %.1f cm' % (elb['south', 'left'], elb['south', 'right'], elb['north', 'left'], elb['north', 'right']), '어깨·팔꿈치·손목은 실제 사람이 움직일 수 있는 각도 안에서만 움직임. 몸 비율은 바꾸지 않음.']
f1, f2 = fnt('Bold', 44), fnt('Medium', 36); hh = 70 + h + 20 + 470 + 30 + 58 * len(rows) + 40; I = Image.new('RGB', (W, hh), (250, 249, 246)); g = ImageDraw.Draw(I); g.text((20, 10), '보내 주신 사진', font=f1, fill=(20, 20, 24)); g.text((wl + 40, 10), '새로 잡은 자세 (옷 입히기 전)', font=f1, fill=(20, 20, 24)); I.paste(r, (0, 70)); I.paste(big, (wl + 20, 70))
for i, v in enumerate(small): I.paste(v, (i * (sw + 20), 70 + h + 20))
y = 70 + h + 20 + 470 + 30
for t in rows: g.text((24, y), t, font=f2, fill=(30, 30, 34)); y += 58
I.save(sys.argv[2], quality=92); print(I.size)
