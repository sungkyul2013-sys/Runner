// The gallery: a long hall of sleeping machines. Analytic planes with recessed bays, polished floor, haze; blurred by the real lens.
export const HALL=/*glsl*/`
  uniform float uWake,uLit;
  const vec3 HU=vec3(.6157,0.,.7880),HW=vec3(.7880,0.,-.6157);const float HL=40.,HF=-13.5,HC=33.,HP=16.,HE=620.;
  float rb(vec2 p,vec2 b,float r){vec2 q=abs(p)-b+r;return length(max(q,0.))+min(max(q.x,q.y),0.)-r;}
  float cap2(vec2 p,vec2 a,vec2 b,float r){vec2 d=b-a;return length(p-a-d*clamp(dot(p-a,d)/dot(d,d),0.,1.))-r;}
  float smn(float a,float b,float k){float h=max(k-abs(a-b),0.)/k;return min(a,b)-h*h*k*.25;}
  float body2(vec2 p){p.x=abs(p.x);float d=rb(p-vec2(0,16.2),vec2(.74,1.12),.70);d=smn(d,rb(p-vec2(0,14.7),vec2(.34,.6),.2),.5);d=min(d,smn(rb(p-vec2(0,12.4),vec2(1.72,1.75),1.0),rb(p-vec2(0,9.6),vec2(1.12,1.6),.7),1.2));d=min(d,cap2(p,vec2(2.15,13.4),vec2(2.55,10.6),.44));d=min(d,cap2(p,vec2(2.55,10.6),vec2(2.45,7.9),.34));d=min(d,cap2(p,vec2(.72,8.3),vec2(.78,4.5),.66));return min(d,cap2(p,vec2(.78,4.5),vec2(.80,.4),.46));}
  // one bay on the side wall. x: along the bay (-.5..+.5)*HP, y above floor, v: ray slope for depth parallax inside the niche
  vec3 bay(vec2 p,vec2 v,float id,float s,float sd,float dw){float a=h11(id*1.7+sd*31.);float on=a>.10?1.:.10;vec3 cool=mix(vec3(.55,.80,1.),vec3(.80,.92,1.),h11(id+4.));
    vec3 c=vec3(.0075,.0085,.011)*(.6+.8*fbm2(p*.35+id,3));float seam=smoothstep(.10,.03,abs(fract(p.y/4.2)-.5)*4.2);c*=1.-.6*seam;
    vec2 ed=vec2(5.7-abs(p.x),min(p.y-.5,22.-p.y));float in_=min(ed.x,ed.y);
    if(in_>0.){ // glowing back wall 7 units behind the glass, machine standing 4 behind
      vec2 b=p+v*7.;vec2 m=p+v*3.6;vec2 lim=vec2(5.7,22.);vec3 back;if(abs(b.x)<lim.x&&b.y<lim.y&&b.y>.5)back=cool*(.10+.85*exp(-pow((b.y-13.5)*.115,2.))*(.75+.25*cos(b.x*.42)))*(.9+.1*step(.06,abs(fract(b.y/3.)-.5)));else{back=cool*.16*(1.-.5*abs(m.x)/6.);back+=cool*.5*smoothstep(20.5,22.,m.y);}
      back*=on*uLit;float d=body2(m);float rim=smoothstep(.55,.0,d)*step(0.,d);float bd=smoothstep(.05,-.05,d);vec3 bc=vec3(.010,.012,.016)+cool*on*uLit*(.32*smoothstep(-.42,.0,d)+.030*smoothstep(6.,17.,m.y));
      c=mix(back,bc,bd);float w=smoothstep(0.,1.,(uWake-s)/26.);float fl=w*(1.-.6*step(.0,uWake-s)*exp(-max(uWake-s,0.)*.05)*step(.5,fract(uTime*17.+a*7.)));
      c+=vec3(1.,.40,.12)*fl*(9.*exp(-dot(m-vec2(0,12.7),m-vec2(0,12.7))*9.)+.30*exp(-dot(m-vec2(0,12.7),m-vec2(0,12.7))*.35)+2.2*bd*smoothstep(.20,.05,abs(m.y-16.35))*smoothstep(.55,.35,abs(m.x)));
      float gl=smoothstep(.0,.25,in_);c=mix(vec3(.03,.034,.04),c,gl);c+=cool*.05*uLit*pow(max(0.,1.-abs(fract((p.x+p.y*.45)*.09+a)-.5)*7.),2.);}
    float pil=abs(abs(p.x)-6.9),aw=.05+dw;c+=cool*uLit*(1.9*(.05/aw)*smoothstep(aw*1.6,aw*.4,pil)*smoothstep(1.,1.6,p.y)*smoothstep(25.,24.,p.y)+.035*exp(-pil*1.6));
    if(p.y>25.)c=mix(c,vec3(.010,.011,.014)*(.5+step(.5,fract(p.x*.35))),1.);
    float lb=h21(vec2(id,floor(p.y*1.4)));c+=mix(vec3(.25,.7,1.),vec3(1.,.5,.15),step(.8,lb))*1.6*step(.55,lb)*smoothstep(.11,.05,length(vec2(abs(p.x)-6.35,(fract(p.y*1.4)-.5)/1.4)))*(.4+.6*step(.4,fract(uTime*(.7+lb)+lb*9.)))*step(p.y,11.);return c;}
  vec3 hallS(vec3 ro,vec3 rd,out float T,out int k){float s0=dot(ro,HU),l0=dot(ro,HW),ds=dot(rd,HU),dl=dot(rd,HW);float tw=(sign(dl)*HL-l0)/(abs(dl)<1e-5?1e-5:dl),tf=(HF-ro.y)/(rd.y<-1e-5?rd.y:-1e-5),tc=(HC-ro.y)/(rd.y>1e-5?rd.y:1e-5),te=(ds>0.?HE-s0:-90.-s0)/(abs(ds)<1e-5?1e-5:ds);
    if(tf<0.)tf=1e9;if(tc<0.)tc=1e9;T=min(min(tw,te),min(tf,tc));k=T==tf?1:T==tw?0:T==tc?2:3;float s=s0+ds*T,l=l0+dl*T,y=ro.y+rd.y*T-HF;vec3 c=vec3(0);
    if(k==0){float id=floor(s/HP);vec2 p=vec2((fract(s/HP)-.5)*HP,y);c=bay(p,vec2(ds,rd.y)/max(abs(dl),.05),id,s,sign(dl),T*.0016*(1.+abs(ds)/max(abs(dl),.08)));}
    else if(k==2){float b=abs(fract(s/HP)-.5)*HP;c=vec3(.007,.008,.011)*(.4+.6*smoothstep(6.4,7.2,b));float a=abs(abs(l)-13.);c+=vec3(.72,.88,1.)*uLit*(5.5*smoothstep(.62,.45,a)*step(b,6.6)+.05*exp(-a*.35));float q=abs(abs(l)-27.);c+=vec3(.012,.014,.018)*step(q,1.6)*(.5+.5*cos(q*2.2));}
    else if(k==3&&ds>0.){float d=rb(vec2(l,y-15.),vec2(17.,15.),1.);c=vec3(.72,.88,1.)*uLit*(6.5*smoothstep(.5,-.5,d)+.5*exp(-max(d,0.)*.09));}
    float hz=1.-exp(-T*.0021);vec3 g=vec3(.62,.80,1.)*uLit*(.018+.75*exp(-pow(length(vec2(dl,rd.y*1.15))*3.1,2.))*step(0.,ds)+.10*exp(-length(vec2(dl,rd.y))*2.2)*step(0.,ds));return mix(c,g,hz);}
  vec3 hall(vec3 ro,vec3 rd){float T;int k;vec3 c=hallS(ro,rd,T,k);if(k==1){vec3 p=ro+rd*T;vec2 q=vec2(dot(p,HU),dot(p,HW));float n=fbm2(q*.16,4);vec2 j=vec2(h21(gl_FragCoord.xy+uSeed*91.),h21(gl_FragCoord.yx+uSeed*37.+5.))-.5;float ro_=.022+.05*n;vec3 r=normalize(vec3(rd.x+j.x*ro_,-rd.y+abs(j.y)*ro_*2.6,rd.z+j.y*ro_));float T2;int k2;vec3 e=hallS(p,r,T2,k2);
      float f=.045+.955*pow(1.-max(-rd.y,0.),5.);vec2 tl=abs(fract(q/8.)-.5)*8.;float jt=smoothstep(3.97,3.99,max(tl.x,tl.y));c=vec3(.010,.0115,.014)*(.6+.8*n)*(1.+uLit*exp(-pow((abs(q.y)-36.)*.12,2.))*5.)+e*f*(1.-.6*n)*(1.-.8*jt)*1.15;float hz=1.-exp(-T*.0021);vec3 g=vec3(.62,.80,1.)*uLit*(.018+.75*exp(-pow(length(vec2(dot(rd,HW),rd.y*1.15))*3.1,2.))*step(0.,dot(rd,HU)));c=mix(c,g,hz);}
    return c;}
`;
