#!/bin/bash
# usage: run_r.sh r N [extra sieve args after ztable: ADAPT ...]
set -e
S=/tmp/claude-0/s/085044399474/scratchpad
r=$1; N=$2; shift 2
T=$S/tables/t${r}_${N}.bin; Z=$S/tables/z${r}_${N}.bin
[ -f $T ] || $S/build/tablegen_v3_opt2 $r 2 $N 4 $T > /dev/null
[ -f $Z ] || $S/build/zeta_tablegen_v2_opt $r $N 4 $Z > /dev/null
HC=${HC:-200}; KD=${KD:-1}; BIN=${BIN:-rr3d_mt}
NTHREADS=${NTHREADS:-4} $S/build/$BIN $r 2 1 $HC $KD $T 6 1 1 1 $Z "$@"
