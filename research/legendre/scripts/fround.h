/* Force-included in every translation unit: set the IEEE rounding mode from env FROUND
   (up|down|zero) before main(). Used only for the rounding-sensitivity test. */
#include <fenv.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
__attribute__((constructor)) static void fround_init_(void){
  const char *m = getenv("FROUND"); if(!m) return;
  int mode = !strcmp(m,"up") ? FE_UPWARD : !strcmp(m,"down") ? FE_DOWNWARD : !strcmp(m,"zero") ? FE_TOWARDZERO : FE_TONEAREST;
  if (fesetround(mode)) { fprintf(stderr,"fesetround failed\n"); exit(2); }
  fprintf(stderr,"[fround] rounding mode set to %s\n", m);
}
