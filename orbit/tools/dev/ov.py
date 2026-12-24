import numpy as np
from PIL import Image
def tone(x):
    x=np.clip(x*3.2,0,None); x=x/(1+x*0.35); return (np.clip(x,0,1)**(1/2.2)*255).astype(np.uint8)
d=np.load('../dl/wc/s2_core.npz'); a=d['a'][:3].astype(np.float32)/1e4
im=tone(a.transpose(1,2,0)); Image.fromarray(im).resize((1740,1312),Image.LANCZOS).save('p_core.jpg',quality=88)
d=np.load('../dl/wc/s2_seoul.npz'); a=d['a'][:3,::3,::3].astype(np.float32)/1e4
im=tone(a.transpose(1,2,0)); print(im.shape); Image.fromarray(im).save('p_seoulall.jpg',quality=88)
