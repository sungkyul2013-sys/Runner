def edit(p, pairs):
    s=open(p).read()
    for a,b,*n in pairs:
        n=n[0] if n else 1
        assert s.count(a)==n,(p,s.count(a),a[:110])
        s=s.replace(a,b)
    open(p,'w').write(s)
edit('world/city.ts',[("const cl = fl & 7, f = (fl >> 5) & 3, e: REdge = { id: M[i], c: cl,","const cc = fl & 7, f = (fl >> 5) & 3, e: REdge = { id: M[i], c: cc,"),("walk: fl & 128 ? WALK[cl] : 0,","walk: fl & 128 ? WALK[cc] : 0,")])
import re
s=open('world/terrain.ts').read()
m=re.search(r"interface Carver \{[^\n]*",s); print(m.group(0)[:300])
def r(a,b,n=1):
    global s
    assert s.count(a)==n,(s.count(a),a[:110]); s=s.replace(a,b)
r("out vec3 vP; out vec3 vR; out float vM; out float vD; flat out int vG;\n","out vec3 vP; out vec3 vR; out float vM; out float vD; flat out int vG;\n#ifdef CUT\nuniform highp sampler2DArray uCut; out float vC;\n#endif\n")
r("  vP = vec3(rel.x, h.x-uCamAlt, rel.y); vD = h.y;","#ifdef CUT\n  vC = g < 2 ? texelFetch(uCut, ivec3(c & 255, g), 0).r : 9.;\n#endif\n  vP = vec3(rel.x, h.x-uCamAlt, rel.y); vD = h.y;")
i=s.index("const FRAG = LIT"); j=s.index("void main(){",i); s=s[:j]+"#ifdef CUT\nin float vC;\n#endif\n"+"void main(){\n#ifdef CUT\n  if (vC < 0.) discard; // the land ends at the wall of an open cut\n#endif\n"+s[j+len("void main(){"):]
r("mesh: THREE.Mesh; mat: THREE.ShaderMaterial; geo: THREE.InstancedBufferGeometry;","mesh: THREE.Mesh; mat: THREE.ShaderMaterial; geo: THREE.InstancedBufferGeometry; /** the pieces with an open cut in them are drawn with a shader that can leave parts out */ private cTex: TexArray; private geoC: THREE.InstancedBufferGeometry; private blkC = new Float32Array(160 * 4); private aBlkC: THREE.InstancedBufferAttribute; private meshC: THREE.Mesh; private cutB = [new Uint8Array(256), new Uint8Array(256)]; private cu = new Float32Array(N * N);")
r("this.nTex = new TexArray(r, W, W, G, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE);","this.nTex = new TexArray(r, W, W, G, gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE); this.cTex = new TexArray(r, W, W, 2, gl.R16F, gl.RED, gl.FLOAT, 1, false);")
r("this.geo.setAttribute('aBlk', this.aBlk); this.grid();","this.geo.setAttribute('aBlk', this.aBlk); this.grid(); this.geoC = new THREE.InstancedBufferGeometry(); this.aBlkC = new THREE.InstancedBufferAttribute(this.blkC, 4); this.aBlkC.setUsage(THREE.DynamicDrawUsage); this.geoC.setAttribute('aBlk', this.aBlkC); this.geoC.setAttribute('position', this.geo.getAttribute('position')); this.geoC.setIndex(this.geo.getIndex());")
r("this.mesh = new THREE.Mesh(this.geo, this.mat); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false;","this.mesh = new THREE.Mesh(this.geo, this.mat); this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.meshC = new THREE.Mesh(this.geoC, new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, defines: { CUT: 1 }, vertexShader: VERT, fragmentShader: FRAG, uniforms: this.u, side: THREE.FrontSide })); this.meshC.frustumCulled = false; this.meshC.matrixAutoUpdate = false; this.meshC.visible = false; this.mesh.add(this.meshC);")
r("uNrm: { value: this.nTex.tex },","uNrm: { value: this.nTex.tex }, uCut: { value: this.cTex.tex },")
r("  private place(g: number, i: number, j: number, h: Float32Array | null, d: TileData | null, w?: Float32Array) {","""  /** the open cuts of one tile: which quarters hold any, and the distances for the shader */
  private cutOut(g: number, i: number, j: number, c: Float32Array | null) {
    if (g > 1) return; const F = this.cutB[g], q = N / 16, bx = (i & 3) * q, bz = (j & 3) * q; let any = false; for (let z = 0; z < q; z++) for (let x = 0; x < q; x++) { let on = 0; if (c) for (let v = z * 16; v <= Math.min(N - 1, z * 16 + 16) && !on; v++) for (let u = x * 16; u <= Math.min(N - 1, x * 16 + 16); u++) if (c[v * N + u] < 0) { on = 1; break; } F[(bz + z) * 16 + bx + x] = on; if (on) any = true; } if (any) this.cTex.put((i & 3) * N, (j & 3) * N, g, N, N, c!);
  }
  private place(g: number, i: number, j: number, h: Float32Array | null, d: TileData | null, w?: Float32Array) {""")
r("this.carver?.carve(x0, z0, s, N, out);","this.carver?.carve(x0, z0, s, N, out, g < 2 ? this.cu.fill(9) : null);")
r("this.place(g, i, j, this.synth(g, i, j), null, this.sw);","this.place(g, i, j, this.synth(g, i, j), null, this.sw); this.cutOut(g, i, j, this.cu);")
r("    this.store2(g, i, j, h, w);\n    if (g >= D0) {","    this.store2(g, i, j, h, w); this.cutOut(g, i, j, null);\n    if (g >= D0) {")
r("    let n = 0; const M = new THREE.Matrix4()","    let n = 0, nc = 0; const oc = this.blkC, M = new THREE.Matrix4()")
r("      if (!tier.terrainHalf) { out[n * 4] = cx;","      if (g < 2) { const F = this.cutB[g], a = (cx >> 4) & 15, b = (cz >> 4) & 15; if (F[b * 16 + a] | F[b * 16 + a + 1] | F[(b + 1) * 16 + a] | F[(b + 1) * 16 + a + 1]) { const k = tier.terrainHalf ? 4 : 1; for (let q = 0; q < k; q++) { if (k > 1 && !F[(b + (q >> 1)) * 16 + a + (q & 1)]) { out[n * 4] = cx + (q & 1) * 16; out[n * 4 + 1] = cz + (q >> 1) * 16; out[n * 4 + 2] = g; out[n * 4 + 3] = 1; n++; } else if (nc < 160) { oc[nc * 4] = cx + (q & 1) * 16; oc[nc * 4 + 1] = cz + (q >> 1) * 16; oc[nc * 4 + 2] = g; oc[nc * 4 + 3] = 1; nc++; } } return; } }\n      if (!tier.terrainHalf) { out[n * 4] = cx;")
r("this.geo.instanceCount = n; this.aBlk.needsUpdate = true; this.aBlk.clearUpdateRanges(); this.aBlk.addUpdateRange(0, n * 4);","this.geo.instanceCount = n; this.aBlk.needsUpdate = true; this.aBlk.clearUpdateRanges(); this.aBlk.addUpdateRange(0, n * 4); this.meshC.visible = nc > 0; if (nc) { this.geoC.instanceCount = nc; this.aBlkC.needsUpdate = true; this.aBlkC.clearUpdateRanges(); this.aBlkC.addUpdateRange(0, nc * 4); }")
open('world/terrain.ts','w').write(s)
