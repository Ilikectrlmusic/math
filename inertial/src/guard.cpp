// Exact-arithmetic argument in the paper. This implementation uses IEEE double precision.
#include <algorithm>
#include <cmath>
#include <vector>
struct Mat {
    double a,b,c,d;
    Mat operator*(Mat x) const {
        return {a*x.a+b*x.c,a*x.b+b*x.d,c*x.a+d*x.c,c*x.b+d*x.d};
    }
    double norm() const {
        return 0.5*(std::hypot(a+d,b-c)+std::hypot(a-d,b+c));
    }
    double colnorm() const {
        return std::max(std::abs(a)+std::abs(c),std::abs(b)+std::abs(d));
    }
};
#ifndef LOCAL
#define LOCAL 1.5
#endif
const Mat eye={1.,0.,0.,1.};
struct Plant {
    Mat A[2],P,H,B;
    double C,end,limit;
    std::vector<Mat> uf,free_suffix,forced_suffix;
    Plant(const double *v,double g,int s,int r,double average){
        double a=v[0],b=v[1],c=v[2],u=std::sqrt(b*c),t=std::sqrt(b/c);
        double m=a+u,mu=m/g;
        C=(b+c)/(2*u);
        A[0]={a/g,c/g,b/g,a/g};
        A[1]={c/g,a/g,a/g,b/g};
        P={0.5,0.5/t,0.5*t,0.5};
        // H maps the weighted coefficient l1 coordinates to canonical Euclidean coordinates.
        H={1,1/(2*C),t,-t/(2*C)};
        B={0.5,0.5/t,C,-C/t};
        end=C/(mu*mu);
        limit=std::pow(mu,r-average);
        uf.resize(r+1);uf[0]=eye;
        for(int i=1;i<=r;i++)uf[i]=A[0]*uf[i-1];
        free_suffix.resize(s);forced_suffix.resize(r);reset();
    }
    void reset(){
        std::fill(free_suffix.begin(),free_suffix.end(),eye);
    }
    void addfree(int i,int sw){
        for(int j=0;j<=i;j++)free_suffix[j]=A[sw]*free_suffix[j];
    }
    bool check(int i,int r,int reduction){
        const Mat &S=A[1];
        Mat next=uf[r-i-1]*S;
        if(reduction%10!=1){
            for(int j=0;j<=i;j++){
                Mat M=(j==i)?S:S*forced_suffix[j];
                if(M.norm()>LOCAL*C || (P*M).norm()>LOCAL*C)return false;
            }
        }
        Mat block=B*next*free_suffix[0]*H;
        double rating=(reduction>=10)?block.colnorm():block.a;
        if(reduction%10!=2 && rating>limit)return false;
        if(reduction%10!=3){
            for(auto v:free_suffix)if((next*v).norm()>end)return false;
        }
        return true;
    }
    void addforce(int i,int sw){
        for(int j=0;j<i;j++)forced_suffix[j]=A[sw]*forced_suffix[j];
        forced_suffix[i]=A[sw];
        for(auto &v:free_suffix)v=A[sw]*v;
    }
};
// Each block accepts s requests then employs a certified repeat continuation.
// code 0 is the full policy. Codes 1 to 3 are ablations without the stated guarantee.
extern "C" int execute(int n,int T,int s,int count,const int *rs,double average,int modes,
                      const double *abc,double g,int reduction,const signed char *x,signed char *y){
    int lengths=*std::max_element(rs,rs+count);
    for(int b=0;b<n;b++){
        int t=0,last=0;
        for(int j=0;j<count && t<T;j++){
            int r=rs[j];
            if(r<1||s<1||r>lengths)return 1;
            std::vector<Plant> plants;
            for(int i=0;i<modes;i++)plants.emplace_back(abc+3*i,g,s,r,average);
            for(int i=0;i<s && t<T;i++,t++){
                int k=T*b+t;
                int bit=(x[k]==2)?1-last:x[k]; // 2 only for the lag-witness simulator
                for(auto &z:plants)z.addfree(i,bit!=last);
                last=bit;y[k]=bit;
            }
            for(int i=0;i<r && t<T;i++,t++){
                int k=T*b+t;
                bool sw=(last!=x[k]);
                if(sw)for(auto &z:plants)if(!z.check(i,r,reduction)){sw=false;break;}
                for(auto &z:plants)z.addforce(i,sw);
                if(sw)last=1-last;
                y[k]=last;
            }
        }
        if(t!=T)return 2;
    }
    return 0;
}


// Common robust benchmark. Test every suffix, not just the product from frame zero.
// A suffix of norm <=1 can be removed: its future continuations are bounded by
// those of the new suffix starting at this time (submultiplicativity).
extern "C" void rolling(int n,int T,int modes,const double *abc,double g,
                        const signed char *x,signed char *y){
    std::vector<Plant> p;
    for(int j=0;j<modes;j++)p.emplace_back(abc+3*j,g,1,1,1.);
    for(int j=0;j<n;j++){
        int last=0;
        for(auto &z:p)z.free_suffix.clear();
        for(int i=0;i<T;i++){
            int k=T*j+i;bool accept=x[k]!=last;
            for(auto &z:p)z.free_suffix.push_back(eye);
            if(accept)for(auto &z:p){
                for(auto b:z.free_suffix){
                    Mat H=z.A[1]*b;
                    if(H.norm()>LOCAL*z.C || (z.P*H).norm()>LOCAL*z.C){accept=false;break;}
                }
                if(!accept)break;
            }
            for(auto &z:p){
                int idx=0;
                for(auto b:z.free_suffix){
                    Mat H=z.A[accept]*b;
                    if(H.norm()>1.)z.free_suffix[idx++]=H;
                }
                z.free_suffix.resize(idx);
            }
            last=accept?1-last:last;y[k]=last;
        }
    }
}
