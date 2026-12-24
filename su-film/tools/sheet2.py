"""Pictures for the phone: a frame (or the old one above the new one) with a short explanation under it.
python sheet2.py out.jpg spec.json   spec: {"title":..., "pics":[["label", path], ...], "text":[...], "note":...}"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
F = '/tmp/claude-0/s/673020358756/scratchpad/fonts/pretendard/package/dist/public/static/Pretendard-%s.otf'; W = 1600; f1, f2, f3, f4 = (ImageFont.truetype(F % k, s) for k, s in (('Bold', 64), ('Medium', 47), ('SemiBold', 45), ('SemiBold', 40)))


def wrap(d, t, f, w):
    out, cur = [], ''
    for k in t.split(' '):
        q = (cur + ' ' + k).strip()
        if d.textlength(q, font=f) <= w: cur = q
        else: out.append(cur); cur = k
    return out + [cur]


def sheet(out, title, pics, text, note=None):
    ims = [(l, Image.open(p).convert('RGB')) for l, p in pics]; ims = [(l, i.resize((W, round(i.height * W / i.width)), Image.LANCZOS)) for l, i in ims]; d = ImageDraw.Draw(ims[0][1]); T = [wrap(d, t, f2, W - 112) for t in text]; N = wrap(d, note, f3, W - 112) if note else []; bar = 66 if len(ims) > 1 or ims[0][0] else 0
    H = sum(i.height + bar for _, i in ims) + 44 + 84 + sum(64 * len(t) + 14 for t in T) + (62 * len(N) + 16 if N else 0) + 36; o = Image.new('RGB', (W, H), (17, 18, 22)); d = ImageDraw.Draw(o); y = 0
    for l, i in ims:
        if bar: d.text((56, y + 10), l, font=f4, fill=(150, 156, 170)); y += bar
        o.paste(i, (0, y)); y += i.height
    y += 40; d.text((56, y), title, font=f1, fill=(255, 255, 255)); y += 92
    for t in T:
        for l in t: d.text((56, y), l, font=f2, fill=(224, 224, 228)); y += 64
        y += 14
    for l in N: d.text((56, y), l, font=f3, fill=(255, 190, 118)); y += 62
    o.save(out, quality=91); return o.size


if __name__ == '__main__': print(sheet(sys.argv[1], **json.load(open(sys.argv[2]))))
