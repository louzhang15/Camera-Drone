#include "../Ember/Learner.h"
#include <assert.h>
int main(){
 Learner model;
 float t[768],x[48];
 for(auto &v:t) v=21;
 assert(model.extract(t,x));
 assert(model.predict(x)==-1);
 for(int i=0;i<3;i++)model.train(0,x);
 for(int y=0;y<8;y++) for(int u=0;u<8;u++) t[y*32+u]+=10;
 assert(model.extract(t,x));
 for(int i=0;i<3;i++)model.train(1,x);
 assert(model.predict(x)==1);
 for(auto &v:t) v=25;
 assert(model.extract(t,x) && model.predict(x)==0);
 t[1]=NAN;
 assert(!model.extract(t,x));
}

