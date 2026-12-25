"""spec.py OUT.png file… : spectrograms (log frequency 30 Hz-12 kHz) with loudness, one row per file"""
import sys, numpy as np, soundfile as sf
from scipy.signal import stft
from PIL import Image, ImageDraw
W=int(620); H=190; rows=[]
for f in sys.argv[2:]:
    x,sr=sf.read(f); x=x.mean(1) if x.ndim>1 else x
    n=4096 if sr>40000 else 2900; F,T,Z=stft(x,sr,nperseg=n,noverlap=n-max(1,len(x)//W)); A=20*np.log10(np.abs(Z)+1e-7)
    fy=np.geomspace(12000 if sr>26000 else sr*.48,30,H-14); idx=np.clip(np.searchsorted(F,fy),0,len(F)-1); xi=np.linspace(0,A.shape[1]-1,W).astype(int); M=A[idx][:,xi]; M=np.clip((M+92)/72,0,1)
    im=np.stack([np.clip(M*1.6,0,1),np.clip(M*1.8-.6,0,1),np.clip(.5-np.abs(M-.35)*1.6,0,1)+np.clip(M*3-2.2,0,1)],-1); im=Image.fromarray((np.clip(im,0,1)*255).astype('uint8')); c=Image.new('RGB',(W,H)); c.paste(im,(0,14)); d=ImageDraw.Draw(c); r=np.sqrt(np.mean(x**2)); d.text((3,1),f"{f.split('/')[-1]}  {len(x)/sr:.2f}s  rms {20*np.log10(r+1e-9):.1f} dB  peak {np.abs(x).max():.2f}  sr {sr}",fill=(255,255,255))
    for q in (100,1000,10000): 
        y=14+int(np.argmin(abs(fy-q))); d.line((0,y,8,y),fill=(255,255,255)); d.text((10,y-6),str(q),fill=(200,200,200))
    rows.append(c)
cols=2 if len(rows)>1 else 1; o=Image.new('RGB',(W*cols+6*(cols-1),(H+4)*(-(-len(rows)//cols)))); [o.paste(r,((i%cols)*(W+6),(i//cols)*(H+4))) for i,r in enumerate(rows)]; o.save(sys.argv[1])
