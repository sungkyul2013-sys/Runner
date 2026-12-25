/** What every key does, for each kind of machine: the list over the game and the table in the settings. */
export const KEYS: Record<string, [string, string][]> = {
  car: [['W S', '가속과 브레이크'], ['A D', '조향'], ['Space', '핸드 브레이크'], ['Q E', '기어 내림과 올림'], ['L', '전조등'], ['Z', '비상등'], ['H', '경적'], ['T B Y', 'TCS, ABS, ESC'], ['U', '드리프트 모드'], ['V', '계측 화면'], ['R', '다시 세우기'], ['C', '시점'], ['O', 'OPT'], ['K', '탈것 바꾸기'], ['M', '지도'], ['J', '윗부분 숨기기'], ['P', '사진'], ['Esc', '잠시 멈춤']],
  plane: [['S W', '기수 위와 아래'], ['A D', '기울기'], ['Q E', '방향타'], ['Shift Ctrl', '추력'], ['Tab', '최대 추력'], ['Space', '바퀴 브레이크'], ['G', '기어'], ['V T', '플랩'], ['B', '스피드 브레이크'], ['X', '자동 수평'], ['Z', '자동 조종'], ['H', '착함 후크'], ['L', '등화'], ['C', '시점'], ['O', 'OPT'], ['K', '탈것 바꾸기'], ['M', '지도'], ['J', '윗부분 숨기기'], ['P', '사진'], ['Esc', '잠시 멈춤']],
  foot: [['W A S D', '걷기'], ['Shift', '달리기'], ['Space', '점프'], ['F', '타기'], ['M', '지도']] };
