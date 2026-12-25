import sys,os
from PIL import Image, ImageDraw
# lsheet.py PAGE cars... : rows of three lamp pictures
p=sys.argv[1]; L=sys.argv[2:]; w,h=520,313; o=Image.new('RGB',(w*3,h*len(L))); d=ImageDraw.Draw(o)
for j,c in enumerate(L):
    for i,k in enumerate('abc'):
        f=f'r_{p}_{k}_{c}.jpg'
        if os.path.exists(f):
            im=Image.open(f).convert('RGB'); W,H=im.size; im=im.crop((int(W*.14),int(H*.06),int(W*.86),H)) ; o.paste(im.resize((w,h),Image.LANCZOS),(w*i,h*j))
    d.text((6,h*j+4),c,fill=(255,255,0))
o.save('c.jpg',quality=92); print(o.size)
