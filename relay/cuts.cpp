// Tri-axial terminal cut enumeration, C++17. See paper/alternating.tex.
// Each grid point is a triple of cuts between consecutive terminal ranks.
// No SAT engine, floating point arithmetic, or previously filtered input.
#include <algorithm>
#include <array>
#include <bitset>
#include <cstdint>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

namespace {
constexpr int axes = 3;
constexpr int classes = 4;  // bit 2 of the representative is zero
constexpr int limit = 7;
using Row = std::array<int, limit>;
using Orders = std::array<Row, axes>;
using Point = std::array<int, axes>;
using Set = std::bitset<216>;
using Family = std::array<Set, classes>;

struct Box {
    std::array<std::array<int,2>, classes> corners;
    Set volume;
};

// Enumerate the 48 operations on the coordinate axes, then relabel
// the letters so the first coordinate is increasing again. An orbit
// of size k contributes k to the count in the non-quotiented sample.
int orbit(const Orders& r, int n) {
    std::array<std::pair<Row,Row>,48> images{};
    int count = 0;
    const auto self = std::make_pair(r[1],r[2]);
    for (int a=0; a<axes; ++a) {
        Row inverse{};
        for (int j=0; j<n; ++j) inverse[r[a][j]]=j;
        for (int flip=0; flip<8; ++flip) {
            Row b{},c{};
            for (int j=0; j<n; ++j) {
                int x=inverse[(flip&1) ? n-1-j : j];
                const int vb=r[(a+1)%3][x], vc=r[(a+2)%3][x];
                b[j]=(flip&2) ? n-1-vb : vb;
                c[j]=(flip&4) ? n-1-vc : vc;
            }
            if (std::make_pair(b,c)<self || std::make_pair(c,b)<self) return 0;
            images[count++]={b,c};
            images[count++]={c,b};
        }
    }
    std::sort(images.begin(),images.end());
    return static_cast<int>(std::unique(images.begin(),images.end())-images.begin());
}

class Grid {
    int n,m;
    Point stride;
    std::vector<Point> points;
    std::vector<Box> boxes;
    // For each sign t and first corner, list all boxes with this corner.
    std::array<std::vector<std::vector<int>>, classes> from;
    std::array<std::array<Set,limit>,axes> below{},above{};

