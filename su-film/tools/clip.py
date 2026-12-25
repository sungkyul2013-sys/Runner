"""clip.py 'exr glob' out.mp4 '{finish}' [fps] [width]   finishes every frame of a rendered clip with its own film grain and encodes it (H.264, plays everywhere)"""
import sys, json, glob, subprocess, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import finish as F, cv2
a=sys.argv[1:]; L=sorted(glob.glob(a[0])); k=json.loads(a[2]); fps=a[3] if len(a)>3 else '24'; W=int(a[4]) if len(a)>4 else 0; p=None
for i,f in enumerate(L):
    y=(np.clip(F.finish(F.load(f),**{**k,'seed':1000+i}),0,1)*255+.5).astype(np.uint8); h,w=y.shape[:2]
    if W and W!=w: y=cv2.resize(y,(W,int(round(h*W/w))),interpolation=cv2.INTER_AREA); h,w=y.shape[:2]
    y=y[:h//2*2,:w//2*2]; h,w=y.shape[:2]
    if p is None: p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',fps,'-i','-','-c:v','libx264','-crf','15','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',a[1]],stdin=subprocess.PIPE)
    p.stdin.write(y.tobytes())
p.stdin.close(); p.wait(); print(a[1],len(L),'frames',w,h)
