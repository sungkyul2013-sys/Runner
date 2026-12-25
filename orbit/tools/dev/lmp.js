// LMP(id, hour): a parked car whose lamps are set with LS({...}) (numbers are lamp ids: 1 head 2 tail 3 brake 4 left 5 right 6 rev 10 drl)
window.LMP=async(id,hour)=>{const G=window.G;await CARAT(id,-900,200,0,hour);const c=G.cur,L=c.v.lamp,s0=c.sync.bind(c);c.__o={};c.sync=(a,dt)=>{s0(a,dt);L.fill(0);for(const k in c.__o)L[k]=c.__o[k];};c.sync(1,0);return id};
window.LS=(o)=>{G.cur.__o=o;G.cur.sync(1,0);return JSON.stringify(o)};
window.HUDOFF=()=>{for(const q of document.querySelectorAll('.hud,.tc,.toast'))q.style.visibility='hidden';return 1};
