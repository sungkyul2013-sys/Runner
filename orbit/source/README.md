# 지도 원본 (줄여서 담은 것)

`python3 orbit/tools/keep.py load 작업폴더`로 풀어 씁니다. 높이는 5 cm, 좌표는 1 mm까지 남고, 위성 사진은 WebP로 줄였습니다. `index.json`이 목록입니다.

| 이름 | 내용 | 출처와 라이선스 |
|---|---|---|
| `s2_*` | 위성 사진(빨강, 초록, 파랑, 10 m) | Copernicus Sentinel-2, ESA WorldCover 2021 합성본, CC BY 4.0. Contains modified Copernicus Sentinel data |
| `lc_*` | 땅 종류(10 m) | ESA WorldCover 10 m 2021 v200, CC BY 4.0 |
| `dem_*`, `cut_*` | 높이와, 건물·나무를 뺀 땅과의 차이(30 m) | Copernicus DEM GLO-30, © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA; all rights reserved |
| `hgrid.*` | 위 자료로 만든 게임의 높이와 물 | 위와 같음 |
| `road_*`, `net.*`, `aside.*` | 도로와, 높이를 푼 게임의 도로망 | Overture Maps Foundation, © OpenStreetMap contributors, ODbL 1.0 |
| `bx_*`, `plain/bn_*` | 건물 | Overture Maps Foundation, © OpenStreetMap contributors, ODbL 1.0 |
