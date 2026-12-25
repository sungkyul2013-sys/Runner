import { BASE } from '../world/loader';
import { PLANES } from '../game/planes';
import { S } from '../game/store';
import { h, icon } from './dom';
import { carArt } from './pedal';
import { KEYS } from './keys';
import { hat, nest } from './stick';
/** The manual: eight short chapters behind the settings. It draws the very buttons the player has chosen and reads take-off and landing speeds from the machines themselves, so it cannot drift from the game. */
const KT = 1.94384;
type Item = Node;
const p = (t: string) => h('p', null, t) as Node;
const steps = (...a: [string, string][]) => h('ol', null, a.map(([b, t], i) => h('li', null, h('i', null, String(i + 1)), h('div', null, h('b', null, b), h('span', null, t))))) as Node;
/** a picture of the button, its name, what it does */
const rows = (...a: [string | Node, string, string][]) => h('dl', null, a.map(([ic, n, t]) => h('div', null, h('dt', null, typeof ic === 'string' ? (ic.startsWith('<') ? h('i.dw', { svg: ic }) : ic.length > 5 || /[^a-z]/.test(ic) ? h('i.tx', null, ic) : h('i', null, icon(ic))) : ic, n), h('dd', null, t)))) as Node;
const keys = (...a: [string, string][]) => h('div.kb', null, a.map(([k, t]) => h('span', null, h('b', null, k), t))) as Node;
const head = (t: string) => h('h3', null, t) as Node;
const stick = () => { const q = hat(S.dirs, S.stick !== 'stick'); return `<svg viewBox="0 0 178 178">${nest(q.pad, 0, 0, 178, 178)}${nest(q.knob, 59, 59, 60, 60)}</svg>`; };
const pedal = (k: 'gas' | 'brk') => { const a = carArt(k, S.pedals); return `<svg viewBox="0 0 ${a.W} ${a.H}">${a.base}</svg>`; };
interface Chap { id: string; w: string; n: string; pic: string; body: () => Item[] }
const CHAPS: Chap[] = [
  { id: 'fly', w: 'TAKE-OFF', n: '이륙과 비행', pic: 'gimpo', body: () => [
    steps(['추력을 끝까지', '왼쪽 레버를 맨 위로 밀어요. 전투기는 MIL 눈금을 넘기면 후기연소(AB)가 켜져요.'], ['속도를 기다려요', '왼쪽 속도 숫자가 아래 표의 이륙 속도를 넘을 때까지 똑바로 달려요.'], ['기수를 들어요', '스틱을 아래로 부드럽게 당겨 기수를 10도쯤 올려요. 비행 도움이 쉬움이면 이 순간을 도와줘요.'], ['기어와 플랩을 접어요', '설정이 자동이면 저절로 접혀요. 직접 하려면 위쪽의 GEAR, FLAPS 글자를 눌러요.']),
    head('조종'), rows([stick(), '방향 조절', '위아래는 기수, 좌우는 기울기예요. 비행기는 먼저 기울이고 살짝 당겨야 돌아요.'], ['level', 'LEVEL', '자동 수평이에요. 켜 두면 손을 놓을 때 날개가 수평으로 돌아와요.'], ['plane', 'AUTOPILOT', '자동 조종이에요. 지금 방향과 고도를 지켜 줘요. 조종간을 움직이면 풀려요.']),
    head('실속에서 벗어나기'), p('너무 느리거나 너무 세게 당기면 날개가 공기를 놓쳐요. 화면이 흔들리고 STALL이 뜨면 기수를 내리고 추력을 올려 속도부터 되찾아요.'),
    head('기체별 속도'), h('table', null, h('tr', null, h('th', null, '기체'), h('th', null, '이륙'), h('th', null, '착륙')), PLANES.map((s) => h('tr', null, h('td', null, s.n), h('td', null, Math.round(s.vr * KT) + ' kt'), h('td', null, Math.round(s.vref * KT) + ' kt')))) as Node] },
  { id: 'land', w: 'LANDING', n: '착륙', pic: 'haneda', body: () => [
    steps(['초록 빛 문을 따라가요', '활주로에 가까워지면 3도로 내려가는 길이 초록 빛 문으로 보여요. 문 한가운데를 지나가요.'], ['착륙 속도로 줄여요', '추력을 줄이고 기어와 플랩을 내려요. 빨리 줄여야 하면 제동판을 펼쳐요.'], ['바퀴가 닿기 직전 기수를 살짝', '땅에서 10 m쯤 되면 기수를 조금 들어 내려가는 속도를 늦춰요.'], ['닿으면 추력 0, 브레이크', '왼쪽 아래에 페달 두 개가 나타나요. 꾹 누르면 바퀴 브레이크가 잡혀요.']),
    head('점수'), rows(['FPM', '접지 강하율', '1분에 몇 피트로 내려왔는지예요. 150보다 작으면 깃털 착륙이에요.'], ['CL', '중심선', '활주로 가운데에서 얼마나 벗어났는지 재요.'], ['TD', '접지 지점', '활주로 앞쪽의 굵은 흰 줄 근처에 닿을수록 좋아요.']),
    head('어려우면'), p('활주로에 가까워지면 AUTOLAND 버튼이 떠요. 누르면 스스로 내려가요. 3초 동안 안 누르면 화면 옆의 작은 칸으로 들어가고, 점 세 개 목록에서도 켤 수 있어요.'), p('바퀴가 조금 세게 닿아도 바로 끝나지 않고, 서스펜션과 부서진 곳이 그대로 반영돼요. 기체를 잃어도 REPAIR HERE를 누르면 그 자리에서 고쳐 이어서 날아요.')] },
  { id: 'hud', w: 'INSTRUMENTS', n: '계기 읽기', pic: 'tokyobay', body: () => [
    rows(['IAS', '왼쪽 띠', '계기 속도예요. 날개가 느끼는 바람의 세기라서 이륙, 착륙, 실속은 모두 이 숫자로 봐요.'], ['TAS', '진대기 속도', '공기 속을 실제로 나아가는 속도예요. 높이 오르면 공기가 옅어져 IAS보다 훨씬 커져요.'], ['GS', '대지 속도', '땅 위를 지나는 속도예요. 뒷바람이면 TAS보다 빠르고 맞바람이면 느려요.'], ['ALT', '오른쪽 띠', '바다에서부터 잰 높이(피트)예요.'], ['FPM', '승강률', '1분에 오르내리는 높이예요. +면 올라가고 −면 내려가요.'], ['R', '지면까지', '바로 아래 땅까지 남은 높이예요. 낮게 날 때만 보여요.'], ['α', '받음각', '날개가 바람을 맞는 각도예요. 커질수록 실속에 가까워져요.'], ['G', '하중', '몸과 기체에 걸리는 무게의 배수예요.'], ['M', '마하', '소리 빠르기의 몇 배인지예요. 1을 넘으면 음속 돌파예요.']),
    head('경고'), rows(['PULL UP', '당겨요', '땅에 부딪히기 직전이에요. 스틱을 당기고 추력을 올려요.'], ['STALL', '실속', '기수를 내리고 속도를 되찾아요.'], ['OVERSPEED', '과속', '추력을 줄이고 기수를 조금 들어요.'], ['GEAR', '바퀴', '바퀴를 안 내린 채 착륙하고 있어요.'], ['FUEL LOW', '연료 부족', '무한 연료를 껐을 때만 나와요. 공항에 내려 멈추면 REFUEL 버튼이 떠요.']),
    head('화면 가운데'), p('날개 달린 작은 원은 기수가 아니라 비행기가 실제로 날아가는 곳을 가리켜요. 착륙할 때 이 원을 활주로 끝의 굵은 줄에 올려 두면 돼요. 긴 가로줄은 진짜 수평선이에요.')] },
  { id: 'car', w: 'DRIVE', n: '운전', pic: 'banpo', body: () => [
    rows([pedal('gas'), '가속', '위쪽을 누를수록 깊이 밟혀요. 엄지를 떼지 않고 옆으로 굴리면 브레이크로 넘어가요.'], [pedal('brk'), '브레이크', '멈춘 뒤 계속 밟으면 후진해요.'], ['park', '핸드 브레이크', '뒷바퀴만 잠가요. 좁은 곳을 돌거나 드리프트를 시작할 때 써요.'], ['ABS', '노란 글자', 'ABS, TCS, ESC가 보이면 전자 장비가 바퀴가 미끄러지지 않게 돕고 있는 거예요. 점 세 개 목록에서 LSD까지 하나씩 켜고 꺼요.']),
    head('드리프트'), steps(['드리프트 모드 켜기', '점 세 개 목록에서 켜면 구동력 제어가 풀려요.'], ['속도를 싣고 방향을 틀기', '시속 60 km쯤에서 핸들을 꺾고 핸드 브레이크를 짧게 당겨요.'], ['반대로 풀면서 가속', '미끄러지는 쪽으로 핸들을 돌리고 가속 페달로 각도를 지켜요.']),
    head('길 위의 화살표'), p('파란색은 이대로, 주황색은 줄일 준비, 붉은색은 지금 브레이크예요. 설정의 길 안내 표시에서 끌 수 있어요.'), head('뒤집히거나 물에 빠지면'), rows(['reset', 'FLIP UPRIGHT', '뒤집히면 화면에 떠요. 그 자리에서 바로 세워요.'], ['reset', 'PULL OUT', '물에 가라앉으면 물가로 끌어내요.'], ['set', 'ENGINE START', '물을 먹거나 꺼진 엔진을 다시 걸어요.'])] },
  { id: 'play', w: 'EVENTS', n: '활동과 마일', pic: 'teheran', body: () => [
    p('돌아다니다 주황색 빛 문을 만나면 화면 가운데에 시작 버튼이 떠요. 메뉴의 EVENTS에서 바로 갈 수도 있어요. 잠겨 있는 것은 없어요.'),
    head('자유 비행과 자유 주행'), p('롤, 루프, 저공 비행, 다리 밑 통과, 드리프트, 점프, 고속 주행을 이어서 하면 배수가 올라가고, 잠시 쉬면 마일로 바뀌어요. 부딪히면 이어 온 점수가 사라져요.'),
    rows(['target', '속도 측정', '하늘색 문을 빠르게 지나면 기록이 남아요. 모두 여덟 곳이에요.'], ['pin', '처음 온 곳', '이름난 장소에 처음 가면 40 마일을 받아요.'], ['LV', '레벨', '마일이 쌓이면 첫걸음, 여행자, 길잡이, 항해사, 에이스, 개척자, 전설로 올라가요.'])] },
  { id: 'ui', w: 'BUTTONS', n: '화면 버튼', pic: 'hangang', body: () => [
    rows(['OPT', '내 버튼', '처음 누르면 넣을 기능 하나를 골라요. 그다음부터는 누르는 즉시 그 기능이 움직여요. 설정의 CONTROLS에서 바꿔요.'], ['eye', '윗부분 숨기기', '지도와 글자를 모두 치워요. 다시 누르면 돌아와요.'], ['cam', '시점', '뒤, 멀리, 조종석, 기수, 스쳐 가는 카메라로 바꿔요. 화면을 끌면 둘러보고, 두 손가락으로 당겨요.'], ['swap', '탈것 바꾸기', '하늘에서든 길에서든 그 자리 가까이에서 갈아타요.'], ['more', '더 보기', '운전 장치, 자동 조종, 등화, DESIGN, RESTART, HOME이 들어 있어요.'], ['menu', '메뉴', '설정, 지도, 격납고, 활동을 열고 게임을 멈춰요.'], ['pin', '동그란 지도', '누르면 지금 있는 곳을 크게 보여 줘요. 메뉴의 MAP은 전체를 보여 줘요.']),
    head('내 손에 맞추기'), p('설정의 DESIGN에서 조종 장치 모양을 통째로 또는 하나씩 바꿔요. CONTROLS에서는 버튼을 끌어서 옮길 수 있고, 세로와 가로 배치는 따로 기억해요.')] },
  { id: 'key', w: 'KEYBOARD', n: '키보드', pic: 'marunouchi', body: () => [
    head('비행'), keys(...KEYS.plane), head('운전'), keys(...KEYS.car)] },
  { id: 'fix', w: 'HELP', n: '잘 안 될 때', pic: 'sejong', body: () => [
    rows(['set', '느리거나 뜨거울 때', '설정 GRAPHICS에서 그래픽을 낮음으로, 해상도를 80%로 내리고 다시 시작을 눌러요.'], ['sound', '소리가 안 날 때', '첫 화면의 스피커 버튼과 설정 SOUND를 확인해요. 휴대폰의 무음 스위치도 꺼져 있어야 해요.'], ['tilt', '기울기 조종이 안 될 때', '앱 안에서는 센서를 막아 둘 수 있어요. 휴대폰 브라우저로 열어 보세요.'], ['full', '화면이 좁을 때', '첫 화면의 전체 화면 버튼을 눌러요. 세로와 가로 모두 돼요.'], ['reset', '설정이 꼬였을 때', '설정 맨 아래의 설정 초기화를 눌러요. 기록과 튜닝은 그대로 남아요.'])] },
];
/** opens over the settings; Escape, the cross and the way back all close it */
export function manual(snd: (n: string) => void, first = 'fly'): HTMLElement {
  const nav = h('nav', { role: 'tablist' }) as HTMLElement, body = h('div.mb') as HTMLElement, e = h('div.man', { role: 'dialog', 'aria-label': '사용 설명서' }, h('div.mhd', null, h('div.gt', null, h('b', null, 'GUIDE'), h('small', null, '사용 설명서')), h('button.ib', { 'aria-label': '닫기', onclick: () => { snd('back'); e.remove(); } }, icon('close'))), nav, body) as HTMLElement;
  const show = (id: string) => { const i = Math.max(0, CHAPS.findIndex((c) => c.id === id)), c = CHAPS[i], nx = CHAPS[(i + 1) % CHAPS.length]; for (const b of Array.from(nav.children) as HTMLElement[]) { const on = b.dataset.id === c.id; b.setAttribute('aria-selected', String(on)); if (on) b.scrollIntoView?.({ block: 'nearest', inline: 'center' }); } body.replaceChildren(h('div.mh', { style: `background-image:url(${new URL(`${BASE}st_${c.pic}.webp`, location.href).href})` }, h('b', null, c.w), h('small', null, c.n)) as Node, h('div.mc', null, ...c.body(), h('button.btn.gh', { onclick: () => { snd('tick'); show(nx.id); } }, `다음 · ${nx.n}`)) as Node); body.scrollTop = 0; };
  for (const c of CHAPS) nav.append(h('button', { role: 'tab', 'data-id': c.id, onclick: () => { snd('tick'); show(c.id); } }, h('b', null, c.w), h('small', null, c.n)) as Node); show(first); return e;
}
