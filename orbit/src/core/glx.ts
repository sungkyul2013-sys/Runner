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
  allMips() { this.bind(); this.gl.generateMipmap(this.gl.TEXTURE_2D_ARRAY); }
}
