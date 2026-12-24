// SHOT(id, x, z, yaw, hour, view, az, el, dist, fov): a car standing in the street, looked at from any side; az 0 = from behind
window.CARAT=async(id,x,z,yaw,hour,col)=>{const G=window.G;window.__idle=1;G.e.time=hour;const o=G.cur,r=await G.car(id,x,z,yaw);if(o){G.V.free(o.v);const i=G.rides.indexOf(o);if(i>=0)G.rides.splice(i,1);}G.take(r);if(col){r.v.col[0]=col[0];if(col[1]!=null)r.v.finish=col[1];}
 await window.__settle(); for(let i=0;i<120;i++)G.step(1); G.paused=true;return id+' '+r.b.py.toFixed(2)};
window.EYE=async(az,el,dist,fov=38,up=.6,n=4)=>{const G=window.G,R=G.rig,b=G.cur.b,v=G.cur.v,f=Math.atan2(-b.R[2],b.R[8]),a=-(f+az*Math.PI/180);if(!R.__f)R.__f=R.follow;R.follow=()=>{v.inside=false;v.hero=true;R.cut();R.orbit(b.px,b.py+up,b.pz,a,el*Math.PI/180,dist,fov,1);};for(let i=0;i<n;i++){G.frame(i<2?.3:.02);await new Promise(r=>setTimeout(r,0));}return [az,el]};
window.EYEOFF=()=>{const R=window.G.rig;if(R.__f){R.follow=R.__f;R.__f=null;}return 1};
