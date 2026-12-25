/* the way down and up as single pictures: the show is moved by hand, step by step */
window.TRP=async(cat,n,dt)=>{const L=[];APP.choose(SET&&cat==='road'?'ghost':'f22');return 1};
window.SHW=()=>{const s=APP.show,m=s.mv;return JSON.stringify({sc:s.scene,k:m&&m.k,t:m&&+m.t.toFixed(2),lit:m&&m.lit,busy:s.busy,cam:[+cam.x.toFixed(0),+cam.y.toFixed(1),+cam.z.toFixed(0)],rdy:E.terrain.ready,pend:E.city.pending,v:s.veil.style.opacity})};
/* freeze the clock between pictures */
window.STEP=async(ms)=>{const t0=performance.now();while(performance.now()-t0<ms)await new Promise(r=>setTimeout(r,16));return SHW()};
