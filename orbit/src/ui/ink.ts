/** Colours and brushes shared by every canvas of the interface, so that air, road and sea read as one instrument. */
export const INK = '#0B0E14', BONE = '#F4F1EA', VER = '#FF4B2B', AMB = '#FFB23D', SKY = '#56D4FF', OK = '#5CF2B0';
export const bone = (a: number) => `rgba(244,241,234,${a})`, ink = (a: number) => `rgba(11,14,20,${a})`;
/** A canvas laid out in design units: the page scales it with --k, this keeps it sharp without ever reading the layout. */
export class Pad {
  c = document.createElement('canvas'); g = this.c.getContext('2d')!; u = 1;
  constructor(public W: number, public H: number) {}
  fit(k: number, W = this.W, H = this.H, most = 2.5) { this.W = W; this.H = H; this.u = k * Math.min(most, devicePixelRatio || 1); const w = Math.round(W * this.u), h = Math.round(H * this.u); if (this.c.width !== w || this.c.height !== h) { this.c.width = w; this.c.height = h; } return this; }
  /** cleared, in design units */
  begin() { const g = this.g; g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, this.c.width, this.c.height); g.setTransform(this.u, 0, 0, this.u, 0, 0); g.lineCap = 'butt'; g.lineJoin = 'round'; g.globalAlpha = 1; return g; }
}
type G2 = CanvasRenderingContext2D;
/** a line that stays readable over sky, snow and night: dark under light */
export function line(g: G2, col: string, w: number, under = .42, pad = 1.6) { g.strokeStyle = ink(under); g.lineWidth = w + pad; g.stroke(); g.strokeStyle = col; g.lineWidth = w; g.stroke(); }
export function text(g: G2, t: string, x: number, y: number, col = BONE, under = .5) { g.strokeStyle = ink(under); g.lineWidth = 2.6; g.strokeText(t, x, y); g.fillStyle = col; g.fillText(t, x, y); }
/** the slanted plate everything active is made of */
export function plate(g: G2, x: number, y: number, w: number, h: number, col: string, s = .25) { const d = h * s / 2; g.fillStyle = col; g.beginPath(); g.moveTo(x + d, y); g.lineTo(x + w + d, y); g.lineTo(x + w - d, y + h); g.lineTo(x - d, y + h); g.closePath(); g.fill(); }
