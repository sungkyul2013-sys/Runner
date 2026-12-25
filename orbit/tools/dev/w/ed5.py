def edit(p, pairs):
    s=open(p).read()
    for a,b,*n in pairs:
        n=n[0] if n else 1
        assert s.count(a)==n,(p,s.count(a),a[:110])
        s=s.replace(a,b)
    open(p,'w').write(s)
edit('world/citymat.ts',[("float wv = .5+.5*cos(al*1.256637);","float wv = .5-.5*cos(al*1.256637);")])
edit('core/glsl.ts',[
 ("+.16*max(n.y+.25,0.)*cos(al*1.256637));","-.16*max(n.y+.25,0.)*cos(al*1.256637));"),
])
edit('core/shared.ts',[
 ("  uCamW: { value: new THREE.Vector3() },","  /** the tunnel around the player's machine, see cvEnv: direction and offsets; along, half width, height, strength */ uCv: { value: new THREE.Vector4(1, 0, 0, 0) }, uCw: { value: new THREE.Vector4(0, 5, 5, 0) },\n  uCamW: { value: new THREE.Vector3() },"),
])
edit('core/glsl.ts',[
 ("uniform vec4 uCv, uCw;\n","uniform vec4 uCv, uCw; float gCv = 0.;\n"),
 ("if (uCw.w > 0.) { amb = mix(amb, cvAmb(s.n,p), uCw.w); envc = mix(envc, cvEnv(r,s.rough,p), uCw.w); }","if (gCv > 0.) { amb = mix(amb, cvAmb(s.n,p), gCv); envc = mix(envc, cvEnv(r,s.rough,p), gCv); }"),
 ("  sh *= 1.-uCw.w;\n","  sh *= 1.-gCv;\n"),
])
edit('veh/model.ts',[
 ("  if (near < 900.) e += lampsIn(vP, r, ro);\n","  if (near < 900.) e += lampsIn(vP, r, ro); if (gCv > 0.) { e = mix(e, cvEnv(r,ro,vP), gCv); sh *= 1.-gCv; }\n"),
 ("  float dist = length(vP); vec3 v = -vP/dist, N = facing(normalize(vN),v), N0 = N; int k = int(vA.w+.5);","  gCv = uCw.w*step(.5,vH); float dist = length(vP); vec3 v = -vP/dist, N = facing(normalize(vN),v), N0 = N; int k = int(vA.w+.5);"),
 ("  float dist = length(vP); vec3 v = -vP/dist, N = facing(normalize(vN),v); vec3 al = vA.rgb*vK.rgb;","  gCv = uCw.w*step(.5,vH); float dist = length(vP); vec3 v = -vP/dist, N = facing(normalize(vN),v); vec3 al = vA.rgb*vK.rgb;"),
 ("vec3 dif = al*(ambientCube(vec3(0.,1.,0.))*.45+uSunE*transmittance(uCamAlt*.001,uSunDir.y)*max(dot(N,uSunDir),0.)*sh*.12);","vec3 dif = al*(mix(ambientCube(vec3(0.,1.,0.)), cvAmb(vec3(0.,1.,0.),vP), gCv)*.45+uSunE*transmittance(uCamAlt*.001,uSunDir.y)*max(dot(N,uSunDir),0.)*sh*(1.-gCv)*.12);"),
])
edit('veh/pit/cabin.ts',[
 ("const HEAD = LIT + ","const HEAD = '#define MACHINE\\n' + LIT + "),
 ("return envMap(r,ro)*smoothstep(.02,.42,up-.25*max(bk,0.)); }","return mix(envMap(r,ro), cvEnv(r,ro,vP), uCw.w)*smoothstep(.02,.42,up-.25*max(bk,0.)); }"),
 ("  float dist = length(vP); vec3 v = -vP/max(dist,1e-4), N = facing(normalize(vN),v); int k = int(vM.z+.5);","  gCv = uCw.w; float dist = length(vP); vec3 v = -vP/max(dist,1e-4), N = facing(normalize(vN),v); int k = int(vM.z+.5);"),
 ("s.emit += s.alb*ambientCube(uB[1].xyz)*","s.emit += s.alb*mix(ambientCube(uB[1].xyz), cvAmb(uB[1].xyz,vP), uCw.w)*"),
])
edit('game/game.ts',[
 ("this.film(c); this.cabin(c, dt);","this.film(c); this.cave(c); this.cabin(c, dt);"),
 ("  /** 0 none, 1 a real shutter of a sixtieth of a second */ blur = 1;","""  /** how deep the machine is in a tunnel, 0..1: light, reflections and echo follow it */ deep = 0;
  private cave(c: Ride | null) {
    const k = c && c.b.speed < 200 ? this.W.cave(c.b.px, c.b.pz, c.b.py + .4) : null; this.deep = k ? sstep(-1, 13, k.far) : 0; U.uCw.value.w = this.deep; if (!k) return;
    const a = (cam.x - c!.b.px) * k.dx + (cam.z - c!.b.pz) * k.dz, o = k.off - (cam.x - c!.b.px) * k.dz + (cam.z - c!.b.pz) * k.dx; U.uCv.value.set(k.dx, k.dz, o, k.y - cam.y); U.uCw.value.set((k.s + a) % 100, k.w, k.h, this.deep);
  }
  /** 0 none, 1 a real shutter of a sixtieth of a second */ blur = 1;"""),
])
