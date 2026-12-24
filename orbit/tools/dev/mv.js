// MV({p,r,thr,gear,flap,sb}) : puts the controls somewhere and redraws the cockpit
window.MV=async(o={},x=0,y=0,z=1)=>{const r=G.cur,p=r.p;if(o.p!=null)p.stick.p=o.p;if(o.r!=null)p.stick.r=o.r;if(o.thr!=null){r.lev=o.thr;p.thr=o.thr;for(const e of p.e)e.n=.2+o.thr*.8;}if(o.gear!=null){p.gearDn=!!o.gear;p.gear=o.gear?1:0;}if(o.flap!=null)p.flapI=o.flap;if(o.sb!=null)p.sb=o.sb;return LOOK(x,y,z)};
