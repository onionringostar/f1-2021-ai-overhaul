// usage: fnvs keys.bin prefixes.txt segs.txt  -> prints matches "name"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static uint64_t *K; static size_t NK;
static int cmp(const void*a,const void*b){uint64_t x=*(uint64_t*)a,y=*(uint64_t*)b;return x<y?-1:x>y;}
static int has(uint64_t h){size_t lo=0,hi=NK;while(lo<hi){size_t m=(lo+hi)/2;if(K[m]<h)lo=m+1;else hi=m;}return lo<NK&&K[lo]==h;}
static uint64_t up(uint64_t h,const char*s){for(;*s;s++){h^=(unsigned char)*s;h*=1099511628211ULL;}return h;}
static char**rd(const char*f,size_t*n){FILE*F=fopen(f,"r");size_t cap=1024;char**v=malloc(cap*sizeof(char*));*n=0;char b[1024];
 while(fgets(b,1024,F)){b[strcspn(b,"\n")]=0;if(*n==cap){cap*=2;v=realloc(v,cap*sizeof(char*));}v[(*n)++]=strdup(b);}fclose(F);return v;}
int main(int c,char**a){FILE*F=fopen(a[1],"rb");fseek(F,0,2);NK=ftell(F)/8;fseek(F,0,0);K=malloc(NK*8);fread(K,8,NK,F);fclose(F);qsort(K,NK,8,cmp);
 size_t np,ns;char**P=rd(a[2],&np);char**S=rd(a[3],&ns);int maxn=atoi(a[4]);
 char num[16];
 for(size_t i=0;i<np;i++){uint64_t hp=up(14695981039346656037ULL,P[i]);uint64_t hd=up(hp,".");
  uint64_t hu=up(hp,"._");
  for(size_t j=0;j<ns;j++){uint64_t h=up(hd,S[j]); if(has(h))printf("%s.%s\n",P[i],S[j]);
    uint64_t h2=up(up(hu,S[j]),"_instancecount_"); if(has(h2))printf("%s._%s_instancecount_\n",P[i],S[j]);
    if(maxn){uint64_t h3=up(h,"_");for(int k=0;k<maxn;k++){sprintf(num,"%d",k);if(has(up(h3,num)))printf("%s.%s_%d\n",P[i],S[j],k);}}
  }}
 return 0;}
