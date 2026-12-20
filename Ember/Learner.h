#pragma once
#include <math.h>
#include <stdint.h>

// Online nearest-centroid classifier for a fixed bench scene.
struct Learner {
  static constexpr int N = 48;
  float mean[2][N] = {};
  unsigned count[2] = {};

  static bool extract(const float *t, float *x) {
    float avg=0;
    for(int i=0;i<768;i++){
      if(!isfinite(t[i]) || t[i]<-40 || t[i]>300) return false;
      avg+=t[i]/768;
    }
    for(int j=0;j<N;j++){
      float sum=0;
      for(int y=0;y<4;y++) for(int u=0;u<4;u++)
        sum+=t[(j/8*4+y)*32+j%8*4+u];
      x[j]=sum/16-avg;
    }
    return true;
  }
  void train(int label,const float *x) {
    ++count[label];
    for(int i=0;i<N;i++) mean[label][i]+=(x[i]-mean[label][i])/count[label];
  }
  int predict(const float *x) const {
    if(count[0]<3 || count[1]<3) return -1;
    float d[2]={};
    for(int k=0;k<2;k++) for(int i=0;i<N;i++){
      float e=x[i]-mean[k][i];
      d[k]+=e*e;
    }
    if(fabsf(d[0]-d[1])<0.2f*(d[0]+d[1])+0.001f) return -1;
    return d[1]<d[0];
  }
};
