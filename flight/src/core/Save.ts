// Persistent settings + progress (localStorage, guarded).
export type Quality = 'low' | 'medium' | 'high' | 'ultra';
export type ControlMode = 'split' | 'stick' | 'tilt';
export type AssistLevel = 'beginner' | 'standard' | 'realistic';

export interface Settings {
  quality: Quality;
  /** quality picked automatically from the GPU (cleared when the player chooses a preset) */
  qualityAuto: boolean;
  resScale: number; // 0.5..1.25 multiplier on DPR
  shadows: boolean;
  bloom: boolean;
  clouds: boolean;
  trees: number; // 0..1
  showFps: boolean;
  controlMode: ControlMode;
  controlScale: number; // 0.7..1.2 on-screen control size
  swapSides: boolean;
  invertPitch: boolean;
  sensitivity: number; // 0.5..1.5
  assist: AssistLevel;
  /** wings return level when the stick is centred (+ pitch ±30° limit); not used by the 'realistic' level */
  autoLevel: boolean;
  autoRudder: boolean;
  groundAssist: boolean;
  landingAssist: boolean;
  units: 'aviation' | 'metric';
  volume: number;
  engineVol: number;
  voice: boolean;
  vibration: boolean;
  hudColor: 'green' | 'cyan' | 'amber';
}

export interface Progress {
  stars: Record<string, number>;
  best: Record<string, number>;
  flights: number;
  landings: number;
  bestLanding: number;
  kills: number;
  flightTime: number;
  selectedAircraft: string;
  liveries: Record<string, number>;
  tutorialSeen: boolean;
}

const isMobile = typeof navigator !== 'undefined' && (/Android|iPhone|iPad|iPod|Mobile/i.test(navigator.userAgent) || (navigator.maxTouchPoints > 1 && Math.min(screen.width, screen.height) < 900));

/**
 * GPU tier → default quality. Phones get the desktop-class 'high' preset when the GPU can carry it (every recent
 * iPhone, Adreno 640+, Mali-G76+/G710+, Immortalis, Xclipse); 'medium' for mid-range parts and unknown GPUs, 'low' only
 * for genuinely weak ones. A runtime check in the game steps down once more if the device still struggles.
 */
export function detectQuality(): Quality {
  if (typeof document === 'undefined') return 'high';
  try {
    const c = document.createElement('canvas');
    const gl = (c.getContext('webgl2') || c.getContext('webgl')) as WebGLRenderingContext | null;
    if (!gl) return 'low';
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    const r = String(ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)).toLowerCase();
    gl.getExtension('WEBGL_lose_context')?.loseContext();
    const mem = (navigator as Navigator & { deviceMemory?: number }).deviceMemory ?? 8;
    if (!isMobile) return /swiftshader|llvmpipe|software/.test(r) ? 'medium' : 'high';
    let q: Quality = 'medium';
    const adreno = r.match(/adreno[^0-9]*(\d{3})/), mali = r.match(/mali-?g(\d+)/);
    if (/apple/.test(r)) q = 'high';
    else if (/immortalis|xclipse/.test(r)) q = 'high';
    else if (adreno) { const n = +adreno[1]; q = n >= 640 ? 'high' : n >= 610 ? 'medium' : 'low'; }
    else if (mali) { const n = +mali[1]; q = n >= 100 ? (n >= 710 ? 'high' : 'medium') : n >= 76 ? 'high' : n >= 57 ? 'medium' : 'low'; }
    else if (/powervr|mali-t|mali-4/.test(r)) q = 'low';
    if (mem <= 2) q = 'low';
    else if (mem <= 4 && q === 'high') q = 'medium';
    return q;
  } catch {
    return 'medium';
  }
}

export const DEFAULT_SETTINGS: Settings = {
  quality: isMobile ? 'medium' : 'high',
  qualityAuto: true,
  resScale: 1,
  shadows: true,
  bloom: true,
  clouds: true,
  trees: isMobile ? 0.5 : 1,
  showFps: false,
  controlMode: isMobile ? 'split' : 'stick',
  controlScale: 0.86,
  swapSides: false,
  invertPitch: false,
  sensitivity: 1,
  assist: 'beginner',
  autoLevel: true,
  autoRudder: true,
  groundAssist: true,
  landingAssist: true,
  units: 'aviation',
  volume: 0.8,
  engineVol: 0.8,
  voice: true,
  vibration: true,
  hudColor: 'green',
};

const DEFAULT_PROGRESS: Progress = {
  stars: {}, best: {}, flights: 0, landings: 0, bestLanding: 0, kills: 0, flightTime: 0,
  selectedAircraft: 'kestrel', liveries: {}, tutorialSeen: false,
};

const KEY = 'skyace.v1';
/** Auto-level comes on with the beginner level and off with the others (the player can flip it either way). */
export const autoLevelDefault = (a: AssistLevel) => a === 'beginner';

function load(): { settings: Settings; progress: Progress } {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) {
      const d = JSON.parse(raw);
      const st = { ...DEFAULT_SETTINGS, ...(d.settings || {}) } as Settings;
      // saves from before the auto-level switch: it used to come with the beginner level only
      if (typeof d.settings?.autoLevel !== 'boolean') st.autoLevel = autoLevelDefault(st.assist);
      return { settings: st, progress: { ...DEFAULT_PROGRESS, ...(d.progress || {}) } };
    }
  } catch { /* storage blocked */ }
  return { settings: { ...DEFAULT_SETTINGS }, progress: structuredClone(DEFAULT_PROGRESS) };
}

const state = load();
// saves from before the auto tier have no flag: treat them as automatic so phones pick up the better default
if (state.settings.qualityAuto !== false) { state.settings.qualityAuto = true; state.settings.quality = detectQuality(); }
export const settings = state.settings;
export const progress = state.progress;
export const IS_MOBILE = isMobile;

export function save() {
  try { localStorage.setItem(KEY, JSON.stringify({ settings, progress })); } catch { /* ignore */ }
}
export function resetProgress() {
  Object.assign(progress, structuredClone(DEFAULT_PROGRESS));
  save();
}
