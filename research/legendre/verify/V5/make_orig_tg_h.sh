#!/bin/sh
# orig_tg.h: the original src/tablegen_flags.cpp (md5 dd9658a55d3752976ca7ff2b649816b9) without includes and main, in namespace orig.
# Used only for the LP-feasibility gate in ivtg.cpp.
S=${1:-src/tablegen_flags.cpp}
{ echo 'namespace orig {'; grep -v '^#include' "$S" | sed '/^int main(/,$d'; echo '}'; } > orig_tg.h
