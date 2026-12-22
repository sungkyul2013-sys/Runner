// 90 BPM at 24 fps => one beat = 16 frames. Every cut sits on a beat.
export const FPS=24, BEAT=16;
const S=[ // id, beats, incoming transition {pre,post frames, ...}
  ['s01_fire',5,null],
  ['s02_dna',4,{pre:9,post:7,mode:1,c:[.5,.5],zoom:[1,2.6,1,1],blurA:.5,blurB:.1,soft:.55,flash:.8,flashC:[1.0,.42,.12]}],
  ['s03_neuron',3,{pre:8,post:7,mode:2,zoom:[1,1.7,1.0,1.0],blurA:.35,blurB:.15}],
  ['s04_quantum',3,{pre:6,post:6,mode:1,zoom:[1,3.0,1,1],blurA:.8,blurB:.25,soft:.5,flash:1.2,flashC:[.55,.75,1.0]}],
  ['s05_chip',2,{pre:5,post:5,mode:2,zoom:[1,1.5,1,1],blurA:.5,blurB:.2,flash:.3,flashC:[1.,.75,.4]}],
  ['s06_ai',4,{pre:6,post:6,mode:1,zoom:[1,2.2,1,1],blurA:.7,blurB:.2,soft:.6,flash:.5,flashC:[1.,.7,.45]}],
  ['s07_city',3,{pre:7,post:6,mode:2,zoom:[1,2.4,1,1],blurA:.6,blurB:.3,flash:.6,flashC:[1.,.72,.45]}],
  ['s08_race',4,{pre:4,post:4,mode:1,zoom:[1,2.5,1,1],blurA:.9,blurB:.5,soft:.5}],
  ['s09_jet',4,{pre:5,post:6,mode:1,zoom:[1,2.6,1,1],blurA:.8,blurB:.3,soft:.6,flash:2.2,flashC:[1.,.80,.6]}],
  ['s10_orbit',3,{pre:8,post:8,mode:3,zoom:[1,1.6,1,1],blurA:.4,blurB:.1}],
  ['s11_war',5,{pre:5,post:5,mode:1,zoom:[1,2.0,1,1],blurA:.6,blurB:.3,soft:.6,flash:.6,flashC:[1.,.6,.35]}],
  ['s12_hole',3,{pre:4,post:14,mode:0,cool:2.2,zoom:[1,1.05,1,1],blurA:.1,blurB:0}],
  ['s13_dawn',5,{pre:10,post:10,mode:0,zoom:[1,1.12,1,1],blurA:.1,blurB:0}],
];
let f=0;export const SHOTS=S.map(([id,beats,tr])=>{const o={id,start:f,end:f+beats*BEAT,tr};f=o.end;return o;});
export const TOTAL=f;
export function at(frame){ // -> {a,b,p,tr}
  for(let i=0;i<SHOTS.length;i++){const s=SHOTS[i],n=SHOTS[i+1];
    if(s.tr&&frame>=s.start&&frame<s.start+s.tr.post){const p=(frame-s.start+s.tr.pre+.5)/(s.tr.pre+s.tr.post);return{a:SHOTS[i-1],b:s,p,tr:s.tr};}
    if(n&&frame>=n.start-n.tr.pre&&frame<n.start){const p=(frame-n.start+n.tr.pre+.5)/(n.tr.pre+n.tr.post);return{a:s,b:n,p,tr:n.tr};}
    if(frame>=s.start&&(frame<s.end||s===SHOTS[SHOTS.length-1]))return{a:s};}
}
