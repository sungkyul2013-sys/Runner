import fs from 'fs'; const [,,src,dst]=process.argv;
for (const f of fs.readdirSync(src).filter(f=>/\.(exr|hdr)\.js$/.test(f))) {
  const m=fs.readFileSync(`${src}/${f}`,'utf8').match(/base64,([A-Za-z0-9+/=]+)/); if(m) fs.writeFileSync(`${dst}/${f.replace(/\.js$/,'')}`,Buffer.from(m[1],'base64')); }
