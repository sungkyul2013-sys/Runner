"""numbered contact sheet of the road scenes: python3 sheet_road.py l|p out.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
S='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/'; U='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/uifonts/'
import glob, io
from fontTools.ttLib import TTFont
def font(f, size, w=None):
    t=TTFont(f); t.flavor=None; b=io.BytesIO(); t.save(b); b.seek(0); return ImageFont.truetype(b, size)
K=[('hex','HEX BAY','육각 조명 정비소'),('trails','LIGHT TRAILS','밤의 고속도로'),('tunnel','TUNNEL RUN','터널 질주'),('skyway','SKYWAY','구름 위 도로'),('mirror','MIRROR LAKE','소금호수'),('map','LIVE MAP','빛나는 지도')]
m=sys.argv[1]; cols=2 if m=='l' else 3; W,H=(1200,554) if m=='l' else (560,1212); bar=64; g=18
sa=sorted(glob.glob(U+'fontsource-saira-condensed-5.3.1/package/files/*latin-800-normal.woff2'))[0]; pr=glob.glob(U+'pretendard-1.3.9/package/dist/web/static/woff2/Pretendard-Bold.woff2')[0]
fa=font(sa,40); fb=font(pr,23); rows=(len(K)+cols-1)//cols
o=Image.new('RGB',(cols*W+(cols+1)*g,rows*(H+bar)+(rows+1)*g),(11,14,20)); d=ImageDraw.Draw(o)
for i,(k,en,ko) in enumerate(K):
    x=g+(i%cols)*(W+g); y=g+(i//cols)*(H+bar+g); im=Image.open(S+f'r_{m}_g_{k}.jpg').convert('RGB').resize((W,H),Image.LANCZOS); o.paste(im,(x,y+bar))
    d.polygon([(x+12,y+6),(x+64,y+6),(x+52,y+bar-8),(x,y+bar-8)],fill=(255,75,43)); n=str(i+1); d.text((x+32-d.textlength(n,font=fa)/2,y+4),n,font=fa,fill=(11,14,20)); d.text((x+80,y+4),en,font=fa,fill=(244,241,234)); d.text((x+94+d.textlength(en,font=fa),y+18),ko,font=fb,fill=(170,176,188))
o.save(sys.argv[2],quality=90); print(o.size)
