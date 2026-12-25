# ZERO TO ORBIT

비행기와 자동차를 타고 서울, 도쿄, 후지산, 시험장을 돌아다니는 3D 오픈월드 게임입니다. 휴대폰(세로, 가로)과 PC에서 돌아갑니다.

## 실행

```
npm install
node orbit/build.mjs
node orbit/tools/serve.mjs      # http://localhost:8123
```

## 폴더

| 폴더 | 내용 |
|---|---|
| `src/` | 게임 코드. `core` 렌더러, `sky` 하늘과 구름, `world` 지형·도시·시험장, `veh` 차량 모델과 조종석, `game` 물리·카메라·소리·활동, `ui` 화면 |
| `data/` | 게임이 읽는 데이터: 지형, 도시(`c_*`), 차량과 비행기(`v_*`), 텍스처, 소리, 지도 |
| `assets/models/` | 차량 원본 모델(GLB). 작가와 라이선스는 `assets/MODELS.md` |
| `assets/own/` | 사용자가 준 차량 모델 |
| `assets/pictures/` | 벽, 창문, 잎, 간판용으로 만든 원본 그림 |
| `assets/sound/` | 효과음과 음악 원본 |
| `source/` | 줄여서 담은 지도 원본 |
| `tools/` | 데이터를 만드는 도구. `vehicle.mjs`(모델 변환), `world.py`(지형), `roads*.py`, `buildings*.py`, `sounds.py`, `fonts.py`, `pub.mjs`(업로드할 폴더 만들기) |
| `tools/dev/` | 시험에 쓰는 스크립트(화면 찍기, 성능, 충돌) |
| `test/` | 브라우저 없이 도는 시험: 비행, 차, 충돌, 도로, 소리 |

설계는 `DESIGN.md`, 할 일은 `TODO.md`, 출처와 라이선스는 `CREDITS.md`에 있습니다. 전투기 모델이 비영리(CC BY-NC-SA) 라이선스라서 이 게임은 돈을 받지 않습니다.

지도 원본(위성 사진, 고도, 땅 종류, 도로, 건물)은 작게 줄여 `source/`에 넣었습니다. `python3 orbit/tools/keep.py load 작업폴더`를 실행하면 작업 폴더가 다시 만들어집니다. 오래 쉬었다가 이어서 작업하는 방법은 `HANDOVER.md`에 있습니다.
