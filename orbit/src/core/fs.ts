import * as THREE from 'three';
const tri = new THREE.BufferGeometry();
tri.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3));
const cam = new THREE.Camera();
export const FS_VERT = 'out vec2 vUv; void main(){ vUv = position.xy*.5+.5; gl_Position = vec4(position.xy,1.,1.); }';
/** one full-screen triangle with its own material */
export class FullScreen {
  mesh: THREE.Mesh; scene = new THREE.Scene();
  constructor(public mat: THREE.ShaderMaterial) { this.mesh = new THREE.Mesh(tri, mat); this.mesh.frustumCulled = false; this.scene.add(this.mesh); this.scene.matrixWorldAutoUpdate = false; }
  render(r: THREE.WebGLRenderer, target: THREE.WebGLRenderTarget | null, layer = 0, level = 0) { r.setRenderTarget(target, layer, level); r.render(this.scene, cam); }
}
export function fsPass(frag: string, uniforms: Record<string, THREE.IUniform>, opt: Partial<THREE.ShaderMaterialParameters> = {}): FullScreen {
  return new FullScreen(new THREE.ShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: FS_VERT, fragmentShader: frag, uniforms, depthTest: false, depthWrite: false, toneMapped: false, ...opt }));
}
