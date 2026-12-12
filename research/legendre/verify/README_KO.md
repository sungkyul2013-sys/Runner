# 독립 검증 V1, V5, V6 의 도구와 결과

`R048_PROOF_KO.md` 의 r = 0.048 결과 (심사를 거치지 않은 조건부 컴퓨터 보조 결과) 에 대한 독립 검사의 소스와 실행 기록입니다.
결과를 증명했다는 뜻이 아닙니다. 세 과제는 `VERIFY_REMAINING_KO.md` 의 지시서대로 다른 AI 에이전트가 2026-12-12 에 했습니다.
판정과 찾은 문제는 각 폴더의 `RESULT.md` 에 있고, 보고서에서의 반영은 부록 G.7 입니다.

| 폴더 | 과제 | 판정 |
|---|---|---|
| `V1/` | 인증서 독립 검사기 | 첫 실행판 `chk.cpp`: 실패 0 (표 칸 경계 10⁻¹⁵ 허용과 EPS/2), 손실 상한 합 0.9346492908. 명세 7장대로 고친 `chk2.cpp`: 확인하지 못한 판정 10건 (상자 7개), 손실 상한 합 0.9346492959 (1.5절) |
| `V5/` | 표 생성기의 구간 산술 | GM 표, 제타 표 (`ZT1=1`) 모두 원래 표와 바이트 단위로 같음 |
| `V6/` | 부록 D 독립 검토 | 치명적 오류 0, 고칠 빈틈 2, 작은 지적 13 |

아래 명령은 모두 `research/legendre` 에서 실행합니다. 빌드한 실행 파일과 큰 출력은 `build/` 처럼 따로 만든 폴더에 두고 커밋하지 않습니다.

## 0. 준비: 표와 인증서

V1 과 V5 는 N = 2000 표를 씁니다. V1 은 인증서도 씁니다. 크기 때문에 저장소에 넣지 않았으므로 아래 명령으로 만듭니다.

| 파일 | 만드는 명령 | 기대값 |
|---|---|---|
| `t048_2000.bin` (GM 표) | 보고서 12장 (`TG_DEPTH=9 TG_SPLIT58=1 ./tablegen_flags 0.048 2 2000 4 t048_2000.bin`) | md5 `b6b493bdd713d9081c7dcdb4e611dcf6`, 4,004,017 바이트 |
| `z048_2000.bin` (제타 표) | 보고서 12장 (`./zeta_tablegen 0.048 2000 4 z048_2000.bin`) | md5 `71342959de242fcc0f6218cc72439d92`, 4,004,017 바이트 |
| `cert048.txt.gz` (인증서) | `CERT_SPEC_KO.md` 1장 | 16,051,848 줄, 내용 지문 `514c97e8020137cc55a2c2520974ca35` (`CERT_SPEC_KO.md` 8장). gzip 크기와 푼 크기는 머리줄의 표 경로에 따라 달라짐 |

넣지 않은 다른 출력도 md5 와 만드는 명령만 적습니다.

| 파일 | 만드는 명령 | 크기, md5 |
|---|---|---|
| `V1/out_ttol0/fails.tsv` | 1.2절의 `TTOLV=0` 실행 | 604,115 바이트, `1e6991249c1c2bd7d9ae761346cad93b` |
| `V1/mine_perbox.txt` | 1.3절의 `fp.py` | 192,446 바이트, `0330527af5c2e028c9a3edc63915d387` |
| V5 의 `it048_2000.bin`, `iz048_2000.bin` | 2.2절 | 위 표의 두 원래 표와 같음 |

## 1. V1 인증서 검사기

이 절의 소스와 기록은 V1 의 첫 실행판 (2026-12-12) 입니다. 이 실행은 `CERT_SPEC_KO.md` 7장의 좌표 규칙 (격자점 맞춤, EPS/2) 을 정하기 전에
했고, 검사기의 표 칸 경계 허용 (기본 10⁻¹⁵) 과 EPS/2 완화가 그 규칙과 같은 판정이라는 것은 `V1/RESULT.md` 4절에 있습니다.
정한 규칙대로 고친 검사기와 그 결과는 1.5절에 있습니다.

### 1.1 빌드

```
mkdir -p build
g++ -O2 -march=native -ffp-contract=off -std=c++17 -pthread -o build/chk verify/V1/chk.cpp -lz
```

zlib 개발 파일이 필요합니다.

### 1.2 실행

