"""Draws every sign, poster and advertisement of the city with invented names.
usage: signs.py FONTS PHOTOS OUT  -> pc0.webp pc1.webp : two sheets of 4x4 layers (512 px each)
layers 0-15 advertisements (drawn 16:9, stored square), 16-19 drink machines, 20-25 blade signs (4 columns each), 26-27 Korean blade signs, 28-29 banners (4 columns), 30 menu boards (2x2), 31 guide signs (2x2)"""
import sys, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
FT, PH, OUT = sys.argv[1:4]; Z = 512; rng = np.random.default_rng(5); C = {}
def font(k, s):
    if (k, s) not in C: C[k, s] = ImageFont.truetype([os.path.join(r, q) for r, _, f in os.walk(f'{FT}/{k}') for q in f if q.endswith('.ttf')][0], s)
    return C[k, s]
def text(im, box, t, fk, col, fill=.9, stroke=0, sc=None, align='c'):
    x0, y0, x1, y1 = box; W, H = x1-x0, y1-y0; f = font(fk, 200); b = f.getbbox(t, stroke_width=stroke*4); w, h = b[2]-b[0], b[3]-b[1]; m = Image.new('RGBA', (w, h), (0, 0, 0, 0)); ImageDraw.Draw(m).text((-b[0], -b[1]), t, col, font=f, stroke_width=stroke*4, stroke_fill=sc); k = min(W*fill/w, H*fill/h); m = m.resize((max(1, int(w*k)), max(1, int(h*k))), Image.LANCZOS); im.paste(m, (int(x0+(W-m.width)*(.5 if align == 'c' else 0 if align == 'l' else 1)), int(y0+(H-m.height)/2)), m)
def vtext(im, box, t, fk, col, stroke=0, sc=None):
    """upright letters from top to bottom, all the same size"""
    x0, y0, x1, y1 = box; n = len(t); cell = min((x1-x0)*.9, (y1-y0)/n*1.0); y = y0+((y1-y0)-cell*n)/2; f = font(fk, 200)
    for ch in t:
        if ch == 'ー': m = Image.new('RGBA', (200, 200), (0, 0, 0, 0)); ImageDraw.Draw(m).rounded_rectangle((88, 18, 112, 182), 10, col)
        else: b = f.getbbox(ch, stroke_width=stroke*4); m = Image.new('RGBA', (max(1, b[2]-b[0]), max(1, b[3]-b[1])), (0, 0, 0, 0)); ImageDraw.Draw(m).text((-b[0], -b[1]), ch, col, font=f, stroke_width=stroke*4, stroke_fill=sc)
        k = min(cell*.92/200, cell*.92/max(m.size)); m = m.resize((max(1, int(m.width*k)), max(1, int(m.height*k))), Image.LANCZOS); im.paste(m, (int(x0+((x1-x0)-m.width)/2), int(y+(cell-m.height)/2)), m); y += cell
