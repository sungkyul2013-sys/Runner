import { placeAt } from './places';
/** Places to set off from, chosen by eye. Positions are measured on the road itself, in the proper lane. */
export type Region = 'seoul' | 'tokyo' | 'fuji' | 'test';
export interface Start {
  id: string; /** name, one line about it, the word on the curtain */ n: string; s: string; w: string; g: Region; k: 'road' | 'air'; x: number; z: number; /** degrees, clockwise from north */ yaw: number; /** time of day it looks its best */ hour: number;
  /** height above the sea, m: where a flight begins, or which of two decks a road start is on */ y?: number; /** runway instead: field:end */ end?: string; /** spot on the test island instead */ spot?: string;
  /** where its picture is taken from: right, up, back (m), turn, tilt, field of view (degrees) */ cam?: [number, number, number, number, number, number]; /** borrows the picture of another start */ pic?: string;
}
export const REGIONS: [Region, string, string][] = [['seoul', 'SEOUL', '서울'], ['tokyo', 'TOKYO', '도쿄'], ['fuji', 'FUJI', '후지'], ['test', 'PROVING', '시험장']];
/** the name of where one is: a start place close by, a known place, or the city or sea around it */
export function nameAt(x: number, z: number, sea: boolean): { n: string; s: string } { let b = 640, r: Start | null = null; for (const s of STARTS) { if (s.k !== 'road' || s.spot) continue; const d = Math.hypot(s.x - x, s.z - z); if (d < b) { b = d; r = s; } } if (r) return { n: r.n, s: '' }; const p = placeAt(x, z); if (p) return p; if (x > 24000 && x < 54000 && z > -9000 && z < 26000) return { n: sea ? '한강' : '서울', s: '' }; if (!sea) return { n: x > 15000 ? '경기' : x < -34000 ? '후지 산록' : z > 26000 ? '가나가와' : '도쿄', s: '' }; return { n: x > 15000 ? '서해' : z > 26000 ? '사가미만' : '도쿄만', s: '' }; }
export const STARTS: Start[] = [
  { id: 'banpo', n: '반포 잠수교', s: '한강 물 위를 가장 낮게 건너는 다리', w: 'BANPO', g: 'seoul', k: 'road', x: 38850, z: 12498, yaw: -21, y: 6.6, hour: 17.3, cam: [-30, 3.5, 30, 20, 1.5, 50] },
  { id: 'teheran', n: '테헤란로', s: '노을이 드는 빌딩 숲', w: 'GANGNAM', g: 'seoul', k: 'road', x: 43523, z: 13721, yaw: 68, hour: 18.0, cam: [0, 5, 8, 0, 3, 58] },
  { id: 'sejong', n: '광화문 은행나무길', s: '세종대로의 가을 아침', w: 'SEJONG', g: 'seoul', k: 'road', x: 37189, z: 6305, yaw: 3, hour: 10, cam: [0, 3.4, 6, 0, 2, 60] },
  { id: 'bugak', n: '북악 산길', s: '도심 위로 굽이치는 산길', w: 'BUGAK', g: 'seoul', k: 'road', x: 37645, z: 2849, yaw: 56, hour: 15, cam: [0, 4, 6, 0, -3, 62] },
  { id: 'olympic', n: '올림픽대로', s: '강을 끼고 달리는 고가 도로', w: 'RIVERSIDE', g: 'seoul', k: 'road', x: 35022, z: 12521, yaw: 109, hour: 17.2, cam: [-14, 24, 20, 0, -14, 62] },
  { id: 'shibuya', n: '시부야 밤거리', s: '간판 불빛 아래 스크램블 교차로', w: 'SHIBUYA', g: 'tokyo', k: 'road', x: -7945, z: -12488, yaw: -17, hour: 18.62, cam: [0, 5, 8, 0, 3, 62] },
  { id: 'shinjuku', n: '신주쿠 고층가', s: '유리 탑 사이 넓은 대로', w: 'SHINJUKU', g: 'tokyo', k: 'road', x: -8584, z: -15783, yaw: -92, hour: 16, cam: [0, 4, 8, 0, 6, 64] },
  { id: 'marunouchi', n: '도쿄역 마루노우치', s: '붉게 물드는 역 앞 대로', w: 'MARUNOUCHI', g: 'tokyo', k: 'road', x: -2207, z: -14703, yaw: -3, hour: 18.0, cam: [0, 5, 6, 0, 3, 60] },
  { id: 'bay', n: '베이 브리지', s: '도쿄와 서울을 잇는 바닷길', w: 'BAY LINK', g: 'tokyo', k: 'road', x: 3876, z: 6023, yaw: 130, hour: 17.3, cam: [-22, 30, 40, 7, -13, 58] },
  { id: 'hakone', n: '하코네 숲길', s: '온천 마을에서 산으로', w: 'HAKONE', g: 'fuji', k: 'road', x: -26823, z: 35000, yaw: 43, hour: 9, cam: [0, 3.4, 6, 0, 1, 62] },
  { id: 'yamanaka', n: '야마나카 호숫길', s: '삼나무 사이 고원 도로', w: 'YAMANAKA', g: 'fuji', k: 'road', x: -46736, z: 13898, yaw: -87, hour: 8, cam: [0, 3.4, 6, 0, 1, 62] },
  { id: 'proving', n: '시험장 정문', s: '서스펜션, 제동, 선회 시험로', w: 'PROVING', g: 'test', k: 'road', x: 0, z: 0, yaw: 0, spot: 'gate', hour: 10, cam: [-40, 46, 60, 14, -15, 60] },
  { id: 'drift', n: '드리프트 코스', s: '1.8 km 연속 코너', w: 'DRIFT', g: 'test', k: 'road', x: 0, z: 0, yaw: 0, spot: 'drift', hour: 17, cam: [60, 60, 70, -16, -22, 60] },
  { id: 'track', n: '핸들링 서킷', s: '4.7 km, 시차 없는 기록 도전', w: 'CIRCUIT', g: 'test', k: 'road', x: 0, z: 0, yaw: 0, spot: 'track', hour: 9, cam: [-46, 34, 70, 16, -13, 60] },
  { id: 'oval', n: '고속 오벌', s: '7.6 km 뱅크 트랙', w: 'OVAL', g: 'test', k: 'road', x: 0, z: 0, yaw: 0, spot: 'oval', hour: 15.5, cam: [-70, 60, 90, 16, -16, 60] },
  { id: 'gimpo', n: '김포공항 활주로', s: '3.2 km, 서울 서쪽 관문', w: 'GIMPO', g: 'seoul', k: 'air', x: 0, z: 0, yaw: 0, end: 'gimpo:14R', hour: 9.5, cam: [-260, 120, 620, 16, -12, 54] },
  { id: 'hangang', n: '한강 상공', s: '여의도를 내려다보며', w: 'HANGANG', g: 'seoul', k: 'air', x: 31000, z: 11800, yaw: 75, y: 620, hour: 17.2, cam: [0, 0, 0, 14, -10, 56] },
  { id: 'jamsil', n: '강남 야경', s: '불 켜진 도시 위로', w: 'NIGHT', g: 'seoul', k: 'air', x: 47500, z: 11000, yaw: 265, y: 560, hour: 18.3, cam: [0, 0, 0, -14, -9, 60] },
  { id: 'seoulab', n: '서울공항 활주로', s: '산으로 둘러싸인 3.2 km', w: 'SEOUL AB', g: 'seoul', k: 'air', x: 0, z: 0, yaw: 0, end: 'seoulab:19', hour: 16.6, cam: [-240, 130, 640, 14, -12, 54] },
  { id: 'haneda', n: '하네다 활주로', s: '바다로 뻗은 3.4 km', w: 'HANEDA', g: 'tokyo', k: 'air', x: 0, z: 0, yaw: 0, end: 'haneda:34R', hour: 15.6, cam: [330, 140, 720, -20, -12, 54] },
  { id: 'tokyobay', n: '도쿄 만 상공', s: '오다이바와 레인보우 브리지', w: 'TOKYO BAY', g: 'tokyo', k: 'air', x: 800, z: -5200, yaw: -42, y: 700, hour: 16.8, cam: [0, 0, 0, -8, -9, 58] },
  { id: 'fujisan', n: '후지산 상공', s: '구름 사이로 솟은 3,776 m', w: 'FUJI', g: 'fuji', k: 'air', x: -48000, z: 9000, yaw: 228.7, y: 2700, hour: 16.4, cam: [0, 0, 0, 0, -5, 52] },
  { id: 'provair', n: '시험장 상공', s: '바다 위 시험장을 한눈에', w: 'PROVING', g: 'test', k: 'air', x: 2600, z: -900, yaw: 88, y: 820, hour: 10, cam: [0, 0, 0, 0, -12, 58] },
  { id: 'oshima', n: '오시마 활주로', s: '화산섬의 짧은 1.8 km', w: 'OSHIMA', g: 'fuji', k: 'air', x: 0, z: 0, yaw: 0, end: 'oshima:03', hour: 11, cam: [-300, 170, 760, 16, -11, 54] },
];
export const START: Record<string, Start> = Object.fromEntries(STARTS.map((s) => [s.id, s]));
