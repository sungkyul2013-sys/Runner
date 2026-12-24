import sys,json,numpy as np
from PIL import Image, ImageDraw
# slice.py OUT name:y0:y1[:x0:x1] ... : top view between heights y0..y1, and side view between x0..x1, 100 px per metre grid every .2 m
rows=[]; import os; YR0=float(os.environ.get("Y0","0")); YR1=float(os.environ.get("Y1","2.1"))
for a in sys.argv[2:]:
    p=a.split(':'); n=p[0]; y0,y1=float(p[1]),float(p[2]); x0,x1=(float(p[3]),float(p[4])) if len(p)>4 else (-.7,0)
    P=np.fromfile(f'sl_{n}.bin',np.float32).reshape(-1,4); K=170
    def view(m,u,v,ur,vr,flip=False):
        W=int((ur[1]-ur[0])*K); H=int((vr[1]-vr[0])*K); U=((P[m,u]-ur[0])*K).astype(int); V=((P[m,v]-vr[0])*K).astype(int); ok=(U>=0)&(U<W)&(V>=0)&(V<H); c=np.zeros((H,W),np.float32); np.add.at(c,(V[ok],U[ok]),1); c=np.log1p(c); c=c/np.percentile(c[c>0],99) if c.max()>0 else c; c=np.clip(c,0,1); im=(255-c*235).astype(np.uint8); 
        if flip: im=im[::-1]
        I=Image.fromarray(im).convert('RGB'); d=ImageDraw.Draw(I)
        for q in np.arange(np.ceil(ur[0]*5)/5,ur[1],.2):
            x=(q-ur[0])*K; d.line([(x,0),(x,H)],fill=(255,90,60) if abs(q)<.01 else (170,200,255),width=1); d.text((x+2,1),f'{q:.1f}',fill=(200,0,0))
        for q in np.arange(np.ceil(vr[0]*5)/5,vr[1],.2):
            y=(q-vr[0])*K; y=H-y if flip else y; d.line([(0,y),(W,y)],fill=(255,90,60) if abs(q)<.01 else (170,200,255),width=1); d.text((1,y+1),f'{q:.1f}',fill=(200,0,0))
        d.text((W//2-20,H-14),n,fill=(0,0,0)); return I
    zr=(-1.7,1.5)
    A=view((P[:,1]>y0)&(P[:,1]<y1),0,2,(-.95,.95),zr); B=view((P[:,0]>x0)&(P[:,0]<x1),2,1,zr,(YR0,YR1),True)
    I=Image.new('RGB',(A.width+B.width+8,max(A.height,B.height)),(255,255,255)); I.paste(A,(0,0)); I.paste(B,(A.width+8,0)); rows.append(I)
c=2; W=max(i.width for i in rows); H=max(i.height for i in rows); o=Image.new('RGB',(W*c+8,(H+8)*(-(-len(rows)//c))),(255,255,255))
for i,I in enumerate(rows): o.paste(I,((W+8)*(i%c),(H+8)*(i//c)))
o.save(sys.argv[1],quality=90); print(o.size)
