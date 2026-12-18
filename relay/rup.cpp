// Deletion-free reverse unit propagation (RUP) checker. C++17, no solver.
// Input: one DIMACS formula, immediately followed by zero-terminated
// proof clauses (no second header, deletions, comments, or other commands).
#include <algorithm>
#include <cstddef>
#include <cstdlib>
#include <iostream>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>

using Clause = std::vector<int>;
class Checker {
    std::vector<Clause> clauses;
    std::vector<std::vector<std::size_t>> watches;
    std::vector<signed char> values;
    std::vector<int> trail;
    std::size_t next=0;
    bool contradiction=false;

    static int index(int lit) { return 2*std::abs(lit) + (lit<0); }
    int val(int lit) const { return lit<0 ? -values[-lit] : values[lit]; }
    bool set(int lit) {
        if (val(lit)) return val(lit)>0;
        values[std::abs(lit)]=(lit>0 ? 1 : -1);
        trail.push_back(lit);
        return true;
    }
    // Watch two literals per clause. When one becomes false either move
    // its watch to a non-false literal or propagate the remaining watch.
    bool propagate() {
        while (next<trail.size()) {
            int dead=-trail[next++];
            auto& list=watches[index(dead)];
            for (std::size_t i=0; i<list.size();) {
                Clause& c=clauses[list[i]];
                if (c[0]==dead) std::swap(c[0],c[1]);
                if (c[1]!=dead) throw std::logic_error("stale watch");
                if (val(c[0])>0) { ++i; continue; }
                std::size_t j=2;
                while (j<c.size() && val(c[j])<0) ++j;
                if (j<c.size()) {
                    std::swap(c[1],c[j]);
                    watches[index(c[1])].push_back(list[i]);
                    list[i]=list.back();
                    list.pop_back();
                } else {
                    if (!set(c[0])) return false;
                    ++i;
                }
            }
        }
        return true;
    }
public:
    explicit Checker(int n) : watches(2*n+2),values(n+1) {}
    // Add a premise or a checked consequence. Unit consequences here
    // persist, even when the temporary assumptions below are undone.
    void insert(Clause c) {
        if (contradiction) return;
        for (int lit:c) if (val(lit)>0) return;
        c.erase(std::remove_if(c.begin(),c.end(),[this](int l){return val(l)<0;}),c.end());
        std::sort(c.begin(),c.end(),[](int a,int b){return index(a)<index(b);});
        c.erase(std::unique(c.begin(),c.end()),c.end());
        for (std::size_t k=1;k<c.size();++k) if (c[k-1]==-c[k]) return;
        if (c.empty()) { contradiction=true; return; }
        if (c.size()==1) { contradiction=(!set(c[0]) || !propagate()); return; }
        watches[index(c[0])].push_back(clauses.size());
        watches[index(c[1])].push_back(clauses.size());
        clauses.push_back(std::move(c));
    }
    bool rup(const Clause& c) {
        if (contradiction) return true;
        std::size_t start=trail.size();
        bool conflict=false;
        for (int lit:c) {
            if (!set(-lit)) { conflict=true; break; }
        }
        if (!conflict) conflict=!propagate();
        while (trail.size()>start) {
            values[std::abs(trail.back())]=0;
            trail.pop_back();
        }
        next=start;
        return conflict;
    }
};

static Clause read_clause(int variables) {
    Clause c;
    int lit;
    while (std::cin>>lit) {
        if (!lit) return c;
        if (lit < -variables || lit > variables) throw std::runtime_error("invalid literal");
        c.push_back(lit);
    }
    throw std::runtime_error("missing zero or missing final contradiction");
}

int main() try {
    std::ios::sync_with_stdio(false);
    std::cin.tie(nullptr);
    std::string p,cnf;
    int n,m;
    if (!(std::cin>>p>>cnf>>n>>m) || p!="p" || cnf!="cnf" || n<=0 || n>10000000 || m<0)
        throw std::runtime_error("invalid header");
    Checker checker(n);
    for (int i=0;i<m;++i) checker.insert(read_clause(n));
    std::size_t count=0;
    for (;;) {
        Clause claim=read_clause(n);
        ++count;
        if (!checker.rup(claim))
            throw std::runtime_error("failed derivation "+std::to_string(count));
        if (claim.empty()) break;
        checker.insert(std::move(claim));
    }
    std::string trailing;
    if (std::cin>>trailing) throw std::runtime_error("trailing data");
    std::cout<<count<<'\n';
    return 0;
} catch (const std::exception& e) {
    std::cerr<<"RUP: "<<e.what()<<'\n';
    return 1;
}
