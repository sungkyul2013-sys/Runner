import sys, glob, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
fd=sys.argv[1]; out=sys.argv[2]
L=["아우 보아라.","가을에 마을이 탔다.","어머니가 돌아가셨다.","순이도 갔다.","나도 간다, 천천히 와"]
fs=sorted(glob.glob(fd+'/*.ttf')+glob.glob(fd+'/*.otf')); cells=[]
for f in fs:
    im=Image.new('L',(620,430),245); d=ImageDraw.Draw(im)
    try:
        ft=ImageFont.truetype(f,64)
        for i,t in enumerate(L): d.text((18,28+i*78),t,20,font=ft)
    except Exception as e: d.text((10,200),str(e)[:50],0)
    d.text((8,4),os.path.basename(f),90); cells.append(np.asarray(im))
while len(cells)%4: cells.append(np.full((430,620),245,np.uint8))
cv2.imwrite(out,np.vstack([np.hstack(cells[i:i+4]) for i in range(0,len(cells),4)]))
print(len(fs))
