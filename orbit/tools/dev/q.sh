S=/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n; cd $S
W="js:(async()=>{for(let i=0;i<400&&APP.state!=='play';i++)await new Promise(q=>setTimeout(q,250));return APP.state})()"
BUILD=1 TL=400 LINES_MAX=14 CUT=700 ./rp.sh "l|open:tier=low&fq=128&go=gimpo,f22;;file:$S/au.js;;$W;;js:SND.load(1).then(()=>SND.bank.size);;rec:f22b:REC(8,t=>{K('ShiftLeft',t>1)});;rec:boom:REC(8,t=>{if(t>1.2&&!window.__sm){window.__sm=1;G.cur.p.smash(90)}});;js:APP.state" "m|open:tier=low&fq=128&go=banpo,turbo;;file:$S/au.js;;$W;;js:SND.load(1).then(()=>SND.bank.size);;rec:turbob:REC(8,t=>{K('KeyW',t>1&&t<6);K('KeyS',t>6)});;js:Math.round(G.cur.b.speed*3.6)"
python3 - <<'PY'
import subprocess,numpy as np,soundfile as sf
S='/tmp/claude-0/-home-user-Runner/2fda49e3-f685-5feb-9761-a14bd043c267/scratchpad/n/sfx/rec/'
for n in ('f22b','boom','turbob'):
    subprocess.run(['ffmpeg','-v','error','-y','-i',S+n+'.webm','-ar','44100',S+n+'.wav']); x,sr=sf.read(S+n+'.wav',always_2d=True); m=x.mean(1); print(n,round(len(m)/sr,1),'s peak',round(float(np.abs(x).max()),2),' '.join(f"{20*np.log10(np.sqrt((m[i:i+sr//2]**2).mean())+1e-9):.0f}" for i in range(0,len(m)-sr//2,sr//2)))
PY
