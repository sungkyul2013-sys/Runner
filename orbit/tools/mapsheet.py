"""The world map's picture: satellite colours with relief shading, the sea by distance to the shore. usage: mapsheet.py OUT_DIR"""
import sys, time, numpy as np, cv2
from PIL import Image
from world import sample
def srgb(x): return np.where(x <= .0031308, x*12.92, 1.055*np.power(np.maximum(x, 1e-6), 1/2.4)-.055)
def sheet(x0, z0, w, h, res, path, q, zf):
    T = 512; out = np.zeros((h, w, 3), np.float32); M = np.zeros((h, w), np.float32)
    for j in range(0, h, T):
        for i in range(0, w, T):
            s = sample(x0+i*res, z0+j*res, T, res); hh = s['h'].astype(np.float32); sd = s['sdf'].astype(np.float32); c = np.clip(s['rgb'], 0, 1)
            gx = cv2.Sobel(hh, cv2.CV_32F, 1, 0, ksize=3)/(8*res)*zf; gz = cv2.Sobel(hh, cv2.CV_32F, 0, 1, ksize=3)/(8*res)*zf
            L = np.array([-.55, .62, -.56]); L /= np.linalg.norm(L); n = np.sqrt(gx*gx+gz*gz+1); sh = (-gx*L[0]+L[1]-gz*L[2])/n/L[1]
            c = srgb(np.clip(c*2.1, 0, 1)); lum = c.mean(-1, keepdims=True); c = np.clip(lum+(c-lum)*1.18, 0, 1); c = c*np.clip(.34+.66*sh, .25, 1.55)[..., None]
            c = c*.86+np.array([.03, .036, .05])
            m = np.clip(sd/res+.5, 0, 1); y, x = min(T, h-j), min(T, w-i); out[j:j+y, i:i+x] = c[:y, :x]; M[j:j+y, i:i+x] = m[:y, :x]
        print(j, h, f'{time.time()-t0:.0f}s', flush=True)
    dd = cv2.distanceTransform((M < .5).astype(np.uint8), cv2.DIST_L2, 5)*res; a = np.exp(-dd/700)[..., None]; b = np.exp(-dd/6000)[..., None]  # one distance field over the whole sheet, so no seams
    sea = np.array([.045, .105, .17])*(1-b)+np.array([.075, .19, .28])*b; sea = sea*(1-a*.55)+np.array([.16, .36, .43])*a*.55; out = out*M[..., None]+sea*(1-M[..., None])
    im = Image.fromarray((np.clip(out, 0, 1)*255+.5).astype(np.uint8)); im.save(path, quality=q, method=6); import os; print(path, im.size, os.path.getsize(path)//1024, 'KB')
t0 = time.time(); O = sys.argv[1]
sheet(-131072, -131072, 2048, 2048, 128., f'{O}/map0.webp', 80, 2.2)
sheet(-24576, -36864, 2560, 1792, 32., f'{O}/map1.webp', 78, 1.5)