    int index(Point x) const { return x[0]+m*(x[1]+m*x[2]); }
    Set down(Set x,int sign) const {
        for (int a=0; a<axes; ++a) {
            for (int step=1; step<m; step*=2) {
                if ((sign>>a)&1)
                    x |= (x & above[a][step]) >> (stride[a]*step);
                else
                    x |= (x & below[a][m-step]) << (stride[a]*step);
            }
        }
        return x;
    }
    bool lift(const Family& d, int s, Set& out, bool paired) const {
        Family hull;
        int smallest=0;
        for (int t=0; t<classes; ++t) {
            hull[t]=down(d[t],s) & down(d[t],s^7);
            if (hull[t].count()<hull[smallest].count()) smallest=t;
        }
        // Singletons are precisely the paired-table recurrence.
        out=hull[0] & hull[1] & hull[2] & hull[3];
        if (paired) return out.any();
        const Set singleton=out;
        for (int i=0; i<static_cast<int>(points.size()); ++i) {
            if (!hull[smallest][i]) continue;
            for (int b:from[smallest][i]) {
                const auto& B=boxes[b];
                if (!hull[smallest][B.corners[smallest][1]]) continue;
                // Each hull is order-convex in direction s. If both s-corners
                // already belong to every hull, so does this entire box.
                if (singleton[B.corners[s][0]] && singleton[B.corners[s][1]]) continue;
                bool ok=true;
                for (int t=0; t<classes; ++t)
                    if (!hull[t][B.corners[t][0]] || !hull[t][B.corners[t][1]]) {
                        ok=false; break;
                    }
                if (ok) out |= B.volume;
            }
        }
        return out.any();
    }

public:
    explicit Grid(int letters) : n(letters),m(n-1),stride{1,m,m*m} {
        for (int i=0; i<m*m*m; ++i) {
            Point x{i%m, (i/m)%m, i/(m*m)};
            points.push_back(x);
            for (int a=0; a<axes; ++a)
                for (int j=0; j<n; ++j)
                    (x[a]<j ? below[a][j] : above[a][j]).set(i);
        }
        for (auto& f:from) f.resize(points.size());
        for (const Point& l:points) for (const Point& h:points) {
            if (l[0]>h[0] || l[1]>h[1] || l[2]>h[2]) continue;
            Box b{};
            for (int t=0; t<classes; ++t) for (int j=0; j<2; ++j) {
                Point x{};
                for (int a=0; a<axes; ++a)
                    x[a]=(((t>>a)&1)^j) ? l[a] : h[a];
                b.corners[t][j]=index(x);
                if (!j) from[t][index(x)].push_back(static_cast<int>(boxes.size()));
            }
            for (int z=l[2]; z<=h[2]; ++z)
                for (int y=l[1]; y<=h[1]; ++y)
                    for (int x=l[0]; x<=h[0]; ++x)
                        b.volume.set(index({x,y,z}));
            boxes.push_back(b);
        }
    }
    Family start(const Orders& r) const {
        std::array<Set,8> orthant{};
        for (int s=0; s<8; ++s) for (int j=0; j<n; ++j) {
            Set inside;
            inside.set();
            for (int a=0; a<axes; ++a)
                inside &= ((s>>a)&1) ? below[a][r[a][j]] : above[a][r[a][j]];
            orthant[s] |= inside;
        }
        Family d;
        for (int t=0; t<classes; ++t) d[t]=orthant[t]&orthant[t^7];
        return d;
    }
    int depth(Family d, bool paired) const {
        for (const Set& x:d) if (x.none()) return 0;
        for (int h=1; h<=static_cast<int>(classes*points.size()); ++h) {
            Family next;
            for (int s=0; s<classes; ++s) {
                if (!lift(d,s,next[s],paired)) return h;
                if ((next[s]&~d[s]).any()) throw std::logic_error("non-monotone");
            }
            if (next==d) throw std::logic_error("survives at every depth");
            d=next;
        }
        throw std::logic_error("iteration bound");
    }
};

bool enumerate(int n, int expected, bool report, bool raw) {
    Grid grid(n);
    Orders r{};
    for (auto& row:r) std::iota(row.begin(),row.begin()+n,0);
    std::vector<std::uint64_t> counts(866), reps(866), small(866);
    std::uint64_t total=0, visited=0, gap=0;
    int max_depth=0;
    do {
        do {
            ++visited;
            int multiplicity = raw ? 1 : orbit(r,n);
            if (!multiplicity) continue;
            total+=multiplicity;
            const auto d=grid.start(r);
            int h=grid.depth(d,false);
            int lower=grid.depth(d,true);
            if (lower>h) throw std::logic_error("invalid bracket");
            max_depth=std::max(h,max_depth);
            if (report && n==7 && h>=5) {
                for (const auto& row:r) {
                    for (int j=0; j<n; ++j) std::cerr<<row[j];
                    std::cerr<<' ';
                }
                std::cerr<<h<<' '<<lower<<' '<<multiplicity<<'\n';
            }
            if (lower!=h) gap+=multiplicity;
            for (int j=0; j<=h; ++j) {
                counts[j]+=multiplicity;
                ++reps[j];
            }
            for (int j=0; j<=lower; ++j) small[j]+=multiplicity;
        } while (std::next_permutation(r[2].begin(),r[2].begin()+n));
    } while (std::next_permutation(r[1].begin(),r[1].begin()+n));
    if (visited!=total) throw std::logic_error("orbit weights");
    for (int j=0; j<=max_depth+1; ++j)
        std::cout<<n<<','<<j<<','<<reps[j]<<','<<counts[j]<<','<<small[j]<<','<<gap<<'\n';
    std::cout.flush();
    return max_depth==expected;
}
} // namespace
int main(int argc,char** argv) {
    const bool both=argc==2 && std::string(argv[1])=="--raw-list";
    const bool report=both || (argc==2 && std::string(argv[1])=="--list");
    const bool raw=both || (argc==2 && std::string(argv[1])=="--raw");
    if (argc>1 && !report && !raw) return 2;
    std::cout<<"letters,hops,representatives,necessary,paired,different_depths_total\n";
    bool ok=enumerate(5,1,report,raw);
    ok &= enumerate(6,2,report,raw);
    ok &= enumerate(7,5,report,raw);
    return ok ? 0 : 1;
}
