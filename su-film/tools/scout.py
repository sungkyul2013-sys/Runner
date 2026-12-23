"""scout.py x y az0 az1 dist heights...  where can a camera stand so that the man is seen from boots to hood against the sky?"""
import sys, math, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import sheet as S
A='/tmp/claude-0/s/673020358756/scratchpad/assets'; x,y,a0,a1=map(float,sys.argv[1:5]); D=[float(v) for v in sys.argv[5].split(',')]; HH=[float(v) for v in sys.argv[6].split(',')]; s=S.Sheet(A+'/paper/world',A+'/pulp'); s.calm=((x,y,2.6,.85),)
H=lambda X,Y: s.hill(np.asarray(X,float),np.asarray(Y,float)); h0=float(H([x],[y])[0]); out=[]
for d in D:
    for az in np.arange(a0,a1,7.5):
        ex,ey=x+d*math.cos(math.radians(az)),y+d*math.sin(math.radians(az)); mx,my=s.mm(ex,ey)
        if not(2<mx<146 and 2<my<194): continue
        g=float(H([ex],[ey])[0]); t=np.linspace(.04,.985,160); X,Y=ex+(x-ex)*t,ey+(y-ey)*t; gz=H(X,Y); T=np.linspace(1.015,5.,200); Xb,Yb=ex+(x-ex)*T,ey+(y-ey)*T; bx,by=s.mm(Xb,Yb); inb=(bx>0)&(bx<148)&(by>0)&(by<196); zb=np.where(inb,H(Xb,Yb),-30.)
        for h in HH:
            z=g+h; block=np.max((gz-z)/(t*d)); foot=(h0-z)/d; head=(h0+1.8-z)/d; hor=np.max((zb-z)/(T*d)); out.append((max(0,min(1,(head-max(block,foot))/(head-foot))), (head-max(hor,foot))/(head-foot), d, az, h, ex, ey, math.degrees(math.atan(foot))))
out=[o for o in out if o[0]>.97]; out.sort(key=lambda o:-o[1]); print('visible from boots up:',len(out))
for o in out[:int(sys.argv[7]) if len(sys.argv)>7 else 10]: print('sky behind %.2f  dist %.1f az %.0f h %.2f  eye [%.1f, %.1f]  foot angle %.1f'%o[1:])