```
./build/chk cert048.txt.gz t048_2000.bin z048_2000.bin build/out_full 3            # 표 칸 경계 허용 10⁻¹⁵ (기본)
TTOLV=0 ./build/chk cert048.txt.gz t048_2000.bin z048_2000.bin build/out_ttol0 3   # 허용 없이
```

- 인자: 인증서, GM 표, 제타 표, 출력 폴더, 스레드 수, (선택) 상자 번호 목록 파일.
- 출력 폴더에 `summary.txt`, `run.log`, `gaps.tsv`, `fails.tsv`, `perbox.tsv.gz` 를 씁니다.
- 기대값 (`run.log` 의 마지막 줄).
  - 기본: `TOTAL 0.9346492908 TE 0.9491520591 fails 0 relax 337384 fallback 0.0000000000 gaps 338` (기록: `V1/out_full/`)
  - `TTOLV=0`: `TOTAL 0.9346492908 TE 0.9491520591 fails 3016 relax 334375 fallback 0.0195377754 gaps 338` (기록: `V1/out_ttol0/`, `fails.tsv` 는 0장)
- `summary.txt` 의 "T-box grid: matched 2438, missing 898" 줄은 검사기 안의 격자 구성 버그이며 뜻이 없습니다 (`V1/RESULT.md` 3.1절). 덮기는 1.3절의 `tgrid.py` 로 확인합니다.

### 1.3 보조 스크립트

```
python3 -I verify/V1/tgrid.py cert048.txt.gz                                        # T 상자 덮기의 정확한 유리수 검사
python3 -I verify/V1/fp.py results/cert048_perbox.txt.gz cert048.txt.gz           # 상자별 지문 대조, mine_perbox.txt 를 씀
```

- `tgrid.py` 기대값: 덮이지 않은 틈 103곳 (최대 폭 6.94·10⁻¹⁸), 두 번 이상 덮인 칸 924곳, 최소 a2 = r, 최대 a1 = 1/2 (`V1/RESULT.md` 3.1절).
- `fp.py` 기대값: `V1/fp.out` (상자별 md5 3336개 모두 같음, TE 합 0.9491520591). 끝의 두 `digest` 줄은 내용 지문의 정의를 추측해 본 값이고
  514c97… 와 다릅니다. 내용 지문의 정의는 그 뒤 `CERT_SPEC_KO.md` 8장에 적었습니다.
- 두 스크립트는 받은 그대로이고, 파일 경로만 명령줄 인자로 바꿨습니다.

### 1.4 인증서를 다시 만든 기록

`V1/sieve_run.out`: V1 이 인증서를 다시 만든 체 프로그램의 출력 (`LOSS=0.949152 [n2=0.278826 n4=0.655136 n6=0.015189 n8=0.000000]`, 1856초).

### 1.5 명세 7장대로 고친 검사기 (`V1/chk2.cpp`, 2026-12-12, 과제 A)

`CERT_SPEC_KO.md` 7장 (b9f5f1e 판) 의 규칙 (격자점 맞춤, EPS/2, 닫힌 칸, 틈 넓히기), 5.2절의 HB 절차, 4.3절, 8장의 지문대로 다시 짠 검사기입니다.
첫 실행판처럼 체 소스와 `cert_read.py` 는 보지 않았습니다. 결과와 해석은 보고서 부록 G.7 의 과제 A 항목에 있습니다.

```
g++ -O2 -march=native -ffp-contract=off -std=c++17 -pthread -o build/chk2 verify/V1/chk2.cpp -lz -lcrypto -lquadmath
mkdir -p build/out_chk2
./build/chk2 cert048.txt.gz t048_2000.bin z048_2000.bin build/out_chk2 3
```

- zlib, OpenSSL (md5), libquadmath 이 필요합니다. 인자는 1.2절과 같습니다. 출력 폴더는 미리 만들어야 합니다.
- 출력: `summary.txt`, `fails.tsv`, `gaps.tsv` (틈마다 상자, 위치, 닿은 조각, 끝점, 폭, 처리), `perbox.tsv`, `boxmd5.txt` (상자 지문). 진행 상황은 표준 오류로 나옵니다.
- 기대값 (표준 오류의 마지막 줄): `TOTAL 0.9346492959 TE 0.9491520591 fails 10 fallback 0.0000005539 gaps 24021 digest 514c97e8020137cc55a2c2520974ca35`
  (기록: `V1/out_chk2/`. `gaps.tsv`, `perbox.tsv` 는 gzip 으로 넣음).
