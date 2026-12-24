import * as THREE from 'three';
/** raw GL texture arrays we can stream into, wrapped so three.js can bind them */
export class TexArray {
  tex: THREE.DataArrayTexture; gl: WebGL2RenderingContext; id: WebGLTexture; private fb: [WebGLFramebuffer, WebGLFramebuffer] | null = null;
  constructor(private r: THREE.WebGLRenderer, public w: number, public h: number, public d: number, public ifmt: number, public fmt: number, public type: number, public levels = 1, filter = true, aniso = 1) {
    const gl = (this.gl = r.getContext() as WebGL2RenderingContext); this.id = gl.createTexture()!;
    this.tex = new THREE.DataArrayTexture(null as any, w, h, d); this.tex.version = 0;
    const p = r.properties.get(this.tex) as any; p.__webglTexture = this.id; p.__webglInit = true;
    this.bind(); gl.texStorage3D(gl.TEXTURE_2D_ARRAY, levels, ifmt, w, h, d); const T = gl.TEXTURE_2D_ARRAY;
    gl.texParameteri(T, gl.TEXTURE_WRAP_S, gl.REPEAT); gl.texParameteri(T, gl.TEXTURE_WRAP_T, gl.REPEAT);
    gl.texParameteri(T, gl.TEXTURE_MAG_FILTER, filter ? gl.LINEAR : gl.NEAREST); gl.texParameteri(T, gl.TEXTURE_MIN_FILTER, levels > 1 ? gl.LINEAR_MIPMAP_LINEAR : filter ? gl.LINEAR : gl.NEAREST);
    const ext = gl.getExtension('EXT_texture_filter_anisotropic'); if (ext && aniso > 1) gl.texParameterf(T, ext.TEXTURE_MAX_ANISOTROPY_EXT, Math.min(aniso, gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
  }
  bind() { this.r.state.activeTexture(this.gl.TEXTURE0); this.r.state.bindTexture(this.gl.TEXTURE_2D_ARRAY, this.id); }
  private store(align: number) { const gl = this.gl; gl.pixelStorei(gl.UNPACK_ALIGNMENT, align); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); }
  put(x: number, y: number, z: number, w: number, h: number, data: ArrayBufferView) { this.bind(); this.store(1); this.gl.texSubImage3D(this.gl.TEXTURE_2D_ARRAY, 0, x, y, z, w, h, 1, this.fmt, this.type, data); }
  putImage(x: number, y: number, z: number, img: TexImageSource, w: number, h: number) { this.bind(); this.store(4); this.gl.texSubImage3D(this.gl.TEXTURE_2D_ARRAY, 0, x, y, z, w, h, 1, this.fmt, this.type, img); }
  fill(z: number, rgba: [number, number, number, number], lv = -1) { // clear a layer by rendering into it
    const gl = this.gl; for (let l = lv < 0 ? 0 : lv; l < (lv < 0 ? this.levels : lv + 1); l++) { const f = gl.createFramebuffer(); gl.bindFramebuffer(gl.FRAMEBUFFER, f); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, this.id, l, z); gl.disable(gl.SCISSOR_TEST); gl.clearColor(...rgba); gl.clear(gl.COLOR_BUFFER_BIT); gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.deleteFramebuffer(f); }
    this.r.state.reset();
  }
  /** rebuild mips for a tile-aligned rectangle */
  mips(x: number, y: number, z: number, s: number, max = 99) {
    const gl = this.gl; if (!this.fb) this.fb = [gl.createFramebuffer()!, gl.createFramebuffer()!];
    gl.disable(gl.SCISSOR_TEST);
    for (let l = 1; l < Math.min(this.levels, max); l++) {
      const a = s >> (l - 1), b = s >> l; if (b < 1) break;
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.fb[0]); gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, this.id, l - 1, z);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.fb[1]); gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, this.id, l, z);
      const sx = x >> (l - 1), sy = y >> (l - 1), dx = x >> l, dy = y >> l; gl.blitFramebuffer(sx, sy, sx + a, sy + a, dx, dy, dx + b, dy + b, gl.COLOR_BUFFER_BIT, gl.LINEAR);
    }
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null); this.r.state.reset();
  }
  /** a square of one layer drawn larger or smaller into another */
  blit(z0: number, x0: number, y0: number, s0: number, z1: number, x1: number, y1: number, s1: number) {
    const gl = this.gl; if (!this.fb) this.fb = [gl.createFramebuffer()!, gl.createFramebuffer()!]; gl.disable(gl.SCISSOR_TEST);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, this.fb[0]); gl.framebufferTextureLayer(gl.READ_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, this.id, 0, z0); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, this.fb[1]); gl.framebufferTextureLayer(gl.DRAW_FRAMEBUFFER, gl.COLOR_ATTACHMENT0, this.id, 0, z1);
    gl.blitFramebuffer(x0, y0, x0 + s0, y0 + s0, x1, y1, x1 + s1, y1 + s1, gl.COLOR_BUFFER_BIT, gl.LINEAR); gl.bindFramebuffer(gl.READ_FRAMEBUFFER, null); gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, null); this.r.state.reset();
  }
  allMips() { this.bind(); this.gl.generateMipmap(this.gl.TEXTURE_2D_ARRAY); }
  dispose() { this.gl.deleteTexture(this.id); if (this.fb) this.fb.forEach((f) => this.gl.deleteFramebuffer(f)); this.r.state.reset(); }
}

