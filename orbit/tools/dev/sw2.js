window.__W=async(f,ms=14000)=>{const t=performance.now();while(!f()&&performance.now()-t<ms)await new Promise(r=>setTimeout(r,60));return f()};
/** press twice, wait for the curtain, then report */
window.__T=async(id,n=2)=>{const a=[];for(let i=0;i<n;i++)a.push(APP.beside(id));await Promise.all(a.map(p=>p.catch(e=>String(e))));await __W(()=>APP.state==='play');TK(.5);return __S()};
