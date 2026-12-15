// Continuous two-link EL dynamics with a held vector at each actuator.
// Integrate deviations from the nominal cruise. This avoids subtracting large angles.
#include <algorithm>
#include <array>
#include <cstdint>
#include <cmath>
#include <limits>
#include <vector>
using std::abs;using std::max;using std::min;
struct Z{
    double x=0,y=0;
    Z operator+(Z u)const{return {x+u.x,y+u.y};}
    Z operator-(Z u)const{return {x-u.x,y-u.y};}
    Z operator*(double a)const{return {x*a,y*a};}
    double size()const{return max(abs(x),abs(y));}
};
struct State{
    Z q,v;
    State operator+(State s)const{return {q+s.q,v+s.v};}
    State operator*(double a)const{return {q*a,v*a};}
};
struct Mat{
    double a,b,c;
    Z apply(Z z)const{return {a*z.x+b*z.y,b*z.x+c*z.y};}
    Z solve(Z z)const{double k=1/(a*c-b*b);return {(c*z.x-b*z.y)*k,(a*z.y-b*z.x)*k};}
};
struct Ref{Z q,v,a,j;};
struct Data{Mat M;Z bias;};
struct Load{Data d;Z tau,dtau,A;};
struct Arm{
    double a,b,c,d,e,g;
    Data dyn(Z q,Z v)const{
        double x=c*std::cos(q.y),y=c*std::sin(q.y),g2=e*g*std::cos(q.x+q.y);
        return {{a+b+2*x,b+x,b},{-y*(2*v.x*v.y+v.y*v.y)+g*d*std::cos(q.x)+g2,y*v.x*v.x+g2}};
    }
    Load along(Ref w)const{
        Z q=w.q,v=w.v,ac=w.a;
        Data D=dyn(q,v);
        double s=c*std::sin(q.y),sd=c*std::cos(q.y)*v.y,xd=-s*v.y;
        Mat Md={2*xd,xd,0};
        double gd=-e*g*std::sin(q.x+q.y)*(v.x+v.y);
        Z db={-sd*(2*v.x*v.y+v.y*v.y)-s*(2*ac.x*v.y+2*v.x*ac.y+2*v.y*ac.y)
               -d*g*std::sin(q.x)*v.x+gd,sd*v.x*v.x+2*s*v.x*ac.x+gd};
        Z tau=D.M.apply(ac)+D.bias,dtau=Md.apply(ac)+D.M.apply(w.j)+db;
        return {D,tau,dtau,D.M.solve(dtau)};
    }
};
struct Cell{
    Z Q,V,B0,B1;
    double start,H;
    Ref perturbation(double s)const{
        // C1 cubic offset with zero endpoint position. q*(t)=Q+Vt.
        double s2=s*s,s3=s*s2;
        return {(B0*(s3-2*s2+s)+B1*(s3-s2))*(-H*H*H/12),
                (B0*(3*s2-4*s+1)+B1*(3*s2-2*s))*(-H*H/12),
                (B0*(6*s-4)+B1*(6*s-2))*(-H/12),(B0+B1)*(-.5)};
    }
    Ref ref(double s)const{
        Ref R=perturbation(s);
        R.q=R.q+Q+V*(start+H*s); R.v=R.v+V;
        return R;
    }
};
State rhs(const Arm&a,State X,Z u,Z nominal,Z vel){
    Data d=a.dyn(nominal+X.q,vel+X.v);
    return {X.v,d.M.solve(u-d.bias)};
}
void advance(const Arm&a,State&X,Z u,Z Q,Z V,double t,double dt){
    Z q=Q+V*t,half=V*(dt*.5);
    State k1=rhs(a,X,u,q,V);
    State k2=rhs(a,X+k1*(.5*dt),u,q+half,V);
    State k3=rhs(a,X+k2*(.5*dt),u,q+half,V);
    State k4=rhs(a,X+k3*dt,u,q+half*2,V);
    X=X+(k1+k2*2+k3*2+k4)*(dt/6);
}
// Nominal quadratic velocity error on a cell: (1-s)*u+s*v+6*s*(1-s)*b.
double peak_quad(double u, double v, double b) {
    double best=max(abs(u),abs(v));
    if(b!=0){
        double z=(v-u+6*b)/(12*b);
        if(z>0 && z<1)best=max(best,abs((1-z)*u+z*v+6*z*(1-z)*b));
    }
    return best;
}
// Synthetic bounded velocity reading errors indexed by local sample number.
static double unit(uint64_t key) {
    key+=0x9e3779b97f4a7c15ULL;
    key=(key^(key>>30))*0xbf58476d1ce4e5b9ULL;
    key=(key^(key>>27))*0x94d049bb133111ebULL;
    key^=key>>31;
    return 2.*static_cast<double>(key>>11)*0x1.0p-53 - 1.;
}
// Coordinatewise projection onto an interior velocity tube (policy 6).
static Z clipped(Z x, double cap){
    return {std::clamp(x.x,-cap,cap),std::clamp(x.y,-cap,cap)};
}
struct Event{double s,dt,base;int arm;};
extern "C" int forward(int N,const double* par,const double* cfg,int K,const double* knots,
    const double* share,int mode,int cuts,int policy,double* total,double* trace, const double* actual, const double* initial){
    if(N<2||N>24||cuts<1||K<1)return 1;
    const Z Q={cfg[0],cfg[1]},V={cfg[2],cfg[3]};
    double g=cfg[4],T=cfg[5],eps=cfg[6],eta=cfg[7],floor=cfg[8],lambda=cfg[9],H=T/K;
    std::vector<Arm> arm,plant;std::vector<State> x(N);
    std::vector<Z> u(N),load_offset(N),last_m(N);
    std::vector<Mat> prevM(N); std::vector<double> prevDt(N,0.);
    auto error=[&](int ix, double index) {
        uint64_t key=uint64_t(cfg[11])*100000000003ULL+ix*10000003ULL+2*uint64_t(index);
        return Z{cfg[10]*unit(key),cfg[10]*unit(key+1)};
    };
    auto qerror=[&](int ix, double index) {
        if(cfg[12]==0)return Z{};
        uint64_t key=uint64_t(cfg[11])*100000000003ULL+ix*10000003ULL+2*uint64_t(index)+987654321ULL;
        return Z{cfg[12]*unit(key),cfg[12]*unit(key+1)};
    };
    std::vector<double> count(N);
    // Closest-to-zero point in the position interval compatible with a bounded reading.
    auto feedback=[&](int ix, Z offset){
        Z p=x[ix].q-offset+qerror(ix,count[ix]);
        if(policy==7)p=p-clipped(p,cfg[12]);
        return p;
    };
    for(int i=0;i<N;i++){
        const double*p=par+5*i;arm.push_back({p[0],p[1],p[2],p[3],p[4],g});
        const double*r=actual+5*i;plant.push_back({r[0],r[1],r[2],r[3],r[4],g});
        const double*x0=initial+4*i; x[i]={{x0[0],x0[1]},{x0[2],x0[3]}};
    }
    double vp=0,qp=0,vabs=0,qabs=0,work=0,peak=0,minimum=1e20;
    int calls=0;
    // mode 0 -> common clock; 1 -> separate clocks. Buffers store only torque.
    for(int k=0;k<K;k++){
        Cell cell={Q,V,{knots[2*k],knots[2*k+1]},{knots[2*k+2],knots[2*k+3]},k*H,H};
        std::vector<double> size(N,0);
        double diameter=0;
        for(double s:{0.,.5,1.}){
            Ref R=cell.ref(s);
            for(int i=0;i<N;i++){
                Z A=arm[i].along(R).A;
                size[i]=max(size[i],A.size());
                if(!mode)for(int j=0;j<i;j++)
                    diameter=max(diameter,(A-arm[j].along(R).A).size());
            }
        }
        std::vector<Event> events;
        for(int i=0;i<N;i++){
            double w=max(floor,std::sqrt((mode?size[i]/share[i]:diameter)/(12*(1-eta))));
            int m=max(1,int(std::ceil(H*w/std::sqrt(eps))));
            double h=H/m;
            // A guard is needed only at entry into a new coarse cell.
            bool split=(k==0&&policy!=2);
            if(policy>=3&&mode){
                Ref offset=cell.perturbation(0);
                Z old=x[i].v-offset.v+error(i,count[i]);
                Z load=arm[i].along(cell.ref(0)).A*(h*h/12);
                Z target=feedback(i,offset.q)*(-lambda)-load;
                double cap=(1-.5*eta)*share[i]*eps;
                if(policy>=6)target=clipped(target,(1-.8*eta)*share[i]*eps);
                split=split||peak_quad(old.x,target.x,load.x)>cap||peak_quad(old.y,target.y,load.y)>cap;
            }
            for(int l=0;l<m;l++){
                double s=double(l)/m;
                if(l==0&&(policy==5||((policy==4||policy>=6)&&k==0))){
                    // Fill the first nominal interval by a dyadic ladder.
                    // At later coarse seams only the acceleration-sized jump needs warming up.
                    double step0=k==0 ? .25*eps : .18*eps/H;
                    int pieces=1;
                    while(std::ldexp(h,-pieces)>step0)pieces++;
                    double a=std::ldexp(1.,-pieces);
                    events.push_back({0.,h*a,0.,i});
                    for(int b=pieces;b>=1;b--){
                        double w=std::ldexp(1.,-b);
                        events.push_back({w/m,h*w,(b==1?h:0.),i});
                    }
                }else if(l==0&&split){
                    events.push_back({s,h*.5,h,i});
                    events.push_back({.5/m,h*.5,h,i});
                }else events.push_back({s,h,h,i});
            }
        }
        std::sort(events.begin(),events.end(),[](Event a, Event b){return a.s<b.s;});
        double vblock=0,qblock=0;
        for(size_t j=0;j<events.size();){
            double s=events[j].s;
            while(j<events.size()&&events[j].s==s){
                auto ev=events[j++];int i=ev.arm;
                Ref off=cell.perturbation(s);
                Load L=arm[i].along(cell.ref(s));
                Z p=feedback(i,off.q),e=x[i].v-off.v+error(i,count[i]);
                Z target=p*(-lambda);
                if(policy!=1)target=target-L.A*(ev.base*ev.base/12);
                if(policy>=6)target=clipped(target,(1-.8*eta)*share[i]*eps);
                if(policy>=4&&prevDt[i]>0){
                    load_offset[i]=load_offset[i]+prevM[i].apply((last_m[i]-e)*(1/prevDt[i]));
                }
                u[i]=L.tau+L.dtau*(ev.dt/2)+L.d.M.apply((target-e)*(1/ev.dt))+load_offset[i];
                prevM[i]=L.d.M; last_m[i]=target; prevDt[i]=ev.dt;
                peak=max(peak,u[i].size());minimum=min(minimum,ev.dt);
                count[i]+=1;
                if(mode||i==0)calls++;
            }
            double end=(j<events.size()?events[j].s:1.);
            double dt=(end-s)*H/cuts;
            double t=cell.start+H*s;
            for(int step=0;step<cuts;step++){
                for(int i=0;i<N;i++){
                    advance(plant[i],x[i],u[i],Q,V,t+dt*step,dt);
                    if(!std::isfinite(x[i].v.size())||!std::isfinite(x[i].q.size()))return 2;
                    work+=dt*(u[i].x*u[i].x+u[i].y*u[i].y);
                    qabs=max(qabs,x[i].q.size());vabs=max(vabs,x[i].v.size());
                    for(int l=0;l<i;l++){
                        vblock=max(vblock,(x[i].v-x[l].v).size());
                        qblock=max(qblock,(x[i].q-x[l].q).size());
                    }
                }
            }
        }
        vp=max(vp,vblock);qp=max(qp,qblock);
        double* tr=trace+(6+N)*k;
        tr[0]=(k+1)*H;tr[1]=vblock;tr[2]=qblock;tr[3]=qabs;tr[4]=vabs;tr[5]=calls;
        for(int i=0;i<N;i++)tr[6+i]=count[i];
    }
    total[0]=vp;total[1]=qp;total[2]=vabs;total[3]=qabs;total[4]=work;total[5]=peak;
    total[6]=calls;total[7]=minimum;
    for(int i=0;i<N;i++)total[8+i]=count[i];
    return 0;
}
extern "C" void check_load(const double* par,const double* data,double* result){
    Arm a={par[0],par[1],par[2],par[3],par[4],9.81};
    auto L=a.along({{data[0],data[1]},{data[2],data[3]},{data[4],data[5]},{data[6],data[7]}});
    result[0]=L.tau.x;result[1]=L.tau.y;result[2]=L.dtau.x;result[3]=L.dtau.y;result[4]=L.A.x;result[5]=L.A.y;
}
