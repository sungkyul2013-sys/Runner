import { h, icon } from './dom';
/** Who made what: opened from the foot of the settings. The full list with links is orbit/CREDITS.md. */
const SK = 'https://sketchfab.com/3d-models/';
/** in the game, title of the model, author, page */
const NC: [string, string, string, string][] = [
  ['F-22', 'F-22 Raptor - Fighter Jet - Free', 'bohmerang', 'f-22-raptor-fighter-jet-free-508de5c48845456bb033fb267ebe1d1e'], ['F-16', 'F-16 Fighting Falcon - Fighter Jet - Free', 'bohmerang', 'f-16-fighting-falcon-fighter-jet-free-f0b00989e5634764848ef2c235c64db5'],
  ['Su-57', 'Sukhoi Su-57 Felon - Fighter Jet - Free', 'bohmerang', 'sukhoi-su-57-felon-fighter-jet-free-59995d6f34ba4bb7990195be3a745fc5'], ['F-15E', 'F-15E Strike Eagle - Fighter Jet - Free', 'bohmerang', 'f-15e-strike-eagle-fighter-jet-free-fff7d75490474e9b964d90cc031c8d01'],
  ['라팔', 'Dassault Rafale (M) - Fighter Jet - Free', 'bohmerang', 'dassault-rafale-m-fighter-jet-free-0abf2465adb04bc8bc638688fa54ce21'],
];
const BY: [string, string, string, string][] = [
  ['세스나 172', 'FREE Cessna 172SP', 'NLM', 'free-cessna-172sp-c9cadc2f026946da8cf9715a683739e9'], ['A320', 'Airbus A320-200 V2', 'Dlourine', 'airbus-a320-200-v2-c078f9af15884a6b820c7e778831b110'], ['초음속 여객기', 'Overture SST (WIP)', 'Kuat-Entralla 3D Engineering', 'overture-sst-wip-07313b8131c94918b1e26db88afedb44'],
  ['롤스로이스 고스트', 'Rolls-Royce Ghost', 'Black Snow', 'rolls-royce-ghost-4a590f4afa094fa8b407a14db77a63a8'], ['마이바흐 GLS', 'Mersedes- Benz Maybach GLS 600', 'Black Snow', 'mersedes-benz-maybach-gls-600-34c4687ba8204efaa7551afea9f5689f'], ['포르쉐 911', 'Porsche 911 with interior', 'n.brizitskaya', 'porsche-911-with-interior-877b1bc1739f4a2bb65d62fd7ffd9f75'],
  ['레인지로버', '2010 Land Rover Range Rover Supercharged', 'Randomness', '2010-land-rover-range-rover-supercharged-dd8455bdfa3247feb906145fa2abca03'], ['몬스터 트럭', 'drunk Monster Truck', 'aleksandr.yatsenco', 'drunk-monster-truck-82b67c22d68343d399439342ab935e0a'], ['기아 레이', 'Kia Ray', 'karaman.arman', 'kia-ray-7287b8a91bf747be8869714c114b0a42'],
  ['경트럭', 'Simple Kei Truck', 'Spookyghostboo', 'simple-kei-truck-fb477a6082c5442ca060dfcdf8eae928'], ["키리 '86", "Kiri '86 - Low poly model", 'Daniel Zhabotinsky', 'kiri-86-low-poly-model-5c17c582ef9549798f694b660feea42a'], ['V12 고블린', 'Fictional supercar - V12 Goblin', 'ollitei', 'fictional-supercar-v12-goblin-0a20e49ad5774d778567cb5c3f345786'],
  ['스포츠 쿠페', 'Generic Sport Coupé Car', 'MMC Works', 'generic-sport-coupe-car-820a13c4831c41959ce75e6c2014e882'], ['포뮬러 2026', 'Formula Racing Car 2026 – Realistic 3D Race Car', 'reyhanalifn', 'formula-racing-car-2026-realistic-3d-race-car-5493058959fc4cbe83248f54b30a3b00'], ['포뮬러 LP-830', '( FREE ) Formula One LP-830 SDC', 'SDC PERFORMANCE', 'free-formula-one-lp-830-sdc-aeebdfa53e294e0390f3c2e8bbfe31b6'],
];
const list = (a: [string, string, string, string][]) => h('div.crl', null, a.map(([n, t, by, u]) => h('a', { href: SK + u, target: '_blank', rel: 'noopener' }, h('b', null, n), h('span', null, `${t} · ${by}`)))) as Node;
export function credits(snd: (n: string) => void): HTMLElement {
  const e = h('div.man.crd', { role: 'dialog', 'aria-label': '출처와 라이선스' }, h('div.mhd', null, h('div.gt', null, h('b', null, 'CREDITS'), h('small', null, '출처와 라이선스')), h('button.ib', { 'aria-label': '닫기', onclick: () => { snd('back'); e.remove(); } }, icon('close'))), h('div.mb', null, h('div.mc', null,
    h('p', null, '이 게임은 무료이고 돈을 벌지 않아요. 아래 모델은 모두 게임에 맞게 고쳤어요. 형식을 바꾸고, 면을 줄이고, 바퀴와 문과 조종면을 나누고, 빛을 다시 계산했어요.'),
    h('h3', null, '전투기 · CC BY-NC-SA 4.0'), list(NC), h('h3', null, '비행기와 자동차 · CC BY 4.0'), list(BY), h('p', null, '두 번째 레인지로버는 플레이어가 준 모델이에요.'),
    h('h3', null, '지도'), h('p', null, '위성 사진과 토지 피복: ESA WorldCover 2021, Copernicus Sentinel-2 (CC BY 4.0, 수정한 데이터 포함). 높이: Copernicus DEM GLO-30, © DLR e.V. 2010-2014, © Airbus Defence and Space GmbH 2014-2018, 유럽연합과 ESA가 코페르니쿠스를 통해 제공. 도로와 건물: Overture Maps Foundation, © OpenStreetMap contributors (ODbL 1.0).'),
    h('h3', null, '재질, 글꼴, 소리'), h('p', null, '재질: Poly Haven (CC0). 벽과 가게, 나뭇잎 사진: FLUX.2-klein-4B(Apache 2.0)로 이 게임을 위해 만들었어요. 간판의 이름은 모두 지어낸 거예요. 글꼴: Pretendard, Saira Condensed (SIL OFL 1.1). 효과음: ElevenLabs (elevenlabs.io). 코드: three.js, fflate (MIT).')))) as HTMLElement; return e;
}
