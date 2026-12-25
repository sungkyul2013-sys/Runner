// WHL(id): sits in a car on the apron; TRN(a): holds the steering at a (right positive) for 1.6 s and draws the seat view
window.WHL=async(id)=>{await CARAT(id,-900,200,0,15);G.paused=false;return id};
window.TRN=async(a)=>{const T=G.input.touch,c=G.cur;T.on=true;T.analog=true;T.thr=0;T.brk=0;G.input.mode='car';G.paused=false;for(let i=0;i<48;i++){T.on=T.analog=true;T.steer=a;G.tick(1/30);}await LOOK(0,-6,1,3);return [c.id,'rim',(c.rim*57.3).toFixed(0),'delta',(c.car.delta*57.3).toFixed(0)].join(' ')};
