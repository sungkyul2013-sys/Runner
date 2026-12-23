"""perch.py x0 x1 y0 y1 az dist h   where would he stand against the sky, seen from compass direction az?"""
import sys, math, numpy as np; sys.path.insert(0,'/home/user/Runner/su-film/src'); import sheet as S
A='/tmp/claude-0/s/673020358756/scratchpad/assets'; x0,x1,y0,y1,az,d,h=map(float,sys.argv[1:8]); s=S.Sheet(A+'/paper/world',A+'/pulp'); H=lambda X,Y: s.hill(np.asarray(X,float),np.asarray(Y,float)); out=[]
for x in np.arange(x0,x1,1.):
    for y in np.arange(y0,y1,1.):
        ex,ey=x+d*math.cos(math.radians(az)),y+d*math.sin(math.radians(az)); h0=float(H([x],[y])[0]); z=float(H([ex],[ey])[0])+h; t=np.linspace(.04,.985,120); gz=H(ex+(x-ex)*t,ey+(y-ey)*t); T=np.linspace(1.015,5.,160); Xb,Yb=ex+(x-ex)*T,ey+(y-ey)*T; bx,by=s.mm(Xb,Yb); inb=(bx>0)&(bx<148)&(by>0)&(by<196); zb=np.where(inb,H(Xb,Yb),-30.); foot=(h0-z)/d; head=(h0+1.8-z)/d; block=np.max((gz-z)/(t*d)); hor=np.max((zb-z)/(T*d)); out.append(((head-max(hor,foot,block))/(head-foot),(head-max(block,foot))/(head-foot),x,y,ex,ey,math.degrees(foot)))
out=[o for o in out if o[1]>.9]; out.sort(key=lambda o:-o[0])
for o in out[:9]: print('sky %.2f seen %.2f  man [%.0f, %.0f]  eye [%.1f, %.1f]  foot %.1f'%o)
