// quick check of the patched exact_ordered_meas against the Python reference values
#include <cstdio>
#define main rr3d_main
#include "/home/user/Runner/research/legendre/src/rr3d_mt.cpp"
#undef main
int main(){
  double t[][2][4]={{{0.20,0.15},{0.25,0.22}},{{0.30,0.25,0.20},{0.35,0.35,0.35}},{{0.2,0.1,0.1,0.05},{0.22,0.2,0.2,0.2}},{{0.3,0.2,0.15,0.12},{0.31,0.21,0.2,0.2}}};
  int ns[]={2,3,4,4}; double ref[]={0.45201744,0.059518797,0.27383171,0.0011689634};
  for(int k=0;k<4;k++){ double m=exact_ordered_meas(t[k][0],t[k][1],ns[k]); printf("%.8g ref %.8g ratio %.7f\n",m,ref[k],m/ref[k]); }
}
