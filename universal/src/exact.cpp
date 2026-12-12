// Deterministic average-reward policy iteration. Results do not rely on convergence
// of a numerical tolerance: an independent verifier checks every edge with integers.
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <numeric>
#include <vector>
using i64 = int64_t;
struct Value {
    int p=0, q=1;
    i64 h=0;
    int compare(const Value& z) const {
        i64 delta=i64(p)*z.q-i64(z.p)*q;
        return (delta>0)-(delta<0);
    }
    Value back(int r) const {return {p,q,h+q*r-p};}
};
extern "C" int mean(int n, int m, int B, const int* dest,const int* f,
                    int64_t* p,int64_t* q,int64_t* h, int8_t* pol) {
    if(n<1 || B<0 || m!=n*(B+1))return -1;
    std::vector<int> next0(m),next1(m);
    std::vector<Value> vals(m);
    std::vector<int> line,order(m,-1);
    line.reserve(m);
    for(int i=0;i<m;i++){
        int z=i/(B+1), u=i%(B+1);
        auto edge=[&](int b){
            int y=std::max(0,u+f[2*z+b]);
            return y<=B?dest[2*z+b]*(B+1)+y:-1;
        };
        next0[i]=edge(0);next1[i]=edge(1);
        if(next0[i]<0)return -2;
        pol[i]=(next1[i]>=0);
    }
    auto next=[&](int x){return pol[x]?next1[x]:next0[x];};
    for(int it=1;it<=20000;it++) {
        std::fill(order.begin(),order.end(),-1);
        for(int i=0;i<m;i++) {
            if(order[i]!=-1)continue;
            line.clear();int k=i;
            while(order[k]==-1) {
                order[k]=int(line.size());line.push_back(k);k=next(k);
            }
            if(order[k]>=0) {
                int at=order[k],total=0;
                for(int a=at;a<int(line.size());a++)total+=pol[line[a]];
                int count=int(line.size())-at,d=std::gcd(total,count);
                vals[k]={total/d,count/d,0};
            }
            for(auto j=line.rbegin();j!=line.rend();++j){
                int v=*j;
                vals[v]=vals[next(v)].back(pol[v]);
                order[v]=-2;
            }
        }
        int changed=0;
        for(int i=0;i<m;i++){
            if(next1[i]<0)continue;
            int b=1-pol[i];
            auto w=vals[b?next1[i]:next0[i]].back(b);
            int cmp=w.compare(vals[i]);
            if(cmp>0 || (!cmp && w.h>vals[i].h)){
                pol[i]=b;changed++;
            }
        }
        if(!changed) {
            for(int i=0;i<m;i++){p[i]=vals[i].p;q[i]=vals[i].q;h[i]=vals[i].h;}
            return it;
        }
    }
    return -3;
}
