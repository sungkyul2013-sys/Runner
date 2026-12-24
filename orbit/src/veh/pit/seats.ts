import type { V3 } from './kit';
/** Where the driver's eyes are in each car (metres in the car's own frame: ground 0, forward -z), how far the view is tilted down and how wide it is on a flat screen. */
export interface Seat { eye: V3; down: number; fov: number; /** how strongly light thrown about inside the cabin brightens it */ fill?: number }
export const SEATS: Record<string, Seat> = {
  ghost: { eye: [.4, 1.235, -.02], down: 6, fov: 54 },
  gls: { eye: [-.4, 1.52, -.05], down: 6, fov: 54 },
  turbo: { eye: [-.36, 1.078, .33], down: 4.5, fov: 54 },
  rover: { eye: [-.42, 1.6, .1], down: 6.5, fov: 54 },
  ray: { eye: [-.35, 1.4, -.02], down: 6, fov: 56 },
  kiri: { eye: [-.33, 1.09, .16], down: 5, fov: 54 },
  coupe: { eye: [-.44, 1.13, .46], down: 5, fov: 54 },
  goblin: { eye: [-.36, .985, .13], down: 4.5, fov: 56 },
  kei: { eye: [-.33, 1.36, -.72], down: 8, fov: 58 },
  monster: { eye: [0, 2.77, -.3], down: 8, fov: 58 },
  ranger: { eye: [-.43, 1.57, -.24], down: 7, fov: 54 },
  formula: { eye: [0, .76, .26], down: 5, fov: 56 },
  formula2: { eye: [0, .82, .03], down: 6, fov: 56 },
};
