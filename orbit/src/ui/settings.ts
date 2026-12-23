import type { CarRide } from '../game/drive';
import type { PlaneRide } from '../game/fly';
import { DEF, S, keep } from '../game/store';
import type { App, Pane } from './app';
import { clear, h } from './dom';
import { Touch } from './touch';
/** Settings: everything the player can bend, flying first; changes act at once and are kept. */
export function applySet(app: App) {
  const G = app.G; G.rig.base = S.fov; for (const r of G.rides) if (r.kind === 'car') { const c = r as CarRide; c.set = { aid: S.aid, manual: S.manual, drift: S.drift, sens: S.sens }; c.aids(); } else if (r.kind === 'plane') { const p = r as PlaneRide; p.set = { law: S.fly, auto: S.autoGear, sens: S.fsens }; p.p.law = S.fly; p.p.level = S.level; } G.e.dayRate = S.clock ? 24 / (S.clock * 60) : 0; app.sb?.setAttribute('aria-pressed', String(S.vol > 0)); app.sb?.classList.toggle('on', S.vol <= 0); G.e.resScale = S.res; app.G.fps = S.fps; app.hud?.el.classList.toggle('min', S.hud === 'min'); app.onVol?.();
}
type Opt = [string | number | boolean, string];
const ONOFF: Opt[] = [[true, '켬'], [false, '끔']];
export class SetPane implements Pane {
  el = h('div.pane');
  constructor(private app: App) {}
  close() {}
  open() { this.draw(); }
  private seg(k: keyof typeof S, n: string, o: Opt[], note = '', after?: () => void) { const wide = o.length > 2, b = o.map(([v, t]) => h('button', { 'aria-pressed': String((S as any)[k] === v), onclick: () => { (S as any)[k] = v; keep(); this.app.snd('tick'); applySet(this.app); after?.(); this.draw(); } }, t)); return h('div.fld' + (wide ? '' : '.row'), null, h('span', null, n), h('div.seg', { role: 'group', 'aria-label': n }, b), note && h('p', null, note)); }
  private sl(k: keyof typeof S, n: string, a: number, b: number, st: number, f: (v: number) => string, note = '') { const v = h('b', null, f((S as any)[k])), r = h('input', { type: 'range', id: 'set-' + k, min: a, max: b, step: st, 'aria-label': n }) as HTMLInputElement; const fill = () => r.style.setProperty('--f', ((+r.value - a) / (b - a) * 100).toFixed(1) + '%'); r.value = String((S as any)[k]); fill(); r.oninput = () => { (S as any)[k] = +r.value; v.textContent = f(+r.value); fill(); keep(); applySet(this.app); }; return h('div.fld', null, h('span', null, n, v), r, note && h('p', null, note)); }
  private tilt(k: 'steer' | 'stick', back: string) { return () => { if ((S as any)[k] === 'tilt') void Touch.askTilt().then((ok) => { if (!ok) { this.app.hud.say('이 화면에서는 기울기 센서를 쓸 수 없어요', true); (S as any)[k] = back; keep(); this.draw(); } }); }; }
  private draw() {
    const A = this.app, pc = (v: number) => Math.round(v * 100) + '%', t = this.el.scrollTop, sec = (w: string, n: string, ...k: any[]) => h('section', null, h('div.gt', null, h('b', null, w), h('small', null, n)), ...k), tch = A.root.classList.contains('touch'), hour = h('div.fld');
    { const v = h('b'), r = h('input', { type: 'range', id: 'set-hour', min: 0, max: 24, step: .1, 'aria-label': '시각' }) as HTMLInputElement, f = () => { const q = +r.value % 24; v.textContent = `${Math.floor(q)}:${String(Math.floor(q % 1 * 60)).padStart(2, '0')}`; r.style.setProperty('--f', (+r.value / 24 * 100).toFixed(1) + '%'); }; r.value = String(A.from === 'play' ? A.G.e.time : S.hour); f(); r.oninput = () => { S.hour = +r.value; if (A.from === 'play') A.G.e.time = S.hour; f(); keep(); }; hour.append(h('span', null, '시각', v), r); }
    clear(this.el).append(h('div.cols', null,
      sec('FLIGHT', '비행', this.seg('fly', '비행 도움', [['easy', '쉬움'], ['std', '표준'], ['real', '실제']], S.fly === 'easy' ? '기울기와 받음각을 지켜 주고, 손을 놓으면 수평으로 돌아와요.' : S.fly === 'std' ? '실제 기체의 조종 컴퓨터가 한계만 지켜 줘요.' : '보호 장치 없이 조종면을 그대로 움직여요.'), this.seg('level', '자동 수평', ONOFF), this.seg('autoGear', '기어·플랩 자동', ONOFF), this.seg('guide', '착륙 길 표시', ONOFF), this.sl('fsens', '조종 민감도', .5, 1.6, .05, pc), this.seg('invP', '기수 방향', [[false, '당기면 상승'], [true, '밀면 상승']]), this.seg('air', '속도 단위', [['kt', 'kt'], ['km/h', 'km/h']])),
      sec('DRIVE', '운전', this.seg('aid', '운전 도움', [['easy', '초보'], ['std', '표준'], ['sim', '시뮬레이션']], S.aid === 'easy' ? '브레이크와 미끄럼 제어를 모두 켜고 조향을 많이 도와줘요.' : S.aid === 'std' ? '실제 차처럼 ABS와 자세 제어가 켜져 있어요.' : '전자 장비 없이 타이어 그대로 느껴요.'), this.seg('manual', '변속', [[false, '자동'], [true, '수동']]), this.seg('drift', '드리프트 모드', ONOFF, '구동력·자세 제어를 풀고 카운터 조향만 거들어요.'), this.sl('sens', '조향 민감도', .5, 1.6, .05, pc), this.seg('unit', '속도 단위', [['km/h', 'km/h'], ['mph', 'mph']])),
      sec('TOUCH', '터치 조작', this.seg('stick', '비행 조종', [['split', '피치·롤 분리'], ['stick', '한 스틱'], ['tilt', '기울이기']], S.stick === 'split' ? '오른손 십자에서 위아래는 기수, 좌우는 기울기만 움직여요.' : S.stick === 'tilt' ? '휴대폰을 조종간처럼 기울여요.' : '', this.tilt('stick', 'split')), this.seg('steer', '차 조향', [['slider', '슬라이더'], ['buttons', '버튼'], ['wheel', '운전대'], ['tilt', '기울이기']], '', this.tilt('steer', 'slider')), this.seg('pedal', '페달', [['analog', '깊이 조절'], ['digital', '누름만']]), this.seg('autoGas', '차 자동 가속', ONOFF), this.sl('size', '조종 장치 크기', .7, 1.5, .05, pc), this.sl('psize', '페달 크기', .7, 1.5, .05, pc), this.sl('alpha', '진하기', .3, 1, .05, pc), this.seg('haptic', '진동', ONOFF), tch && h('div', { style: 'display:flex;gap:14px;padding:12px 6px 0' }, h('button.btn.gh', { style: 'flex:1', onclick: () => A.editLayout() }, '위치 바꾸기'), h('button.btn.gh', { onclick: () => { S.layout = {}; keep(); A.hud.say('조종 장치 위치를 처음으로 돌렸어요'); } }, '초기화'))),
      sec('DISPLAY', '화면', this.seg('gfx', '그래픽', [['auto', '자동'], ['low', '낮음'], ['mid', '중간'], ['high', '높음'], ['ultra', '최고']], '게임을 다시 열 때 바뀌어요.'), this.sl('res', '해상도', .5, 1.5, .05, pc), this.seg('fps', '프레임 제한', [[0, '없음'], [60, '60'], [30, '30']]), this.sl('fov', '시야각', 45, 80, 1, (v) => v + '°'), this.seg('hud', '계기', [['min', '간결'], ['race', '기본'], ['eng', '계측']], S.hud === 'eng' ? '차에서는 바퀴마다 하중, 서스펜션 길이, 온도, 노면을 보여 줘요.' : ''), this.seg('shake', '화면 흔들림', ONOFF)),
      sec('TIME', '시간', hour, this.seg('clock', '하루 길이', [[0, '멈춤'], [60, '60분'], [20, '20분'], [8, '8분']])),
      sec('SOUND', '소리', this.sl('vol', '전체', 0, 1, .05, pc), this.sl('vEng', '엔진', 0, 1.5, .05, pc), this.sl('vFx', '효과', 0, 1.5, .05, pc), this.sl('vUi', '메뉴', 0, 1.5, .05, pc)),
      h('section', { style: 'padding:0 6px' }, h('button.btn.gh', { onclick: () => { Object.assign(S, DEF, { layout: {} }); keep(); applySet(A); this.draw(); } }, '설정 초기화'), A.from === 'play' && h('button.btn.gh', { style: 'margin-left:14px', onclick: () => void A.toTitle() }, '첫 화면으로'))));
    this.el.scrollTop = t;
  }
}
