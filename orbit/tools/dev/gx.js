window.FR=(n)=>new Promise(r=>{const a=E.frame;const f=()=>E.frame>=a+n?r(1):setTimeout(f,60);f()});
window.UPL=()=>new Promise(r=>{const t0=performance.now();const f=()=>APP.state==='play'?r(1):performance.now()-t0>200000?r('no '+APP.state):setTimeout(f,200);f()});
/** the sharp picture: full scale, let the clouds settle for some frames */
window.HQ=async(s=1.6,n=5)=>{APP.hud.toasts.replaceChildren();E.fixedScale=s;E.resize();__settle();E.clouds.fresh=true;const f=G.frame.bind(G);await FR(n);};
window.LQ=()=>{E.fixedScale=.5;E.resize()};
