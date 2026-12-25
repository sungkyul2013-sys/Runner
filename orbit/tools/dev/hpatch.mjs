// changes material colours in a finished pack without moving a byte: node hpatch.mjs FILE '[["8","0.2,0.004,0.18","0.075,0.017,0.064"],…]'
import fs from 'fs'; const [,,f,j]=process.argv; const b=Buffer.from(JSON.parse(fs.readFileSync(f,'utf8')),'base64'); let s=b.toString('latin1'); let n=0;
for (const [k,a,c] of JSON.parse(j)) { const A=`{"k":${k},"c":[${a}]`; let i; while((i=s.indexOf(A,0))>=0 && i<20000){ let C=`{"k":${k},"c":[${c}`; const L=A.length; C=C+' '.repeat(L-C.length-1)+']'; JSON.parse(C+'}'); if (C.length!==L) throw new Error('longer '+C); s=s.slice(0,i)+C+s.slice(i+L); n++; } }
fs.writeFileSync(f, JSON.stringify(Buffer.from(s,'latin1').toString('base64'))); console.log(n,'materials');
