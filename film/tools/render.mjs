// Offline renderer. node tools/render.mjs --frames 0-767 [--w 1920] [--spp 1] [--out dir] [--only s01_fire --t 1.2,2.0]
import http from 'node:http';import fs from 'node:fs';import path from 'node:path';import {createRequire} from 'node:module';
const require=createRequire(import.meta.url);const {chromium}=require('playwright');
const A=Object.fromEntries(process.argv.slice(2).join(' ').split('--').filter(Boolean).map(s=>{const [k,...v]=s.trim().split(' ');return[k,v.join(' ')||true];}));
const root=path.resolve(import.meta.dirname,'..');const out=path.resolve(A.out||path.join(root,'out'));fs.mkdirSync(out,{recursive:true});
const mime={'.html':'text/html','.js':'text/javascript','.png':'image/png','.jpg':'image/jpeg','.glb':'model/gltf-binary','.json':'application/json'};
const srv=http.createServer((q,s)=>{const u=decodeURIComponent(q.url.split('?')[0]);
  if(q.method==='POST'){const c=[];q.on('data',d=>c.push(d));q.on('end',()=>{const d=u.startsWith('/cache/')?path.join(root,'cache'):out;fs.mkdirSync(d,{recursive:true});const f=path.join(d,path.basename(u));fs.writeFileSync(f+'.tmp',Buffer.concat(c));fs.renameSync(f+'.tmp',f);s.end('ok');});return;}
  const f=path.join(root,u);if(!f.startsWith(root)||!fs.existsSync(f)||fs.statSync(f).isDirectory()){s.writeHead(404);return s.end();}
  s.writeHead(200,{'content-type':mime[path.extname(f)]||'application/octet-stream','cache-control':'no-store'});fs.createReadStream(f).pipe(s);});
await new Promise(r=>srv.listen(0,r));const port=srv.address().port;
const b=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--disable-gpu-watchdog','--disable-dev-shm-usage','--js-flags=--max-old-space-size=6000']});
const p=await b.newPage({viewport:{width:800,height:400}});p.setDefaultTimeout(0);
let bad=0;p.on('console',m=>{const t=m.text();if(m.type()==='error'||/THREE\.|LOG/.test(t)){bad++;if(bad<4&&!/404/.test(t))console.log('  [page]',(t.match(/ERROR:[^\n]*/g)||[t.slice(0,300)]).slice(0,4).join('\n    '));}});p.on('pageerror',e=>console.log('  [pageerror]',e.message));
await p.goto(`http://localhost:${port}/src/index.html?w=${A.w||1920}&q=${A.q||1}`);await p.waitForFunction(()=>window.film?.ready,null,{timeout:60000});
let jobs=[];const spp=+(A.spp||1);
if(A.t){for(const t of String(A.t).split(',')){const f=await p.evaluate(([i,t])=>film.shot(i,+t),[A.only,t]);jobs.push([f,`${A.tag||A.only}_${t}.png`]);}}
else for(const r of String(A.frames||'0').split(',')){const [a,z,st]=r.split(/[-:]/).map(Number);for(let f=a;f<=(z??a);f+=st||1)jobs.push([f,`f${String(f).padStart(4,'0')}.png`]);}
if(A.resume)jobs=jobs.filter(j=>!fs.existsSync(path.join(out,j[1])));
if(A.shard){const [i,n]=A.shard.split('/').map(Number);jobs=jobs.filter((_,k)=>k%n===i);}
const T=Date.now();let k=0;
// several workers may share one list: a frame is claimed with a lock file, stale after 20 minutes
const claim=n=>{if(!A.resume)return true;const f=path.join(out,n),l=path.join(out,'.'+n+'.lock');if(fs.existsSync(f))return false;try{if(Date.now()-fs.statSync(l).mtimeMs>12e5)fs.unlinkSync(l);}catch{}try{fs.closeSync(fs.openSync(l,'wx'));return true;}catch{return false;}};
for(const [f,name] of jobs){if(!claim(name))continue;try{const ms=await p.evaluate(([f,o,n])=>film.save(f,o,n),[f,{spp,only:A.only===true?null:A.only||null},name]);k++;if(A.resume)fs.rmSync(path.join(out,'.'+name+'.lock'),{force:true});console.log(name,ms+'ms',A.verbose?'':'');}
  catch(e){console.log('FAIL',name,e.message.slice(0,1500));if(/closed|crash/i.test(e.message))process.exit(2);}}
console.log('done',k,'frames',((Date.now()-T)/1000).toFixed(1)+'s');await b.close();srv.close();process.exit(0);
