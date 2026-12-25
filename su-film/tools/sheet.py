import sys
from PIL import Image,ImageDraw
S=sys.argv[1]; out=sys.argv[2]; ids=sys.argv[3:]
rows=[]; cur=[]; W=2060; x=0
ims=[(i,Image.open(f'{S}/renders/check/s_{i}.jpg')) for i in ids]
y=0; pos=[]; rowh=0
for i,im in ims:
    if x and x+im.width>W: x=0; y+=rowh+22; rowh=0
    pos.append((i,im,x,y)); x+=im.width+14; rowh=max(rowh,im.height)
H=y+rowh+22
sh=Image.new('RGB',(W,H),(18,18,18)); d=ImageDraw.Draw(sh)
for i,im,x,y in pos: sh.paste(im,(x,y+18)); d.text((x+4,y+3),str(i),fill=(255,220,120))
sh.save(out,quality=86); print(sh.size)
