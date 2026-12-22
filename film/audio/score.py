"""Soundtrack for EMBER: every sound is synthesised here, locked to the 90 BPM / 16-frame beat grid."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve, sosfiltfilt
from scipy.io import wavfile
import sys
SR=48000; BEAT=60/90; CUT=np.cumsum([0,5,4,3,3,2,4,3,4,4,3,5,3,5])*BEAT  # scene starts
DUR=CUT[-1]+1.6; N=int(DUR*SR); T=np.arange(N)/SR; rng=np.random.default_rng(27)
fire,dna,neuron,quantum,chip,ai,city,race,jet,orbit,war,hole,dawn,end=CUT
def env(t0,a,h,r,n=N):
    t=np.arange(n)/SR-t0; e=np.zeros(n); e=np.where((t>=0)&(t<a),np.sin(np.clip(t/max(a,1e-4),0,1)*np.pi/2)**2,e); e=np.where((t>=a)&(t<a+h),1,e); return np.where(t>=a+h,np.exp(-(t-a-h)/max(r,1e-4)*3),e)
def ramp(t0,t1,p=1.): return np.clip((T-t0)/(t1-t0),0,1)**p
def flt(x,lo=None,hi=None,o=2):
    if lo and hi: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    elif lo: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,hi,'low',fs=SR,output='sos')
    return sosfilt(s,x)
def noise(n=N): return rng.standard_normal(n)
def pan(x,p): p=np.asarray(p); a=(p+1)*np.pi/4; return np.stack([x*np.cos(a),x*np.sin(a)])
def wide(x,d=.011): k=int(d*SR); return np.stack([x,np.concatenate([np.zeros(k),x[:-k]])])
def put(buf,x,t,g=1.,p=0.):
    i=int(t*SR); x=pan(x,p) if x.ndim==1 else x; j=max(0,-i); i=max(i,0); m=min(x.shape[1]-j,N-i)
    if m>0: buf[:,i:i+m]+=g*x[:,j:j+m]
def reverb(sec,dark,seed):
    r=np.random.default_rng(seed); n=int(sec*SR); t=np.arange(n)/SR; o=[]
    for c in range(2):
        x=r.standard_normal(n)*np.exp(-t*6.9/sec); x=flt(x,60,dark); x[:int(.012*SR)]*=np.linspace(0,1,int(.012*SR)); o.append(x/np.sqrt((x**2).sum()))
    return np.stack(o)
def wet(b,ir): return np.stack([fftconvolve(b[c],ir[c])[:N] for c in range(2)])
def saw(f,det=0.,ph=0.,n=N,H=26):
    f=np.broadcast_to(f,(n,)); p=2*np.pi*np.cumsum(f*(2**(det/1200)))/SR+ph; o=np.zeros(n)
    for k in range(1,H+1): o+=np.sin(k*p)/k*np.exp(-k/14.)*(k*np.max(f)<15000)
    return o
def sweep_lp(x,fc): # time-varying one-pole x2 on blocks
    o=np.zeros_like(x); z=np.zeros((2,2)); B=512
    for i in range(0,len(x),B):
        f=float(np.clip(fc[min(i,len(fc)-1)],30,18000)); s=butter(2,f,'low',fs=SR,output='sos'); o[i:i+B],z0=sosfilt(s,x[i:i+B],zi=z[:1]); z[:1]=z0
    return o
M=lambda n:440*2**((n-69)/12)
music=np.zeros((2,N)); sfx=np.zeros((2,N)); sub=np.zeros((2,N)); space=np.zeros((2,N))
# --- score: D minor, one rising line. each scene opens the chord further; silence after the detonation; D major at dawn
CH=[(fire,dna,[38,50],.35),(dna,neuron,[38,50,57,65],.55),(neuron,quantum,[34,46,53,58,65],.62),(quantum,chip,[31,43,50,58,62],.55),(chip,ai,[33,45,52,57,64],.6),(ai,city,[38,50,57,62,65,69],.80),(city,race,[34,46,53,62,65,70],.85),(race,jet,[29,41,48,57,65,69,72],.85),(jet,orbit,[36,48,55,64,67,72,76],1.0),(orbit,war,[34,46,53,58,65,70,74,77],1.0),(war,war+BEAT*4.05,[38,45,50,57,62,65,69,74],.85)]
bus=np.zeros(N); L=np.zeros(N); Rr=np.zeros(N)
for a,b,notes,g in CH:
    n0=int(max(a-.25,0)*SR); n1=min(N,int((b+.5)*SR)); n=n1-n0; t=np.arange(n)/SR+n0/SR
    e=np.clip((t-(a-.22))/.5,0,1)**1.3*np.clip((b+.28-t)/.45,0,1)
    if a==war: e*=(t<war+4.07*BEAT)
    for i,m in enumerate(notes):
        v=1+.0035*np.sin(2*np.pi*(4.6+.23*i)*t+i)*np.clip((t-a)/1.2,0,1)
        for c,buf in((0,L),(1,Rr)):
            x=saw(M(m)*v,det=[-7,6][c]+rng.uniform(-3,3),ph=rng.uniform(0,6),n=n,H=22); buf[n0:n1]+=x*e*g*(.9 if m<48 else .55)/np.sqrt(len(notes))
br=np.interp(T,[0,fire+1,dna,ai,race,jet,orbit,war,war+2.6,hole,end],[180,300,520,1100,1900,3400,5200,4200,6500,200,200])
L=sweep_lp(L,br);Rr=sweep_lp(Rr,br); music+=np.stack([L,Rr])*.16
# pulse: heart -> sixteenth ostinato that climbs with the edit
def pluck(m,d=.22,b=3000):
    n=int(d*SR); t=np.arange(n)/SR; x=saw(M(m),n=n,H=18)*np.exp(-t*16); return flt(x,None,b)*np.minimum(1,t/.002)
seq=[62,69,65,69,74,69,65,69]
t=dna
while t<war+4.0*BEAT-1e-6:
    k=int(round((t-dna)/(BEAT/4))); prog=(t-dna)/(war-dna); base=0 if t<ai else 0; m=seq[k%8]+({0:0}.get(0))
    for a,b,notes,g in CH:
        if a<=t+1e-6<b: pc=sorted(notes)[1:] ; m=pc[(k*3)%len(pc)]+12
    if t>=neuron or k%2==0: put(music,pluck(m,.24,900+5200*min(1,prog)),t,(.05+.12*min(prog,1.)),.55*np.sin(k*1.9))
    t+=BEAT/4
def boom(f0=95,f1=34,d=1.3,g=1.):
    n=int(d*SR); t=np.arange(n)/SR; f=f1+(f0-f1)*np.exp(-t*22); x=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t*3.6/d*1.6); x=np.tanh(x*2.2)*.75; c=flt(noise(n),None,1800)*np.exp(-t*60)*.35; return (x+c)*g
def taiko(d=.7,f=78): n=int(d*SR); t=np.arange(n)/SR; return np.tanh((np.sin(2*np.pi*np.cumsum(f*(1+.9*np.exp(-t*34)))/SR)*np.exp(-t*8)+flt(noise(n),200,2600)*np.exp(-t*42)*.6)*1.7)
# heartbeat under the first scenes, then drums
for b in range(0,17):
    t0=b*BEAT*1.0
    if 1<=b: put(sub,boom(62,40,.42),t0,.30+.02*b); put(sub,boom(56,38,.34),t0+.20,.17+.01*b)
for i,c in enumerate(CUT[1:11]): put(sub,boom(110,31,1.8),c,[.55,.5,.5,.45,.7,.75,.9,.95,.8,1.][i])
t=race
while t<war+4*BEAT-1e-6:
    k=int(round((t-race)/(BEAT/2))); quiet=(orbit<=t+1e-6<orbit+2*BEAT)
    if not quiet: put(sub,taiko(.7,[74,92,82,98][k%4]),t,.42 if k%2==0 else .24,[-.3,.3][k%2])
    if t>=war and not quiet: put(sub,taiko(.4,130),t+BEAT/4,.2,.45)
    t+=BEAT/2
# risers into the big cuts
for c,l,g in((dna,1.2,.10),(ai,1.0,.12),(city,.8,.12),(race,1.1,.20),(jet,1.2,.26),(war,1.6,.30)):
    n=int(l*SR); t=np.arange(n)/SR/l; x=noise(n); x=flt(x,300)*t**2.6; f=200*2**(t*3.6); y=np.sin(2*np.pi*np.cumsum(f)/SR)*t**2.5*.5; put(space,wide(x*.5+y,.007),c-l,g)
# --- fire: two strikes of flint in the dark (picture: 0.42 s and 0.92 s), then the tinder catches - no fire is heard before it is seen
f=flt(noise(),40,420)*(.55+.45*flt(noise(),None,3.)*14)*(1-ramp(dna-.4,dna+.9))*ramp(.96,1.9); sfx+=wide(f*.22,.017)
for _ in range(150):
    t0=1.02+(rng.uniform(.25,dna+.4)-.25)*(dna-.62)/(dna+.15); d=rng.uniform(.004,.035); n=int(d*SR); x=noise(n)*np.exp(-np.arange(n)/n*6); put(sfx,flt(x,900,9000,1),t0,rng.uniform(.02,.22)**1.2,rng.uniform(-.9,.9))
n=int(.5*SR);scr=flt(noise(n),2500,11000); r2=np.random.default_rng(5)
for t0,g,det in((.417,.80,1.),(.917,1.,.93)):
    t=np.arange(n)/SR; x=scr*np.exp(-t*28)*.9+scr[::-1]*np.exp(-((t-.028)/.016)**2)*.45  # the scrape
    for fr,dc,a in((2140,70,.34),(3390,95,.26),(5230,130,.18),(1180,60,.24),(310,42,.55)): x=x+np.sin(2*np.pi*fr*det*t)*np.exp(-t*dc)*a*.5  # stone on stone
    put(sfx,x,t0,.42*g,.05); put(space,x,t0,.40*g,0)
    for _ in range(34):  # hot iron falling through the air
        k=int(r2.uniform(.002,.010)*SR); put(sfx,flt(r2.standard_normal(k)*np.exp(-np.arange(k)/k*6),3500,12000,1),t0+.02+r2.random()**1.7*.42,r2.uniform(.02,.09)*g,r2.uniform(-.5,.5))
# --- biology: fluid, slow breath
x=flt(noise(),90,700)*np.clip(env(dna-.3,.6,BEAT*3.3,.5),0,1)*(1+.6*np.sin(2*np.pi*.9*T)); sfx+=wide(x*.16,.021)
for i in range(44):
    t0=dna+rng.uniform(0,4*BEAT); n=int(.16*SR); t=np.arange(n)/SR; f0=rng.uniform(300,1400); put(space,np.sin(2*np.pi*np.cumsum(f0*(1+2.2*t))/SR)*np.exp(-t*30)*np.minimum(1,t/.006),t0,.075,rng.uniform(-.8,.8))
# --- neurons: electric snaps travelling across the image
for i in range(34):
    t0=neuron+3*BEAT*(rng.random()**.8); n=int(.30*SR); t=np.arange(n)/SR; x=flt(noise(n),1500,9000)*np.exp(-t*70)+.5*np.sin(2*np.pi*rng.uniform(1800,5200)*t)*np.exp(-t*24); p=np.linspace(-1,1,n)*rng.choice([-1,1]); put(space,pan(x,p),t0,.10)
# --- quantum: beating glass tones and a reversed breath
for i,m in enumerate([86,93,98,101,105]):
    e=np.clip(env(quantum-.1+.12*i,.35,1.1,.8),0,1); y=np.sin(2*np.pi*M(m)*T+3*np.sin(2*np.pi*(1.5+i*.37)*T))*e; space+=wide(y*.024,.013)
# --- chip: relay clatter in 32nds
for i in range(32):
    n=int(.03*SR); x=flt(noise(n),2400,12000)*np.exp(-np.arange(n)/n*9); put(sfx,x,chip+i*BEAT*2/32,.05+.10*(i%4==0),(-1)**i*.6)
# --- machine hand: servos closing, a held breath, then the bloom
t=np.arange(int(1.5*SR))/SR; f=240+170*np.sin(2*np.pi*.55*t)+60*np.sin(2*np.pi*2.1*t); s=(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR))*.3+np.sin(4*np.pi*np.cumsum(f)/SR))*np.exp(-((t-.75)/.42)**2); put(sfx,flt(s,300,3600),ai+.05,.05,-.2)
for i,m in enumerate([62,69,74,77,81,86,89]): 
    n=int(2.2*SR); t=np.arange(n)/SR; put(space,(np.sin(2*np.pi*M(m)*t)+.4*np.sin(4.01*np.pi*M(m)*t))*np.exp(-t*2.4)*np.minimum(1,t/.01),ai+1.25+i*.055,.075,(-1)**i*.5)
# --- city: distant wash, then wind as the camera dives
x=flt(noise(),70,900)*np.clip(env(city-.2,.5,BEAT*2.4,.3),0,1); x2=flt(noise(),400,5000)*ramp(city+.7,race,2.2)*(T<race+.12); sfx+=wide(x*.12+x2*.34,.015)
# --- racing: three high-revving V6s, gearshifts, doppler, skids, tunnel slap
def engine(t0,t1,g,det,fb):
    n0=int(t0*SR);n=int((t1-t0)*SR); t=np.arange(n)/SR; shift=.62; sp=(t%shift)/shift; gear=np.floor(t/shift); rpm=(10200+2300*sp**.8+gear*180)*det; f=rpm/60*3; close=np.exp(-((t0+t-fb)/.24)**2); dop=1+.10*np.tanh(-(t0+t-fb)/.10); f=f*dop
    p=2*np.pi*np.cumsum(f)/SR; x=sum(np.sin(p*k*.5+.7*k*k)*a for k,a in((1,.55),(2,1.),(3,.42),(4,.62),(5,.25),(6,.44),(8,.28),(10,.16),(12,.12),(16,.06))); x*=1+.22*flt(noise(n),None,140)*6; x=np.tanh(x*1.05+.35*flt(noise(n),500,5200)); cut=np.where(sp<.045,.25,1.); cut=flt(cut,None,130,1); e=np.minimum(1,t/.10)*np.minimum(1,(t1-t0-t)/.22); return x*cut*e*(.34+1.15*close)*g,close
for det,fb,pn,g in((1.,race+.72,-.35,.20),(1.043,race+1.12,.55,.19),(.957,race+2.2,.05,.10)):
    x,c=engine(race-.22,jet+.12,g,det,fb); n=len(x); p=np.clip(pn+np.linspace(.15,-.15,n),-1,1); put(sfx,pan(flt(x,110,9500),p),race-.22); put(space,pan(flt(x,300,4200),-p),race-.18,.40)
for q in(.52,.60,.70,.80): 
    n=int(.16*SR); put(sfx,np.tanh(flt(noise(n),80,2600)*np.exp(-np.arange(n)/SR*46)*2.2),race+q,.34,-.4)
x=flt(noise(),2600,12000)*(np.exp(-((T-race-.18)/.17)**2)+np.exp(-((T-race-1.62)/.17)**2)); sfx+=pan(x*.16,-.3)
# lamps passing overhead: 84 m/s over 7 m
i=0;n=int(.05*SR);wh=flt(noise(n),200,1600)*np.hanning(n)
while race+i*7/84<jet: put(sfx,wh,race+i*7/84,.09,(-1)**i*.5); i+=1
# --- jet: afterburner tear and crackle, long climb
e=np.clip(env(jet-.10,.10,BEAT*3.4,.55),0,1); r=flt(noise(),30,260)*1.2+flt(noise(),300,5200)*.42; cr=np.abs(flt(noise(),None,38))*9; r=np.tanh(r*(0.6+cr)*1.3)*e*(.55+.9*np.exp(-((T-jet-1.0)/.33)**2)); sfx+=np.stack([r*np.clip(1.-.5*ramp(jet+.6,jet+1.4),0,1),r*np.clip(.5+.5*ramp(jet+.6,jet+1.4),0,1)])*.42
put(sub,boom(120,26,2.4),jet+1.02,.9)
# --- orbit: air thins to nothing, radio dust
x=flt(noise(),50,500)*np.clip(env(orbit-.1,.25,BEAT*2,.5),0,1); sfx+=wide(x*.13,.02)
for i in range(9):
    n=int(.07*SR);t=np.arange(n)/SR; put(space,np.sin(2*np.pi*rng.choice([1180,1760,2350])*t)*np.hanning(n),orbit+.15+i*.21,.035,(-1)**i*.7)
# --- war
def blast(d,g,lp=3200): n=int(d*SR);t=np.arange(n)/SR; x=flt(noise(n),None,lp)*np.exp(-t*5/d)+flt(noise(n),None,160)*4*np.exp(-t*3.2/d); return np.tanh((x+boom(90,24,d)*1.4)*1.5)*g
for q,g,p in((.0,.30,-.5),(.28,.26,.4),(.62,.36,-.6),(1.02,.38,.5),(1.51,1.0,.25),(1.78,.6,.35),(1.92,.6,-.2),(2.16,.66,-.1),(2.40,.72,-.1),(2.58,.8,0.)): put(sfx,blast(1.5,g*.62),war+q,1.,p)
for i in range(46):
    q=-.05+i*.058+rng.uniform(0,.02)
    if q>2.70: break
    n=int(.20*SR);t=np.arange(n)/SR;f=rng.uniform(900,2600)*np.exp(-t*13)+90; put(sfx,np.tanh(np.sin(2*np.pi*np.cumsum(f)/SR)*2)*np.exp(-t*17),war+q,.085,rng.uniform(-.9,.9))
n=int(.75*SR);t=np.arange(n)/SR; put(sfx,wide(np.sin(2*np.pi*np.cumsum(70*2**(t/.75*4.3))/SR)*(t/.75)**2+flt(noise(n),1500,8000)*(t/.75)**3*.3),war+1.46-.75,.24)
n=int(.5*SR);t=np.arange(n)/SR; put(sfx,np.tanh(3*np.sin(2*np.pi*np.cumsum(3200*np.exp(-t*9)+60)/SR))*np.exp(-t*7),war+1.46,.36)
n=int(.62*SR);t=np.arange(n)/SR/.62; put(space,wide(flt(noise(n),200,6000)*t**3+np.sin(2*np.pi*np.cumsum(120*2**(t*4.6))/SR)*t**2),war+2.80-.62,.38)
# everything above dies at the detonation: only what survives in the ear
mute=1-ramp(war+2.84,war+2.92); body=lambda b:b*np.where(T<war+2.84,1,mute)
IR=reverb(2.6,5200,3); IRL=reverb(6.5,3600,5)
mix=body(music)+body(sfx)+body(sub)+body(space)*.5
mix+=body(wet(space,IR))*.9+body(wet(sfx,IR))*.10+body(wet(music,IR))*.55
post=np.zeros((2,N))
ring=np.sin(2*np.pi*4186*T)*.6+np.sin(2*np.pi*4193*T)*.4; post+=np.stack([ring,ring])*np.clip(env(war+2.86,.02,.12,2.0),0,1)*.030
imp=blast(3.2,1.,700); q=np.zeros((2,N)); put(q,imp,war+2.86,.55); post+=np.stack([flt(q[c],None,120) for c in(0,1)])
# --- silence: one breath, one low tone, the ember ticking
x=np.sin(2*np.pi*M(26)*T)*np.clip(env(hole-.1,1.2,BEAT*1.8,1.4),0,1); post+=np.stack([x,x])*.16
for t0 in(hole+.55,hole+1.02,hole+1.7): n=int(.012*SR); put(post,flt(noise(n),1800,9000)*np.exp(-np.arange(n)/n*5),t0,.12,-.1)
# --- dawn: D major, felt piano and strings; the last sound is the first
dm=np.zeros((2,N))
def piano(m,d=4.5,v=1.):
    n=int(d*SR);t=np.arange(n)/SR;f=M(m);x=np.zeros(n)
    for k in range(1,12): x+=np.sin(2*np.pi*f*k*np.sqrt(1+.0004*k*k)*t+k)*np.exp(-t*(1.0+.55*k)*(f/220)**.35)/k**1.45
    return flt(x*np.minimum(1,t/.004),None,3400)*v
for t0,notes,v in((dawn-.02,[38,57],.8),(dawn+.5*BEAT,[62],.6),(dawn+1*BEAT,[66],.8),(dawn+2*BEAT,[69,50],.8),(dawn+2.5*BEAT,[74],.6),(dawn+3*BEAT,[78,43,62],.95),(dawn+4*BEAT,[74,38,57],.7)):
    for j,m in enumerate(notes): put(dm,piano(m,4.5,v),t0+.012*j,.20,(m-60)/40)
st=np.zeros((2,N)); t0s=dawn+.2
for i,m in enumerate([50,57,62,66,69,74,78]):
    e=np.clip((T-t0s-.12*i)/1.7,0,1)**1.6*np.clip((dawn+4.35*BEAT-T)/1.0,0,1)**1.3
    for c in(0,1): st[c]+=saw(M(m)*(1+.003*np.sin(2*np.pi*4.9*T+i)),det=[-6,7][c]+i*.6,ph=i,H=14)*e/3
st=np.stack([flt(st[c],90,2400) for c in(0,1)]); dm+=st*.115
post+=dm*.8+wet(dm,IRL)*.55
f=flt(noise(),60,700)*(.6+.4*flt(noise(),None,4.)*12)*ramp(dawn+1.98,dawn+2.7)*np.clip((end+.9-T)/.7,0,1); post+=wide(f*.055,.017)
for _ in range(26):
    t0=dawn+2.0+rng.random()*1.9; n=int(rng.uniform(.004,.026)*SR); put(post,flt(noise(n)*np.exp(-np.arange(n)/n*6),1000,8000,1),t0,rng.uniform(.03,.13),rng.uniform(-.4,.4))
put(post,boom(60,41,.5),dawn+4*BEAT,.30); put(post,boom(55,39,.42),dawn+4*BEAT+.2,.18)
mix+=post
# --- master: tilt, glue, true-peak-safe limiter
mix=np.stack([flt(mix[c],24) for c in(0,1)])
lv=np.sqrt(flt(np.maximum((mix**2).mean(0),0),None,6.)+1e-9); g=np.minimum(1,(lv/.24)**-.30); mix*=np.clip(g,.35,1)
ride=np.interp(T,[0,fire+1.5,dna,neuron,quantum,chip,ai,city,race,jet,orbit,orbit+1.6,war,war+2.8,war+3.02,hole+.02,hole+.4,dawn-.1,dawn+1.2,dawn+2.4,end],[.34,.50,.52,.60,.64,.70,.66,.80,.98,1.05,.80,.90,1.15,1.25,.9,.30,.26,.30,.62,.70,.6]); mix*=ride*1.25
pk=np.abs(mix).max(0); w=int(.004*SR); from_=np.lib.stride_tricks.sliding_window_view(np.pad(pk,(w,w)),2*w+1).max(1); lim=np.minimum(1,.93/np.maximum(from_,1e-6)); lim=np.convolve(np.pad(lim,(w,w),'edge'),np.hanning(2*w+1)/np.hanning(2*w+1).sum(),'valid'); mix*=lim
mix*=np.minimum(1,T/.03)*np.clip((DUR-T)/.35,0,1); mix=np.clip(mix,-.97,.97)
out=sys.argv[1] if len(sys.argv)>1 else 'score.wav'; wavfile.write(out,SR,(mix.T*32767).astype(np.int16))
for i,(a,b) in enumerate(zip(CUT[:-1],CUT[1:])): s=mix[:,int(a*SR):int(b*SR)]; print(f'{i+1:2d} {a:6.2f}s rms {20*np.log10(np.sqrt((s**2).mean())+1e-9):6.1f} dB peak {np.abs(s).max():.2f}')
