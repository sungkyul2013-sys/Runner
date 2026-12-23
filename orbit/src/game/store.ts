import type { Tune } from './car';
import type { Aid } from './drive';
import type { PlaneTune } from './fly';
/** what the player chose and earned; kept in this browser only, everything works without it */
export interface Settings {
  gfx: 'auto' | 'low' | 'mid' | 'high' | 'ultra'; res: number; fps: 0 | 30 | 60; steer: 'slider' | 'buttons' | 'wheel' | 'tilt'; sens: number; pedal: 'analog' | 'digital'; size: number; psize: number; alpha: number; haptic: boolean; autoGas: boolean; aid: Aid; manual: boolean; drift: boolean; unit: 'km/h' | 'mph'; hud: 'min' | 'race' | 'eng'; vol: number; vEng: number; vFx: number; vUi: number; fov: number; shake: boolean; look: number; invY: boolean; layout: Record<string, [number, number]>; fly: 'easy' | 'std' | 'real'; /** right thumb: a cross with an arm for each axis, one round stick, or the tilt of the phone */ stick: 'split' | 'stick' | 'tilt'; fsens: number; invP: boolean; level: boolean; autoGear: boolean; guide: boolean; air: 'kt' | 'km/h'; hour: number; clock: number;
  /** flight instruments: the green ones of the first game, or bone and vermilion */ fhud: 'green' | 'new'; /** power lever: first game or new */ lever: 'old' | 'new'; /** everything along the top put away */ bare: boolean; /** what the free button does, for each kind of machine */ opt: Record<string, string>;
}
export const DEF: Settings = { gfx: 'auto', res: 1, fps: 0, steer: 'slider', sens: 1, pedal: 'analog', size: 1, psize: 1, alpha: .92, haptic: true, autoGas: false, aid: 'std', manual: false, drift: false, unit: 'km/h', hud: 'race', vol: .8, vEng: 1, vFx: 1, vUi: .7, fov: 58, shake: true, look: 1, invY: false, layout: {}, fly: 'easy', stick: 'split', fsens: 1, invP: false, level: true, autoGear: true, guide: true, air: 'kt', hour: 15.6, clock: 20, fhud: 'green', lever: 'new', bare: false, opt: {} };
export interface Save { ride: string; /** last machine of each kind */ last: Record<'air' | 'road', string>; /** aeroplane set-up */ ptune: Record<string, PlaneTune>; /** runway the last flight ended at */ field: string; tune: Record<string, Tune>; paint: Record<string, number[]>; best: Record<string, number>; at: [number, number, number] | null; km: number; seen: string[] }
const NEW: Save = { ride: 'f22', last: { air: 'f22', road: 'ghost' }, ptune: {}, field: '', tune: {}, paint: {}, best: {}, at: null, km: 0, seen: [] };
const get = <T extends object>(k: string, d: T): T => { try { const v = JSON.parse(localStorage.getItem(k) || 'null'); return v && typeof v === 'object' ? { ...d, ...v } : { ...d }; } catch { return { ...d }; } };
export const S = get('orbit.set.1', DEF), D = get('orbit.save.1', NEW);
let t = 0;
export function keep() { clearTimeout(t); t = window.setTimeout(() => { try { localStorage.setItem('orbit.set.1', JSON.stringify(S)); localStorage.setItem('orbit.save.1', JSON.stringify(D)); } catch { /* private mode: this visit only */ } }, 250); }
export const touchy = () => { try { return matchMedia('(pointer:coarse)').matches; } catch { return false; } };
