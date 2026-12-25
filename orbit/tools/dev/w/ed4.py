def edit(p, pairs):
    s=open(p).read()
    for a,b,*n in pairs:
        n=n[0] if n else 1
        assert s.count(a)==n,(p,s.count(a),a[:110])
        s=s.replace(a,b)
    open(p,'w').write(s)
edit('world/sunk.ts',[("base(sg * X, Y, sg * X, -sg * gx / m, 206); } base(0, h, 0, 0, 206); }","base(sg * X, Y, sg * cx * 10, -sg * gx / m, 206); } base(0, h, 0, 0, 206); }"),
 ("(across, slope of its normal, along, way to the mouth)","(across in tenths of its half width, slope of its normal, along, way to the mouth)")])
edit('world/citymat.ts',[
 ("  } else if (kind > 202.5) { // the verge:","  } else if (kind > 202.5 && kind < 203.5) { // the verge:"),
 ("  } else { // kerbs, barriers and the steel underneath elevated roads","""  } else if (kind > 203.5) { // concrete that holds the land back, and the lining of tunnels
    vec4 a = texture(uDet,vec3(vec2(vA.z,kind<205.5?vA.x:vA.y)*.3,8.)), n4 = texture(uDet,vec3(vec2(vA.z,kind<205.5?vA.x:vA.y)*.3,20.)); vec2 q = (n4.xy*2.-1.)*near*.5; float fz = fwidth(vA.z)+.01; s.rough = .86; vec3 con = vec3(.37,.365,.35)*mix(vec3(1.),a.rgb*2.,.8);
    if (kind < 204.5) { float h = vA.x, H = vA.y, dn_ = H-h, jt = saturate((abs(fract(vA.z/4.)-.5)*4.-.022)/fz+.5), lf = saturate((abs(fract(h/1.5+.5)-.5)*1.5-.012)/(fwidth(h)+.006)+.5), run_ = vnoise(vec2(vA.z*2.3,3.))*vnoise(vec2(vA.z*.37,h*.35+7.)), hole = near*smoothstep(.035,.02,length(vec2(abs(fract(vA.z/2.)-.5)*2.-.45, abs(fract(h/1.5)-.5)*1.5-.35)));
      s.alb = con*(1.-.62*run_*exp(-max(dn_,0.)*.45))*mix(.62,1.,smoothstep(0.,.9,h+vnoise(vec2(vA.z*1.3,1.))*.6))*mix(mix(1.,.5,smoothstep(.8,.05,fz)),1.,jt)*mix(1.,.8+.2*lf,near)*(1.-.6*hole); if (dn_ < 0.) s.alb = con*1.12*(.8+.3*vnoise(vec2(vA.z*1.1,h*4.))); }
    else if (kind < 205.5) s.alb = con*.82*(.7+.4*vnoise(vec2(vA.z*.7,vA.x*5.)))*mix(.7,1.,saturate((abs(fract(vA.z*.5)-.5)*2.-.012)/fz+.5));
    else if (kind < 207.5 && kind > 206.5) { float r = vA.x, h = vA.y, up_ = vA.w, run_ = vnoise(vec2(vA.z*2.1,3.))*vnoise(vec2(vA.z*.4,5.)); s.alb = con*(1.-.5*run_*exp(-max(up_,0.)*.4)); float gx = abs(fract(vA.z/1.2)-.5)*1.2, gy = abs(fract(h/.6)-.5)*.6; s.alb *= mix(1.,.72+.28*saturate((min(gx,gy)-.008)/(fwidth(h)+.01)+.5),near);
      if (r < .52) { s.alb = vec3(.5,.49,.46)*(.85+.25*vnoise(vec2(vA.z*3.,h*3.))); if (h < 2.3 && r > .06) { float w_ = fwidth(h+r)*1.2+.01, st = saturate((abs(fract((h+r)*.95)-.5)-.25)/w_+.5); s.alb = mix(vec3(.02), vec3(.62,.42,.02), st)*(.75+.35*vnoise(vec2(vA.z*5.,h*5.))); s.rough = .5; } } if (up_ < .12) s.alb = con*1.1; }
#ifdef TUNNEL
    else if (kind < 206.5) { s.alb = vec3(.36,.355,.34)*mix(vec3(1.),a.rgb*2.,.4)*(.72+.35*vnoise(vec2(vA.z*.21,vA.x*.6)))*mix(1.,.6,saturate((.03-abs(fract(vA.z/10.)-.5)*10.)/fz+.5)); }
    else { float h = vA.x; vec2 g = vec2(abs(fract(vA.z/1.2)-.5)*1.2, abs(fract((h-.18)/.6)-.5)*.6); float jn = saturate((min(.6-g.x,.3-g.y)-.004)/(fwidth(h)+.004)+.5); s.alb = mix(vec3(.35),vec3(.66,.67,.64)*(.94+.1*hash12(floor(vec2(vA.z/1.2,(h-.18)/.6)))),mix(1.,jn,near)); s.rough = .3; if (h < .78) { s.alb = vec3(.13,.14,.15); } else if (h < .9) s.alb = vec3(.04,.16,.3); s.alb *= mix(.55,1.,smoothstep(.2,1.9,h+vnoise(vec2(vA.z*.6,2.))*1.1)); }
#endif
    if (kind < 205.5 || kind > 206.5) s.n = normalize(N+cross(N,vec3(0.,1.,0.))*q.x+vec3(0.,q.y,0.));
  } else { // kerbs, barriers and the steel underneath elevated roads"""),
 ("  o = vec4(applyAP(shade(s, vP, v, sunShadow(vP,N)), vR), encD(vR));\n}`;","""#ifdef TUNNEL
  { // two rows of lamps under the vault, and daylight that comes in through the mouth
    bool rd = kind < 200., wl = kind > 207.5, vt = kind > 205.5 && !wl; float al = vA.z, day = rd ? (vA.y-1.)*.125 : exp(-vA.w/13.), c1 = wl ? vA.x : vt ? vA.x : t_(vA.x); vec3 Tn = dFdx(vP)*dFdy(c1)-dFdy(vP)*dFdx(c1); if (dFdx(al)*dFdy(c1)-dFdy(al)*dFdx(c1) < 0.) Tn = -Tn; Tn = normalize(Tn+1e-7); vec3 R = vec3(-Tn.z,0.,Tn.x);
    if (wl || vt) { vec3 n1 = normalize(R*vA.y-vec3(0.,sqrt(max(0.,1.-vA.y*vA.y)),0.)); if (dot(n1,v) > -.2) s.n = n1; }
    float wv = .5+.5*cos(al*1.256637); vec3 Lc = vec3(1.,.95,.87)*.8, E = Lc*(rd ? .8+.3*wv : wl ? .62+.5*wv*smoothstep(.4,2.6,vA.x) : vt ? .42 : .7); E += day*mix(vec3(2.1,2.25,2.5), vec3(.05,.05,.06), uNight)*(rd ? 1. : .75);
    vec3 col = s.alb*E*s.ao+s.emit, r = reflect(-v,s.n);
    if (vt) { float x = abs(abs(vA.x)-7.2), z_ = abs(fract(al*.2)-.5)*5., wx = fwidth(vA.x)+.02, wz = fwidth(al)+.02, k = saturate((.24-x)/wx+.5)*saturate((.72-z_)/wz+.5), hs = saturate((.4-x)/wx+.5)*saturate((.86-z_)/wz+.5); col = mix(col, vec3(.05), hs*(1.-k)); col = mix(col, vec3(1.,.95,.87)*9., k); }
    if (rd && r.y > .01) { float w_ = 5./r.y, x = abs(vA.x+dot(r,R)*w_)-half_t(c, one, link)*.8, z_ = abs(fract((al+dot(r,Tn)*w_)*.2)-.5)*5., b = .22+w_*.045; float k = smoothstep(b,b*.2,abs(x))*mix(.3, smoothstep(.7+b,.7-min(b,.6),z_), exp(-w_*.03)); col += vec3(1.,.95,.87)*k*2.6*(.03+.75*p5(1.-max(dot(N,v),0.)))*saturate(1.2-w_*.012); }
    if (wl) { float z_ = abs(fract(vA.z/50.)-.5)*50., gx = abs(z_-.0), gy = abs(vA.x-2.15); if (gx < .55 && gy < .16) col = mix(vec3(.0,.42,.12)*1.6, vec3(1.3), step(abs(gx-.26),.07)*step(gy,.09)); float f_ = .04+.6*p5(1.-max(dot(s.n,v),0.)); col += vec3(1.,.95,.87)*f_*.7; }
    o = vec4(applyAP(col, vR), encD(vR)); return;
  }
#endif
  o = vec4(applyAP(shade(s, vP, v, sunShadow(vP,N)), vR), encD(vR));
}`;"""),
 ("float arrow(vec2 p){","float t_(float x){ return x; }\nfloat half_t(int c, bool one, bool link){ float nl = one ? LO[c] : LT[c], lw = LW[c]; if (link && c <= 4) { nl = one ? 1. : 2.; lw = 3.5; } return nl*lw*.5+1.2; }\nfloat arrow(vec2 p){"),
])
edit('core/glsl.ts',[
 ("/** full opaque shading: sun + sky. v towards the camera, p camera-relative */\n","""#ifdef MACHINE
/** The player's machine inside a tunnel. uCv: direction of the road, way of the eye off its middle line, height of the road; uCw: where along it the eye is, half width, height of the vault, how dark it is outside the lamps' reach */
uniform vec4 uCv, uCw;
vec3 cvAmb(vec3 n, vec3 p){ float al = dot(p.xz,uCv.xy)+uCw.x; return vec3(1.,.95,.87)*(.5+.26*n.y+.16*max(n.y+.25,0.)*cos(al*1.256637)); }
vec3 cvEnv(vec3 r, float ro, vec3 p){
  vec2 R = vec2(-uCv.y,uCv.x); float la = dot(p.xz,R)+uCv.z, lr = dot(r.xz,R), al = dot(p.xz,uCv.xy)+uCw.x, ar = dot(r.xz,uCv.xy), y = p.y-uCv.w, W = uCw.y, H = uCw.z*.93;
  float tc = r.y > 1e-3 ? max(H-y,.1)/r.y : r.y < -1e-3 ? max(y,0.)/-r.y : 1e3, tw = abs(lr) > 1e-3 ? max(((lr>0.?W:-W)-la)/lr,0.) : 1e3, t = min(min(tc,tw),80.);
  if (tc < tw) { if (r.y < 0.) return vec3(.055); float x = abs(la+lr*t)-.72*W, z = abs(fract((al+ar*t)*.2)-.5)*5., b = .03+ro*ro*t*.8+t*.004; float k = smoothstep(.17+b,max(.17-b,0.),abs(x))*mix(smoothstep(.72+b,max(.72-b,0.),z), .29, smoothstep(.8,2.4,b))*.17/(.17+b*.55); return vec3(.13)+vec3(1.,.95,.87)*9.*k*smoothstep(80.,45.,t); }
  float h = y+r.y*t; return h < uCw.z*.5 ? vec3(.40,.40,.385)*mix(.5,1.,smoothstep(.1,1.6,h)) : vec3(.15); }
#endif
/** full opaque shading: sun + sky. v towards the camera, p camera-relative */
"""),
 ("envc = mix(envc, gRefl.rgb, gRefl.a);","envc = mix(envc, gRefl.rgb, gRefl.a);\n#ifdef MACHINE\n  if (uCw.w > 0.) { amb = mix(amb, cvAmb(s.n,p), uCw.w); envc = mix(envc, cvEnv(r,s.rough,p), uCw.w); }\n#endif\n"),
 ("vec2 m = sunMask(p); float sh = shadow*m.x*m.y;","vec2 m = sunMask(p); float sh = shadow*m.x*m.y;\n#ifdef MACHINE\n  sh *= 1.-uCw.w;\n#endif\n"),
])
