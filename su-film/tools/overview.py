"""overview.py   A and B side by side in story order -> su-film/review2/compare_1.jpg, compare_2.jpg, compare_3.jpg (five rows each, readable on a phone)"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
S = '/tmp/claude-0/s/673020358756/scratchpad/renders/'; O = '/home/user/Runner/su-film/review2/'; FD = '/tmp/claude-0/s/673020358756/scratchpad/fonts/pretendard/package/dist/public/static/Pretendard-%s.otf'
f = lambda w, n: ImageFont.truetype(FD % w, n)
A = ['잠든 세계', '하늘이 열린다', '점', '검은 참호', '먼저 자리를 찾은 사람', '목소리', '무너지는 하늘', '그림자 시계', '붉은 구슬', '번지는 붉은색', '발끝에서 멈추다', '마지막 자리', '기둥', '쉼표', '접히는 땅']
B = [('B1', '고지의 황혼', 'b/FB01.jpg'), ('B2', '편지를 쥔 손', 'b/FB02.jpg'), ('B3', '종이 하늘이 들린다', 'b/FB03.jpg'), ('B4', '하늘에 두 얼굴', 'b/FB04.jpg'), ('B5', '거짓말이 만든 황금 들판', 'b/FB05.jpg'), ('B6', '한 장을 함께 든다', 'b/FB06.jpg'), ('B7', '포탄', 'b/FB07.jpg'), ('B8', '손바닥 지붕', 'b/FB08.jpg'), ('B9', '포옹', 'final/M4.jpg'), ('B10', '조명탄 아래의 쉼표', 'b/FB10.jpg'), ('B11', '피 한 방울', 'b/FB11.jpg'), ('B12', '발끝에서 멈춘 붉은색', 'b/FB12.jpg'), ('B13', '나만 빼고', 'b/FB13.jpg'), ('B14', '연필 기둥', 'b/FB14.jpg'), ('B15', '편지를 접는 손', 'b/FB15.jpg')]
W, G, M = 1600, 24, 36; w = (W - 2 * M - G) // 2; h = int(w / 2.39); INK, SUB, BG = (28, 26, 24), (112, 106, 98), (250, 248, 244)
def pic(p):
    im = Image.open(S + p).convert('RGB') if os.path.exists(S + p) else Image.new('RGB', (w, h), (210, 205, 196)); r = max(w / im.width, h / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS); x, y = (im.width - w) // 2, (im.height - h) // 2; return im.crop((x, y, x + w, y + h))
for part in range(3):
    rows = range(part * 5, part * 5 + 5); top = 150; H = top + 5 * (h + 74) + 30; c = Image.new('RGB', (W, H), BG); d = ImageDraw.Draw(c)
    d.text((M, 34), 'A벌  편지 속 세계만', font=f('Bold', 40), fill=INK); d.text((M, 88), '원래 시나리오를 새로 만든 것', font=f('Regular', 27), fill=SUB); d.text((M + w + G, 34), 'B벌  전쟁터와 편지 교차', font=f('Bold', 40), fill=INK); d.text((M + w + G, 88), '시간 순서대로 두 세계를 오가는 것', font=f('Regular', 27), fill=SUB)
    for k, i in enumerate(rows):
        y = top + k * (h + 74); c.paste(pic(f's2/F{i + 1:02d}.jpg'), (M, y)); c.paste(pic(B[i][2]), (M + w + G, y)); d.text((M, y + h + 10), f'A{i + 1}  {A[i]}', font=f('SemiBold', 29), fill=INK); d.text((M + w + G, y + h + 10), f'{B[i][0]}  {B[i][1]}', font=f('SemiBold', 29), fill=INK)
    p = O + f'compare_{part + 1}.jpg'; c.save(p, quality=90); print(p, c.size, 'missing', [B[i][0] for i in rows if not os.path.exists(S + B[i][2])] + [f'A{i + 1}' for i in rows if not os.path.exists(S + f's2/F{i + 1:02d}.jpg')])