- 환경 변수 (모두 비교용이고 기본은 꺼짐): `DROP=1` 은 상한이 EPS 이하인 HB 조각을 뺍니다 (프로그램의 동작. 결과는 같음). `NOHB=1` 은 HB 판정을 끕니다.
  `CELLTOL=t` 는 표 질의를 1/2000 단위로 t 만큼 줄이는 진단이며 명세의 규칙이 아닙니다 (`summary.txt` 에 그것으로만 통과한 질의 수를 적음).

## 2. V5 표 생성기의 구간 산술

### 2.1 빌드

`ivtg.cpp` 는 원래 GM 생성기에서 main 과 include 를 뺀 `orig_tg.h` 를 씁니다 (LP 실현 가능성 필터만. `V5/RESULT.md` 1.3절).

```
mkdir -p build
git show 26cd99e:research/legendre/src/tablegen_flags.cpp > build/tablegen_flags_v5.cpp   # V5 가 쓴 판, md5 dd9658a55d3752976ca7ff2b649816b9
sh verify/V5/make_orig_tg_h.sh build/tablegen_flags_v5.cpp && mv orig_tg.h build/
g++ -O2 -march=native -frounding-math -ffp-contract=off -std=c++17 -pthread -Ibuild -o build/ivtg verify/V5/ivtg.cpp
g++ -O2 -march=native -frounding-math -ffp-contract=off -std=c++17 -pthread -o build/ivzeta verify/V5/ivzeta.cpp
g++ -O2 -frounding-math -ffp-contract=off -std=c++17 -o build/ivtest verify/V5/ivtest.cpp && ./build/ivtest   # 마지막 줄 ok=1
```

### 2.2 실행 (N = 2000)

```
TG_DEPTH=9 TG_SPLIT58=1 ./build/ivtg 0.048 2 2000 4 build/it048_2000.bin   # 4 스레드 1836초
./build/ivzeta 0.048 2000 4 build/iz048_2000.bin                           # 4 스레드 1750초 (ZT1=1 이 들어 있음)
cmp build/it048_2000.bin t048_2000.bin && cmp build/iz048_2000.bin z048_2000.bin
```

- 기대값 (`V5/ivtg_2000.log`, `V5/ivzeta_2000.log`): GM `certified=123172 extra=958 lp_pass=127016 wmax_ceil_diffs=0`,
  제타 `certified=854798 extra=0 fastpass=826043`. 두 표 모두 0장의 원래 표와 바이트 단위로 같습니다.
- `ivzeta` 는 r = 0.048 만 받고, `NO_WATT_BCR`, `NO_DI` 스위치는 받지 않습니다.

### 2.3 작은 N 의 대조

```
g++ -O2 -march=native -ffp-contract=off -pthread -o build/tablegen_flags src/tablegen_flags.cpp
g++ -O2 -march=native -ffp-contract=off -pthread -o build/zeta_tablegen_flags src/zeta_tablegen_flags.cpp
cd build
TG_DEPTH=9 TG_SPLIT58=1 ./tablegen_flags 0.048 2 100 4 t100.bin; TG_DEPTH=9 TG_SPLIT58=1 ./ivtg 0.048 2 100 4 it100.bin; cmp t100.bin it100.bin
ZT1=1 ./zeta_tablegen_flags 0.048 100 4 z100.bin; ./ivzeta 0.048 100 4 iz100.bin; cmp z100.bin iz100.bin
```

N = 40 도 같은 명령입니다. 2026-12-12 에 이 저장소의 소스로 다시 빌드해 N = 40, 100 의 네 쌍이 모두 같음을 확인했습니다 (`V5/smoke_N40_N100.txt`).
N = 40 의 GM 표는 인증 칸이 0이라 대조의 뜻이 작습니다.

## 3. V6 부록 D 검토

```
python3 -I scripts/d2check.py 0.40675,0.408,0.14925,0.1505,0.14806,0.14928,0,0.048 \
                              0.40675,0.408,0.14925,0.1505,0.14928,0.1505,0,0.048   # 보고서 9.5절, 상자 2436 의 두 조각
python3 -I verify/V6/scripts/v6_omega_weights.py    # mpmath 필요
python3 -I verify/V6/scripts/v6_bside_mc.py         # numpy 필요 (난수 씨앗 12345)
python3 -I verify/V6/scripts/v6_lemmaD6_sieve.py    # numpy 필요
```

V6 의 세 스크립트는 인자가 없습니다. 기대값은 `V6/RESULT.md` 의 "수치 검사 결과" 표입니다 (예: 상자 2436 의 두 조각 비 1.0174, 1.0177, ω 분해의 최대 차 10⁻³¹,
몬테카를로 비 0.9986–1.0006).
