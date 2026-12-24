new Promise(r=>{const t0=performance.now();const f=()=>APP.state==='play'?r(['play',Math.round(performance.now()-t0)]):performance.now()-t0>40000?r(['no',APP.state]):setTimeout(f,100);f()})
