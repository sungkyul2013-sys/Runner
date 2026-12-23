import type { CarRide } from '../game/drive';
import { DEF, S, keep } from '../game/store';
import type { App, Pane } from './app';
import { clear, h } from './dom';
import { Touch } from './touch';
/** Settings: everything the player can bend, grouped; changes act at once and are kept. */
export function applySet(app: App) {
  const G = app.G; G.rig.base = S.fov; for (const r of G.rides) if (r.kind === 'car') { const c = r as CarRide; c.set = { aid: S.aid, manual: S.manual, drift: S.drift, sens: S.sens }; c.aids(); } G.e.dayRate = S.clock ? 24 / (S.clock * 60) : 0; app.sb?.setAttribute('aria-pressed', String(S.vol > 0)); app.sb?.classList.toggle('on', S.vol <= 0); G.e.resScale = S.res; app.G.fps = S.fps; app.onVol?.();
}
type Opt = [string | number | boolean, string];
export class SetPane implements Pane {
  el = h('div.pane');
  constructor(private app: App) {}
  close() {}
  open() { this.draw(); }
  private seg(k: keyof typeof S, n: string, o: Opt[], note = '', after?: () => void) { const b = o.map(([v, t]) => h('button', { 'aria-pressed': String((S as any)[k] === v), onclick: () => { (S as any)[k] = v; keep(); this.app.snd('tick'); applySet(this.app); after?.(); this.draw(); } }, t)); return h('div.fld', null, h('span', null, n), h('div.seg', { role: 'group', 'aria-label': n }, b), note && h('p', null, note)); }
  private sl(k: keyof typeof S, n: string, a: number, b: number, st: number, f: (v: number) => string, note = '') { const v = h('b', null, f((S as any)[k])), r = h('input', { type: 'range', id: 'set-' + k, min: a, max: b, step: st, 'aria-label': n }) as HTMLInputElement; const fill = () => r.style.setProperty('--f', ((+r.value - a) / (b - a) * 100).toFixed(1) + '%'); r.value = String((S as any)[k]); fill(); r.oninput = () => { (S as any)[k] = +r.value; v.textContent = f(+r.value); fill(); keep(); applySet(this.app); }; return h('div.fld', null, h('span', null, n, v), r, note && h('p', null, note)); }
  private draw() {
    const A = this.app, pc = (v: number) => Math.round(v * 100) + '%', t = this.el.scrollTop, sec = (n: string, ...k: any[]) => h('section', null, h('div.gt', null, n), ...k), tch = A.root.classList.contains('touch'); const hour = h('div.fld');
    { const v = h('b'), r = h('input', { type: 'range', id: 'set-hour', min: 0, max: 24, step: .1, 'aria-label': '시각' }) as HTMLInputElement, f = () => { const q = +r.value % 24; v.textContent = `${Math.floor(q)}:${String(Math.floor(q % 1 * 60)).padStart(2, '0')}`; r.style.setProperty('--f', (+r.value / 24 * 100).toFixed(1) + '%'); }; r.value = String(A.G.cur ? A.G.e.time : S.hour); f(); r.oninput = () => { S.hour = +r.value; if (A.G.cur) A.G.e.time = S.hour; f(); keep(); }; hour.append(h('span', null, '시각', v), r); }
    clear(this.el).append(h('div.cols', null,
      sec('운전 도움', this.seg('aid', '도움 단계', [['easy', '초보'], ['std', '표준'], ['sim', '시뮬레이션']], S.aid === 'easy' ? '브레이크·미끄럼 제어를 모두 켜고 조향을 많이 도와줘요.' : S.aid === 'std' ? '실제 차처럼 ABS와 자세 제어가 켜져 있어요.' : '전자 장비 없이 타이어 그대로 느껴요.'), this.seg('manual', '변속', [[false, '자동'], [true, '수동']]), this.seg('drift', '드리프트 모드', [[false, '끔'], [true, '켬']], '구동력·자세 제어를 풀고 카운터 조향만 거들어요.'), this.sl('sens', '조향 민감도', .5, 1.6, .05, pc)),
      sec('터치 조작', this.seg('steer', '조향 방식', [['slider', '슬라이더'], ['buttons', '버튼'], ['wheel', '운전대'], ['tilt', '기울이기']], S.steer === 'tilt' ? '휴대폰을 운전대처럼 돌려요. 화면의 막대를 누르면 중심을 다시 잡아요.' : '', () => { if (S.steer === 'tilt') void Touch.askTilt().then((ok) => { if (!ok) { A.hud.say('이 화면에서는 기울기 센서를 쓸 수 없어요', true); S.steer = 'slider'; keep(); this.draw(); } }); }), this.seg('pedal', '페달', [['analog', '깊이 조절'], ['digital', '누름만']], '페달 위쪽을 누를수록 깊게 밟혀요.'), this.seg('autoGas', '자동 가속', [[false, '끔'], [true, '켬']]), this.sl('size', '버튼 크기', .7, 1.5, .05, pc), this.sl('psize', '페달 크기', .7, 1.5, .05, pc), this.sl('alpha', '버튼 진하기', .3, 1, .05, pc), this.seg('haptic', '진동', [[true, '켬'], [false, '끔']]), tch && h('div', { style: 'display:flex;gap:8px' }, h('button.btn.gh', { style: 'flex:1', onclick: () => A.editLayout() }, '버튼 위치 바꾸기'), h('button.btn.gh', { onclick: () => { S.layout = {}; keep(); A.hud.say('버튼 위치를 처음으로 돌렸어요'); } }, '초기화'))),
      sec('화면', this.seg('gfx', '그래픽', [['auto', '자동'], ['low', '낮음'], ['mid', '중간'], ['high', '높음'], ['ultra', '최고']], '다음에 게임을 열 때 적용돼요.'), this.sl('res', '해상도', .5, 1.5, .05, pc), this.seg('fps', '프레임 제한', [[0, '없음'], [60, '60'], [30, '30']]), this.sl('fov', '시야각', 45, 80, 1, (v) => v + '°'), this.seg('hud', '계기', [['race', '기본'], ['eng', '계측']], '계측은 바퀴마다 하중, 서스펜션 길이, 온도, 노면을 보여 줘요.'), this.seg('unit', '속도 단위', [['km/h', 'km/h'], ['mph', 'mph']]), this.seg('shake', '화면 흔들림', [[true, '켬'], [false, '끔']])),
      sec('시간', hour, this.seg('clock', '하루 길이', [[0, '멈춤'], [60, '60분'], [20, '20분'], [8, '8분']])),
      sec('소리', this.sl('vol', '전체 음량', 0, 1, .05, pc), this.sl('vEng', '엔진', 0, 1.5, .05, pc), this.sl('vFx', '효과', 0, 1.5, .05, pc), this.sl('vUi', '메뉴', 0, 1.5, .05, pc)),
      h('section', null, h('button.btn.gh', { onclick: () => { Object.assign(S, DEF, { layout: {} }); keep(); applySet(A); this.draw(); } }, '설정 초기화'))));
    this.el.scrollTop = t;
  }
}
