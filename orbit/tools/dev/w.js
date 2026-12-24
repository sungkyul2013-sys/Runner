window.UP=()=>new Promise(r=>{const t0=performance.now();const f=()=>APP.state==='play'?r(1):performance.now()-t0>45000?r('no '+APP.state):setTimeout(f,100);f()});
window.TK=(s,f)=>{for(let i=0;i<30*s;i++){if(f&&f(i/30)===false)break;G.tick(1/30)}};
window.LOW=(q)=>{E.fixedScale=q};

window.PR = (sel, fx = .5, fy = .5) => { const e = document.querySelector(sel); if (!e) return 'no ' + sel; const r = e.getBoundingClientRect(); e.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerId: 77 + (window.__pn = (window.__pn || 0) + 1), clientX: r.left + r.width * fx, clientY: r.top + r.height * fy, pointerType: 'touch' })); return 1; };
/** put on a set of designs: STY('rim','race','dial') */
window.STY=(d,p,g,x)=>{const s=SETS();if(d)s.dirs=d;if(p)s.pedals=p;if(g)s.dash=g;Object.assign(s,x||{});APP.relay();TK(.1)};
window.REL=()=>{for(const e of document.querySelectorAll('.tc .down')){e.dispatchEvent(new PointerEvent('pointerup',{bubbles:true,pointerId:77+window.__pn}))}};

window.SETS=()=>window.SET;
/** press the controls: steering at x, accelerator depth, brake depth */
window.DO=(x,g,b)=>{if(x!==undefined){PR('.sld',.5+x*.42);}if(g){PR('.gas',.5,1-g);}if(b){PR('.brk',.5,1-b);}};