/** draws straight into the layers of a TexArray from ordinary images: no pixel ever passes through the CPU */
export class LayerPass {
  private gl: WebGL2RenderingContext; private p: WebGLProgram; private f: WebGLFramebuffer; private vao: WebGLVertexArrayObject; private loc = new Map<string, WebGLUniformLocation | null>();
  constructor(private r: THREE.WebGLRenderer, frag: string) {
    const gl = (this.gl = r.getContext() as WebGL2RenderingContext), sh = (t: number, s: string) => { const o = gl.createShader(t)!; gl.shaderSource(o, '#version 300 es\n' + s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(o)); return o; };
    this.p = gl.createProgram()!; gl.attachShader(this.p, sh(gl.VERTEX_SHADER, 'out vec2 vUv; void main(){ vec2 q = vec2(float((gl_VertexID<<1)&2), float(gl_VertexID&2)); vUv = q; gl_Position = vec4(q*2.-1.,0.,1.); }')); gl.attachShader(this.p, sh(gl.FRAGMENT_SHADER, 'precision highp float; in vec2 vUv; out vec4 o; uniform sampler2D a, b; uniform vec4 k;\n' + frag)); gl.linkProgram(this.p); this.f = gl.createFramebuffer()!; this.vao = gl.createVertexArray()!;
  }
  image(im: TexImageSource, srgb: boolean) { const gl = this.gl, t = gl.createTexture()!; gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 4); gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false); gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, false); gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL, gl.NONE); gl.texImage2D(gl.TEXTURE_2D, 0, srgb ? gl.SRGB8_ALPHA8 : gl.RGBA8, gl.RGBA, gl.UNSIGNED_BYTE, im); for (const [q, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, q, v); return t; }
  draw(to: TexArray, layer: number, a: WebGLTexture, b: WebGLTexture | null, k: [number, number, number, number]) {
    const gl = this.gl, L = (n: string) => { if (!this.loc.has(n)) this.loc.set(n, gl.getUniformLocation(this.p, n)); return this.loc.get(n)!; }; gl.bindFramebuffer(gl.FRAMEBUFFER, this.f); gl.framebufferTextureLayer(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, to.id, 0, layer); gl.viewport(0, 0, to.w, to.h); gl.disable(gl.SCISSOR_TEST); gl.disable(gl.BLEND); gl.disable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE); gl.depthMask(false); gl.colorMask(true, true, true, true); gl.useProgram(this.p); gl.bindVertexArray(this.vao);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, a); gl.uniform1i(L('a'), 0); gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, b || a); gl.uniform1i(L('b'), 1); gl.uniform4f(L('k'), ...k); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.bindVertexArray(null); gl.bindFramebuffer(gl.FRAMEBUFFER, null);
  }
  drop(...t: WebGLTexture[]) { t.forEach((x) => this.gl.deleteTexture(x)); }
  end() { this.gl.deleteProgram(this.p); this.gl.deleteFramebuffer(this.f); this.gl.deleteVertexArray(this.vao); this.r.state.reset(); }
}

/** the copy in main memory is let go once the graphics card has its own. Only for data nobody reads or changes later */
export const lean = <T extends THREE.BufferAttribute | THREE.InterleavedBuffer>(b: T): T => { (b as any).onUpload(function (this: any) { this.array = null; }); return b; };
/** a drawing used as a picture: the canvas is emptied as soon as the card has it */
export const leanCanvas = (t: THREE.CanvasTexture) => { t.onUpdate = () => { const c = t.image as HTMLCanvasElement; c.width = c.height = 0; t.onUpdate = null as any; }; return t; };