def grad(w, h, a, b, v=True): t = np.linspace(0, 1, h if v else w)[:, None]; g = np.array(a)[None]*(1-t)+np.array(b)[None]*t; g = np.repeat(g[:, None], w, 1) if v else np.repeat(g[None], h, 0); return Image.fromarray(g.astype(np.uint8), 'RGB').convert('RGBA')
def age(im, k=.12):
    a = np.asarray(im.convert('RGB'), np.float32); h, w = a.shape[:2]; n = cv2.resize(rng.random((h//24+2, w//24+2)).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC); s = cv2.resize(rng.random((3, w//5+1)).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR); return Image.fromarray(np.clip(a*(1-k*(n*.7+s*.6))[..., None]*1.03, 0, 255).astype(np.uint8))
def photo(n, i, w, h, dy=.5):
    f = f'{PH}/{n}.png'
    if not os.path.exists(f): return None
    a = Image.open(f).convert('RGB'); q = a.width//2; a = a.crop(((i % 2)*q+3, (i//2)*q+3, (i % 2)*q+q-3, (i//2)*q+q-3)); s = max(w/a.width, h/a.height); a = a.resize((int(a.width*s+1), int(a.height*s+1)), Image.LANCZOS); y = int((a.height-h)*dy); return a.crop((0, y, w, y+h)).convert('RGBA')
L = [None]*32; W, H = 1024, 576
def ad(i, src, pos, small, big, fk, col, c0=(20, 24, 32), c1=(60, 20, 40), side='l', bk='bebas-neue'):
    im = (photo(*src, W, H) if src else None) or grad(W, H, c0, c1, False); sh = Image.new('RGBA', (W, H), (0, 0, 0, 0)); g = np.zeros((H, W, 4), np.uint8); t = np.linspace(1, 0, W) if side == 'l' else np.linspace(0, 1, W); g[..., 3] = (np.clip(t*1.5-.35, 0, 1)*150)[None]; im.alpha_composite(Image.fromarray(g, 'RGBA')); x0, x1 = (50, 600) if side == 'l' else (424, 974); text(im, (x0, 170, x1, 400), big, fk, col, 1, align='l' if side == 'l' else 'r'); text(im, (x0, 420, x1, 468), small, 'noto-sans-jp' if any('\u3040' < q < '\u9fff' for q in small) else 'noto-sans-kr', (255, 255, 255, 235), 1, align='l' if side == 'l' else 'r'); L[i] = im
O = (255, 79, 0, 255); WH = (255, 255, 255, 255)
ad(0, ('ad_a', 0), 0, '太陽をひと口。', 'SORA CITRUS', 'bebas-neue', WH); ad(1, ('ad_a', 1), 0, '深夜二時まで、湯気の向こう。', '一番星', 'yuji-syuku', WH); ad(2, ('ad_a', 2), 0, 'Eau de nuit No.7', 'Lumière', 'pacifico', WH); ad(3, ('ad_a', 3), 0, '静けさを、持ち歩く。', 'AURIS ONE', 'barlow-condensed', WH)
ad(4, ('ad_b', 0), 0, '肌に、朝を。', '白雪', 'noto-serif-jp', WH, side='l'); ad(5, ('ad_b', 1), 0, '走れ、風より先に。', 'KAZE RUN', 'bebas-neue', WH); ad(6, ('ad_b', 2), 0, '東京から三十分。', '大島へ飛ぼう', 'dela-gothic-one', WH); ad(7, ('ad_b', 3), 0, '地上の次へ。 HELION SPACE', 'HELION', 'barlow-condensed', WH)
def typo(i, bg, items):
    im = Image.new('RGBA', (W, H), bg); d = ImageDraw.Draw(im)
    for it in items:
        if it[0] == 'r': d.rectangle(it[1], it[2])
        elif it[0] == 'e': d.ellipse(it[1], it[2])
        elif it[0] == 'p': d.polygon(it[1], it[2])
        else: text(im, it[1], it[2], it[3], it[4], it[5] if len(it) > 5 else 1)
    L[i] = im
typo(8, (12, 16, 26, 255), [('p', [(0, 576), (520, 0), (640, 0), (120, 576)], O), ('p', [(180, 576), (700, 0), (720, 0), (200, 576)], WH), ('t', (560, 120, 990, 330), 'BAY GP', 'barlow-condensed', WH), ('t', (560, 350, 990, 410), '湾岸サーキット 決勝 日曜', 'noto-sans-jp', (255, 255, 255, 220))])
typo(9, (238, 240, 236, 255), [('e', (640, 60, 1100, 520), (0, 122, 94, 255)), ('t', (60, 150, 620, 330), 'みなと銀行', 'noto-sans-jp', (12, 40, 32, 255)), ('t', (60, 370, 520, 420), 'あなたの街の、いちばん近くに。', 'noto-sans-jp', (12, 40, 32, 230))])
typo(10, (214, 22, 32, 255), [('t', (40, 60, 984, 330), '大感謝祭', 'dela-gothic-one', (255, 235, 80, 255)), ('r', (60, 380, 964, 500), WH), ('t', (80, 390, 944, 490), '全品 半額 ・ 今週末まで', 'noto-sans-jp', (190, 10, 20, 255))])
typo(11, (255, 214, 0, 255), [('t', (50, 90, 660, 300), 'レンタカー', 'dela-gothic-one', (20, 20, 20, 255)), ('t', (50, 340, 660, 460), '24h 3,900円', 'noto-sans-jp', (200, 20, 10, 255)), ('e', (720, 150, 990, 420), (20, 20, 20, 255)), ('t', (760, 190, 950, 380), 'R', 'bebas-neue', (255, 214, 0, 255))])
typo(12, (10, 60, 150, 255), [('p', [(620, 576), (1024, 100), (1024, 576)], (30, 150, 220, 255)), ('t', (50, 110, 760, 310), '헬리온 우주항공', 'black-han-sans', WH), ('t', (50, 350, 700, 410), '내일의 궤도를 오늘 만듭니다', 'noto-sans-kr', (255, 255, 255, 230))])
typo(13, (252, 244, 232, 255), [('e', (-120, 220, 420, 760), (226, 90, 50, 255)), ('t', (360, 90, 990, 330), '달빛통닭', 'black-han-sans', (120, 30, 10, 255)), ('t', (420, 380, 980, 450), '바삭한 밤의 시작', 'jua', (120, 30, 10, 255))])
typo(14, (20, 18, 40, 255), [('p', [(0, 0), (1024, 0), (1024, 90), (0, 300)], (230, 30, 120, 255)), ('t', (60, 220, 980, 420), 'NEON ARCADE', 'bebas-neue', (60, 240, 230, 255)), ('t', (60, 450, 700, 510), '全館リニューアルオープン', 'noto-sans-jp', WH)])
typo(15, (232, 236, 240, 255), [('t', (50, 80, 700, 280), '湾岸タワー', 'noto-serif-jp', (30, 34, 44, 255)), ('t', (50, 320, 760, 380), '空に、いちばん近い暮らし。', 'noto-sans-jp', (30, 34, 44, 230)), ('r', (800, 60, 880, 576), (120, 140, 160, 255)), ('r', (890, 180, 980, 576), (160, 176, 190, 255)), ('t', (50, 430, 500, 500), '全戸 海を望む', 'noto-sans-jp', O)])
out = [None]*32
for i in range(16): out[i] = age(L[i], .06).resize((Z, Z), Image.LANCZOS)
# drink machines
f = f'{PH}/vend.png'
for i in range(4):
    if os.path.exists(f): a = Image.open(f).convert('RGB'); out[16+i] = a.crop((i*256+2, 0, i*256+254, 1024)).resize((Z, Z), Image.LANCZOS)
    else:
        c = [(236, 238, 238), (200, 20, 24), (20, 70, 170), (24, 25, 28)][i]; im = Image.new('RGB', (Z, Z), c); d = ImageDraw.Draw(im); d.rounded_rectangle((26, 22, 486, 250), 8, (24, 30, 36))
        for r in range(3):
            d.rectangle((34, 88+r*76, 478, 94+r*76), (190, 196, 200))
            for q in range(10): x = 40+q*44; k = tuple(int(v) for v in rng.integers(30, 250, 3)); d.rounded_rectangle((x+6, 34+r*76, x+36, 86+r*76), 6, k); d.rectangle((x+6, 52+r*76, x+36, 66+r*76), (240, 240, 236)); d.rectangle((x+10, 97+r*76, x+32, 101+r*76), (90, 220, 130))
        d.rounded_rectangle((330, 280, 470, 360), 6, (60, 64, 68)); d.rectangle((350, 300, 400, 312), (10, 10, 10)); d.ellipse((420, 296, 446, 322), (180, 184, 186)); d.rounded_rectangle((60, 410, 452, 480), 8, (30, 32, 34)); out[16+i] = im
# blade signs
J = [('居酒屋とり政', 'yuji-syuku', (250, 246, 236), (170, 20, 14)), ('焼肉 炎', 'dela-gothic-one', (190, 16, 12), (255, 238, 120)), ('一番星らーめん', 'dela-gothic-one', (250, 205, 20), (180, 16, 10)), ('カラオケ銀河', 'rocknroll-one', (24, 30, 130), (255, 255, 255)), ('喫茶 灯台', 'noto-serif-jp', (60, 34, 20), (245, 230, 200)), ('みなと内科', 'noto-sans-jp', (245, 247, 247), (10, 90, 160)), ('あおば歯科', 'noto-sans-jp', (240, 250, 246), (0, 130, 110)), ('麻雀 東風', 'dela-gothic-one', (14, 110, 60), (255, 255, 255)), ('BAR 月光', 'noto-serif-jp', (16, 16, 24), (250, 210, 120)), ('スナック夜汽車', 'rocknroll-one', (120, 20, 90), (255, 240, 250)), ('鮨 海人', 'yuji-syuku', (20, 44, 90), (250, 250, 250)), ('質 やまぶき', 'dela-gothic-one', (250, 236, 60), (20, 20, 20)), ('整体ひかり', 'noto-sans-jp', (232, 246, 250), (0, 100, 150)), ('まなび学習塾', 'noto-sans-jp', (255, 255, 255), (215, 40, 20)), ('ホテル星空', 'noto-serif-jp', (30, 20, 60), (240, 225, 255)), ('サウナ湯けむり', 'rocknroll-one', (226, 80, 20), (255, 255, 255)), ('薬 みどり堂', 'dela-gothic-one', (255, 255, 255), (220, 20, 30)), ('不動産さくら', 'noto-sans-jp', (250, 210, 222), (150, 20, 70)), ('占い 水晶', 'noto-serif-jp', (70, 30, 110), (255, 230, 150)), ('古本ひまわり', 'rocknroll-one', (250, 190, 20), (60, 30, 10)), ('こもれび眼科', 'noto-sans-jp', (236, 250, 236), (20, 120, 60)), ('駐車場 24H', 'noto-sans-jp', (250, 210, 0), (20, 20, 20)), ('美容室ルミエ', 'noto-serif-jp', (24, 24, 26), (240, 240, 240)), ('天ぷら花火', 'yuji-syuku', (246, 240, 226), (30, 60, 120))]
K = [('은하수 노래방', 'black-han-sans', (30, 20, 120), (255, 240, 120)), ('스타 당구장', 'black-han-sans', (0, 110, 70), (255, 255, 255)), ('미소치과', 'noto-sans-kr', (240, 248, 250), (0, 110, 150)), ('별별PC방', 'gugi', (20, 20, 30), (90, 250, 220)), ('은빛모텔', 'black-han-sans', (150, 20, 80), (255, 255, 255)), ('온기 사우나', 'black-han-sans', (220, 60, 20), (255, 255, 255)), ('한결한의원', 'noto-sans-kr', (250, 246, 230), (120, 60, 10)), ('달빛포차', 'black-han-sans', (250, 200, 20), (150, 10, 10))]
def blades(S, at):
    for l in range(len(S)//4):
        im = Image.new('RGB', (Z*2, Z*2))
        for c in range(4):
            t, fk, bg, fg = S[l*4+c]; b = grad(256, 1024, [min(255, v*1.06+4) for v in bg], [v*.9 for v in bg]); d = ImageDraw.Draw(b); d.rectangle((0, 0, 255, 1023), outline=(70, 72, 74, 255), width=5); s = (l*4+c) % 3; y0, y1 = 24, 1000
            if s == 0: d.rectangle((14, 14, 241, 1009), outline=fg+(255,), width=6); y0, y1 = 44, 980
            elif s == 1: d.rectangle((5, 5, 250, 150), fg+(255,)); d.ellipse((78, 28, 178, 128), outline=bg+(255,), width=12); d.ellipse((108, 58, 148, 98), bg+(255,)); y0 = 168
            else: d.rectangle((5, 900, 250, 1018), fg+(255,)); text(b, (20, 912, 236, 1006), f'{int(rng.integers(1, 9))}F', 'barlow-condensed', bg+(255,), .8); y1 = 888
            vtext(b, (18, y0, 238, y1), t.replace(' ', ''), fk, fg+(255,)); im.paste(b.convert('RGB'), (c*256, 0))
        out[at+l] = age(im, .1).resize((Z, Z), Image.LANCZOS)
blades(J, 20); blades(K, 26)
# banners on poles
N = [('らーめん', 'dela-gothic-one', (210, 20, 16), (255, 255, 255)), ('生ビール', 'dela-gothic-one', (250, 200, 20), (120, 40, 0)), ('営業中', 'dela-gothic-one', (20, 60, 150), (255, 255, 255)), ('大売出し', 'dela-gothic-one', (240, 60, 20), (255, 245, 120)), ('お弁当', 'potta-one', (20, 120, 60), (255, 255, 255)), ('かき氷', 'potta-one', (240, 250, 255), (20, 110, 200)), ('치킨 호프', 'black-han-sans', (250, 170, 0), (110, 20, 0)), ('개업 이벤트', 'black-han-sans', (220, 20, 80), (255, 255, 255))]
for l in range(2):
    im = Image.new('RGB', (Z*2, Z*2))
    for c in range(4): t, fk, bg, fg = N[l*4+c]; b = grad(256, 1024, bg, [v*.88 for v in bg]); d = ImageDraw.Draw(b); [d.polygon([(0, y), (128, y+34), (256, y), (256, y+16), (128, y+50), (0, y+16)], fg+(255,)) for y in (40, 900)]; vtext(b, (20, 110, 236, 880), t.replace(' ', ''), fk, fg+(255,)); im.paste(b.convert('RGB'), (c*256, 0))
    out[28+l] = age(im, .08).resize((Z, Z), Image.LANCZOS)
# menu boards
im = Image.new('RGB', (1024, 1024)); M = [((28, 34, 32), 'TODAY', ['珈琲 450円', 'ケーキ 520円', '自家製パン']), ((250, 246, 234), '本日の定食', ['焼き魚 880円', '唐揚げ 850円', '生姜焼き 900円']), ((26, 28, 34), 'HAPPY HOUR', ['17:00 - 19:00', 'ビール 300円', 'おつまみ 200円']), ((200, 24, 20), '오늘의 메뉴', ['김치찌개', '제육볶음', '된장정식'])]
for i, (bg, h, r) in enumerate(M):
    b = Image.new('RGBA', (512, 512), bg+(255,)); fg = (245, 240, 225, 255) if sum(bg) < 400 else (60, 30, 16, 255); kr = i == 3; text(b, (40, 36, 472, 140), h, 'black-han-sans' if kr else 'dela-gothic-one' if i == 1 else 'bebas-neue', (255, 214, 90, 255) if sum(bg) < 400 else (190, 20, 10, 255)); d = ImageDraw.Draw(b); d.line((40, 160, 472, 160), fg, 5); [text(b, (50, 185+q*100, 462, 260+q*100), t, 'nanum-brush-script' if kr else 'yuji-syuku', fg) for q, t in enumerate(r)]; d.rectangle((0, 0, 511, 511), outline=(110, 72, 40, 255), width=16); im.paste(b.convert('RGB'), ((i % 2)*512, (i//2)*512))
out[30] = im.resize((Z, Z), Image.LANCZOS)
# blue guide signs over the main roads
im = Image.new('RGB', (1024, 1024)); G = [('湾岸 空港', 'Bay  Airport', '首都中心', 'City centre'), ('富士 西湘', 'Fuji  Seisho', '都心環状', 'Inner loop'), ('김포 인천', 'Gimpo  Incheon', '강남', 'Gangnam'), ('臨海 発射場', 'Launch site', '東京湾橋', 'Bay bridge')]
for i, (a, a2, b_, b2) in enumerate(G):
    b = Image.new('RGBA', (512, 512), (8, 76, 170, 255)); d = ImageDraw.Draw(b); d.rounded_rectangle((8, 8, 503, 503), 22, outline=(255, 255, 255, 255), width=8); fk = 'noto-sans-kr' if i == 2 else 'noto-sans-jp'; w = (255, 255, 255, 255); d.line((256, 440, 256, 90), w, 26); d.polygon([(256, 50), (216, 116), (296, 116)], w); d.line((256, 330, 400, 330), w, 22); d.polygon([(452, 330), (392, 292), (392, 368)], w); text(b, (30, 60, 210, 150), a, fk, w, 1); text(b, (30, 150, 210, 200), a2, 'barlow-condensed', w, 1); text(b, (310, 190, 490, 262), b_, fk, w, 1); text(b, (310, 262, 490, 300), b2, 'barlow-condensed', w, 1); im.paste(b.convert('RGB'), ((i % 2)*512, (i//2)*512))
out[31] = im.resize((Z, Z), Image.LANCZOS); os.makedirs(OUT, exist_ok=True)
for s in range(2):
    o = Image.new('RGB', (Z*4, Z*4)); [o.paste(out[s*16+i].convert('RGB'), ((i % 4)*Z, (i//4)*Z)) for i in range(16)]; o.save(f'{OUT}/pc{s}.webp', quality=84, method=5); print(f'pc{s}', os.path.getsize(f'{OUT}/pc{s}.webp')//1024, 'KB'); o.resize((1000, 1000)).save(f'{OUT}/pc{s}.jpg', quality=85)
