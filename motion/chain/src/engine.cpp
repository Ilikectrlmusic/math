// Fast proposal generator for bounded affine games. Acceptance is performed
// by a distinct Python rational checker. A zero result is NOT an impossibility proof.
#include <algorithm>
#include <array>
#include <cstdint>
#include <vector>
#include <limits>
using std::min;
using std::max;
using std::vector;
using Code=std::uint64_t;
constexpr int N=20, R=4;
constexpr double inf=std::numeric_limits<double>::infinity();

struct Line {
    double a,b;
    Line after(Line f) const { return {a*f.a, a*f.b+b}; }
    double apply(double x) const { return a*x+b; }
    double inverse(double y) const { return (y-b)/a; }
};
struct Box {
    double lo=-inf, hi=inf;
    void meet(Box b){ lo=max(lo,b.lo); hi=min(hi,b.hi); }
    bool contains(Box b) const { return lo<=b.lo && hi>=b.hi; }
    bool open() const { return lo<hi; }
};
struct Result {
    Box left,right;
    Code order;
    bool dominates(const Result &b) const {
        return left.contains(b.left) && right.contains(b.right);
    }
};
struct Cache {
    unsigned epoch=0;
    vector<Result> list;
    void add(const Result &x) {
        for(const auto& a:list)if(a.dominates(x))return;
        for(size_t k=0;k<list.size();) {
            if(x.dominates(list[k])) {list[k]=list.back();list.pop_back();}
            else ++k;
        }
        list.push_back(x);
    }
};

struct Engine {
    int n;
    unsigned epoch=0;
    Line f[N+2], path[N+2][N+2];
    Box loop[N+2][N+2], bounds[N+2];
    Cache memo[N+2][N+2][R+1][2];
    vector<Result> empty, unit={{Box{},Box{},0}};
    void prepare(int word,int len,const double *par) {
        n=len;
        ++epoch;
        for (int i=1;i<=n;++i){
            const double* p=par+(i-1)*6;
            int b=2*((word>>(i-1))&1);
            f[i]={p[b],p[b+1]};
            bounds[i]={p[4],p[5]};
        }
        for (int i=1;i<=n;++i){
            for(int dir:{-1,1}){
                Line g{1,0};
                for(int j=i+dir;j>=1 && j<=n;j+=dir) {
                    g=f[j-dir].after(g);
                    path[i][j]=g;
                }
            }
        }
        for (int i=1;i<=n;++i)for(int j=i+1;j<=n;++j) {
            Line g=path[j][i].after(path[i][j]);
            if(g.a<1)loop[i][j]={g.b/(1-g.a),inf};
            else if(g.a>1)loop[i][j]={-inf,g.b/(1-g.a)};
            else loop[i][j]=g.b<0?Box{}:Box{inf,-inf};
        }
    }
    Box send(Box b,int from,int to) const {
        return {path[from][to].apply(b.lo),path[to][from].inverse(b.hi)};
    }
    const vector<Result>& solve(int i,int j,int r,bool tie=false){
        if(j==i+1)return unit;
        if(r<1)return empty;
        Cache &cache=memo[i][j][r][tie];
        if(cache.epoch==epoch)return cache.list;
        cache.epoch=epoch;
        cache.list.clear();
        bool root=(i==0 && j==n+1);
        for(int k=i+1;k<j;++k) {
            const auto& left=solve(i,k,r-1);
            if (left.empty())continue;
            const auto& right=solve(k,j,r,true);
            for(const Result& l:left)for(const Result& h:right){
                Box act=bounds[k];
                act.meet(l.right);
                act.meet(h.left);
                if(!act.open())continue;
                Box a=l.left,b=h.right;
                if(i>0){
                    a.meet(send(act,k,i));
                    if(tie)a.meet(loop[i][k]);
                    if(!a.open())continue;
                }
                if(j<=n){
                    b.meet(send(act,k,j));
                    if(!b.open())continue;
                }
                Code o=l.order | h.order | (Code(r)<<((k-1)*3));
                cache.add({a,b,o});
                if(root)return cache.list;
            }
        }
        if (tie)for(const auto& p:solve(i,j,r-1,false))cache.add(p);
        return cache.list;
    }
};

extern "C" int propose(int n,int r,const double *params,int count,const int *words,Code *result,int stop){
    if(n<2 || n>N || r<1 || r>R || count<0)return -1;
    Engine machine;
    int fail=0;
    for(int i=0;i<count;++i){
        machine.prepare(words[i],n,params);
        const auto &plans=machine.solve(0,n+1,r);
        if(plans.empty()) {
            result[i]=0;
            ++fail;
            if(stop)break;
        } else result[i]=plans[0].order;
    }
    return fail;
}
