/* Local search for an additive goods instance with no EFX allocation.
   EFX here (ProofAtlas #411 wording): for all agents i != j and every good g in X_j,
   v_i(X_i) >= v_i(X_j) - v_i(g). Zero values are allowed, so a zero-valued good in X_j
   forces v_i(X_i) >= v_i(X_j).
   score(v) = min over complete allocations of the largest EFX violation; a positive score
   means no EFX allocation exists. Exact integer arithmetic throughout.
   usage: efxsearch n m V iters seed                                                       */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define MAXN 6
#define MAXM 12
int n,m,V; int v[MAXN][MAXM];
static unsigned long long rs;
static unsigned rnd(void){ rs^=rs<<13; rs^=rs>>7; rs^=rs<<17; return (unsigned)(rs>>11); }
/* returns min over allocations of max violation; also stores a best allocation */
long efxcount;
long score(int *bestalloc){
  efxcount=0;
  int a[MAXM]; memset(a,0,sizeof a);
  long best=1L<<60;
  long total=1; for(int g=0;g<m;g++) total*=n;
  for(long t=0;t<total;t++){
    long x=t; for(int g=0;g<m;g++){ a[g]=x%n; x/=n; }
    long S[MAXN][MAXN]; int mn[MAXN][MAXN]; int cnt[MAXN];
    for(int i=0;i<n;i++){cnt[i]=0; for(int j=0;j<n;j++){S[i][j]=0; mn[i][j]=1<<30;}}
    for(int g=0;g<m;g++){ int j=a[g]; cnt[j]++; for(int i=0;i<n;i++){ S[i][j]+=v[i][g]; if(v[i][g]<mn[i][j]) mn[i][j]=v[i][g]; } }
    long worst=-(1L<<60);
    for(int i=0;i<n && !(worst>0 && worst>=best);i++) for(int j=0;j<n;j++){ if(i==j||cnt[j]==0) continue;
      long viol=S[i][j]-mn[i][j]-S[i][i]; if(viol>worst) worst=viol; }
    if(worst<=0) efxcount++;
    if(worst<best){ best=worst; if(bestalloc) memcpy(bestalloc,a,sizeof(int)*m); }
  }
  return best;
}
int main(int argc,char**argv){
  n=atoi(argv[1]); m=atoi(argv[2]); V=atoi(argv[3]); long iters=atol(argv[4]); rs=atoll(argv[5])*2654435761ULL+12345;
  for(int i=0;i<n;i++) for(int g=0;g<m;g++) v[i][g]=rnd()%(V+1);
  if(argc>6){ FILE*f=fopen(argv[6],"r"); for(int i=0;i<n;i++) for(int g=0;g<m;g++) if(fscanf(f,"%d",&v[i][g])!=1) return 2; fclose(f);} 
  long cur=score(NULL), curc=efxcount, record=cur, recc=curc; int alloc[MAXM];
  for(long it=0;it<iters;it++){
    int i=rnd()%n, g=rnd()%m, old=v[i][g];
    int nv = (rnd()%3==0) ? (int)(rnd()%(V+1)) : old + (int)(rnd()%7) - 3;
    if(nv<0) nv=0; if(nv>V) nv=V; if(nv==old) continue;
    v[i][g]=nv; long s=score(NULL); long sc=efxcount;
    int better = (s>0&&cur<=0) || (s>0&&s>=cur) || (s<=0&&cur<=0&&(sc<curc||(sc==curc&&s>=cur)));
    if(better || (rnd()%1000)<3){ cur=s; curc=sc; } else v[i][g]=old;
    if(cur>record||(cur<=0&&curc<recc)){ record=cur; recc=curc; printf("REC score=%ld efx=%ld v=",cur,curc); for(int a=0;a<n;a++) for(int b=0;b<m;b++) printf("%d ",v[a][b]); printf("\n"); fflush(stdout);} 
    if(cur>0){ score(alloc); printf("FOUND score=%ld\n",cur);
      for(int a=0;a<n;a++){ for(int b=0;b<m;b++) printf("%d ",v[a][b]); printf("\n"); } fflush(stdout); return 0; }
    if(it%2000==0){ printf("it=%ld cur=%ld efx=%ld rec=%ld recefx=%ld\n",it,cur,curc,record,recc); fflush(stdout); }
  }
  printf("END record=%ld\n",record);
  for(int a=0;a<n;a++){ for(int b=0;b<m;b++) printf("%d ",v[a][b]); printf("\n"); }
  return 0;
}
