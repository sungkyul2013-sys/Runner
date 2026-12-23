"""Review pictures: each frame with its number, what it shows and what still looks unreal, written under it."""
from PIL import Image, ImageDraw, ImageFont
S='/tmp/claude-0/s/673020358756/scratchpad/'; F=S+'fonts/pretendard/package/dist/public/static/Pretendard-%s.otf'; O='/home/user/Runner/su-film/review/'
Q=[
('k01','잠든 세계','접힌 편지 속이라 캄캄합니다. 등불을 든 남자가 종이 천장 아래에 무릎을 꿇고, 하늘이 열리기를 기다립니다.','바닥의 종이 섬유가 밀랍처럼 매끈합니다.'),
('k02b','하늘이 열린다','편지가 펼쳐지는 순간입니다. 남자 뒤의 흰 절벽은 들려 올라가는 편지의 위쪽 절반이고, 검은 줄은 거기 적힌 글씨입니다.','절벽에 깊이가 없고, 외투가 인형 옷처럼 보입니다.'),
('k03','점','아주 높은 곳에서 내려다본 편지지입니다. 가운데 검은 점이 남자이고, 곧 걷기 시작합니다.','남자에게 흰 섬유가 겹쳐 또렷한 점으로 보이지 않습니다.'),
('k04a','검은 참호','글자 한 획의 안쪽입니다. 잉크가 파고든 자리가 참호처럼 깊게 패어 있고, 남자가 그 안을 걸어옵니다.','빛이 너무 번져서 재질이 보이지 않습니다.'),
('k04b','먼저 자리를 찾은 사람','먼저 찍힌 마침표입니다. 똑같이 생긴 남자가 검은 잉크 연못에 서 있고, 다시는 움직이지 못합니다.','섬유가 비닐 끈처럼 보입니다.'),
('vo','목소리','하늘의 거대한 그림자 둘은 편지를 들여다보는 두 병사입니다. 왼쪽은 인민군 모자, 오른쪽은 국군 철모입니다.','그림자가 그려 넣은 것처럼 보이고, 섬유의 굵기가 모두 같습니다.'),
('q2','무너지는 하늘','포탄이 터져 편지 위로 흙이 쏟아집니다. 남자에게는 흙 한 알이 집채만 한 바위입니다.','흙기둥이 흐릿하고, 바위에 점 모양 잡티가 있습니다.'),
('k07','그림자 시계','조명탄이 내려오면서 남자의 그림자가 시곗바늘처럼 돕니다. 바로 위에서 본 장면입니다.','섬유가 국수 가락처럼 보입니다.'),
('k08a','붉은 구슬','선생의 이마에서 떨어지는 피 한 방울입니다. 남자에게는 건물만 한 크기입니다.','유리구슬처럼 보이고, 피의 끈적한 무게가 없습니다.'),
('k08b','번지는 붉은색','피가 종이에 스며들고, 남자가 그 앞을 달립니다. 위에서 본 장면입니다.','붉은색이 페인트처럼 고르고 젖은 느낌이 없습니다.'),
('to_0084','발끝에서 멈추다','붉은색이 남자를 에워싸고, 발끝에서 멈춥니다.','흰 알갱이가 소금처럼 보이고, 외투에 천의 결이 없습니다.'),
('sp','마지막 자리','발밑에서 잉크가 번져 연못이 됩니다. 이제 그도 마침표가 되어 움직일 수 없습니다.','낮은 시험 화질이라 남자와 배경이 뭉개져 있습니다.'),
('k09a','기둥','선생이 마침표에 연필심을 댑니다. 남자에게는 하늘에서 내려오는 거대한 검은 기둥입니다.','하늘이 단색 배경지처럼 밋밋합니다.'),
('k09c','쉼표','3번과 같은 높이에서 내려다봅니다. 점에 연필로 꼬리가 그어져 쉼표가 되었습니다.','꼬리가 잉크처럼 까맣습니다. 연필 특유의 번들거림이 없습니다.'),
('fo_0078','접히는 땅','편지가 다시 접히면서 땅이 벽처럼 일어섭니다. 이때 처음으로 글씨가 읽혀, 이곳이 편지였음이 드러납니다.','벽이 종이 사진을 세워 놓은 것처럼 납작합니다.'),
]
W=1200; f1,f2,f3=ImageFont.truetype(F%'Bold',50),ImageFont.truetype(F%'Medium',37),ImageFont.truetype(F%'SemiBold',35)
def wrap(d,t,f,w):
    out,cur=[],''
    for k in t.split(' '):
        q=(cur+' '+k).strip()
        if d.textlength(q,font=f)<=w: cur=q
        else: out.append(cur); cur=k
    return out+[cur]
names=[]
for i,(n,t,a,b) in enumerate(Q,1):
    im=Image.open(f'{S}renders/p1/{n}.jpg').convert('RGB'); im=im.resize((W,round(im.height*W/im.width)),Image.LANCZOS); d=ImageDraw.Draw(im); A=wrap(d,a,f2,W-88); B=wrap(d,'아쉬운 점: '+b,f3,W-88); H=36+64+14+50*len(A)+12+48*len(B)+30; o=Image.new('RGB',(W,im.height+H),(17,18,22)); o.paste(im,(0,0)); d=ImageDraw.Draw(o); y=im.height+32; d.text((44,y),f'{i}. {t}',font=f1,fill=(255,255,255)); y+=78
    for l in A: d.text((44,y),l,font=f2,fill=(222,222,226)); y+=50
    y+=10
    for l in B: d.text((44,y),l,font=f3,fill=(255,184,108)); y+=48
    p=f'{O}{i:02d}.jpg'; o.save(p,quality=90); names.append(p)
print(len(names)); a=[Image.open(names[k]) for k in (0,5,14)]; s=Image.new('RGB',(W,sum(x.height for x in a)+20)); y=0
for x in a: s.paste(x,(0,y)); y+=x.height+10
s.resize((s.width//2*1,s.height//2)).save(S+'renders/p1/cap_check.jpg')
