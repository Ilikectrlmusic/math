// Exhaustive rejection of terminal alphabets on a path. C++17, standard library.
// The states at earlier layers are completely unrestricted.  An assignment to
// one variable is an ordered pair of terminal letters, for gains q and 1.
// A remaining candidate would make the test inconclusive (exit code 1).
#include <algorithm>
#include <array>
#include <cstddef>
#include <iostream>
#include <numeric>
#include <stdexcept>
#include <vector>

namespace {

struct Demand {
    int higher, lower; // leaf numbers, or prefix numbers during construction
    int axis;
    int branch; // gain of the high side at the last unmatched split
};

using Pair = std::array<int, 2>;
using Domain = std::vector<Pair>;
using Domains = std::vector<Domain>;
using Orders = std::vector<std::vector<int>>; // axis, letter -> increasing rank

// Bit 1 denotes a plus at q and a minus at 1.  Gain 0 denotes q.
int plus_gain(int sign, int a) { return 1 - ((sign >> a) & 1); }

class Tree {
    int masks, variable_count;
    std::vector<Demand> edges;
    std::vector<std::vector<int>> incident;

    // Intersect one variable's domain with the ranks supported by a neighbor.
    // The comparison is strict and concerns only one axis. We deliberately
    // retain candidates that pass different tests with different neighbors.
    bool prune(const Orders& rank, Domains& d, int seed) const {
        std::vector<int> queue;
        std::vector<bool> pending(d.size(), seed < 0);
        if (seed < 0) {
            queue.resize(d.size());
            std::iota(queue.begin(), queue.end(), 0);
        } else {
            queue.push_back(seed);
            pending[seed] = true;
        }
        for (std::size_t pos = 0; pos < queue.size(); ++pos) {
            int v = queue[pos];
            pending[v] = false;
            for (int id : incident[v]) {
                const auto& e = edges[id];
                const bool high = v == e.higher / 2;
                const int x = high ? e.higher : e.lower;
                const int y = high ? e.lower : e.higher;
                const auto& r = rank[e.axis];
                const int sign = high ? 1 : -1;
                int best = -static_cast<int>(r.size());
                for (const Pair& b : d[v])
                    best = std::max(best, sign * r[b[x % 2]]);
                auto& dest = d[y/2];
                auto end = std::remove_if(dest.begin(), dest.end(), [&](const Pair& b) {
                    return sign * r[b[y % 2]] >= best;
                });
                if (end == dest.begin()) return false;
                if (end != dest.end()) {
                    dest.erase(end, dest.end());
                    if (!pending[y/2]) {
                        pending[y/2] = true;
                        queue.push_back(y/2);
                    }
                }
            }
        }
        return true;
    }

    // A heuristic only. Maximize the number of comparisons affected per option.
    int choose(const Orders& rank, const Domains& d) const {
        int chosen = -1, best = 0;
        for (int v = 0; v < variable_count; ++v) {
            if (d[v].size() < 2) continue;
            int score = 0;
            for (int id : incident[v]) {
                const auto& e = edges[id];
                const bool high = v == e.higher / 2;
                const int x = high ? e.higher : e.lower;
                const int y = high ? e.lower : e.higher;
                const auto& r = rank[e.axis];
                const int sign = high ? 1 : -1;
                int worst = static_cast<int>(r.size());
                for (const Pair& b : d[v])
                    worst = std::min(worst, sign * r[b[x%2]]);
                for (const Pair& b : d[y/2])
                    if (sign * r[b[y%2]] >= worst) { ++score; break; }
            }
            score = (100 * score) / static_cast<int>(d[v].size());
            if (score > best) { chosen = v; best = score; }
        }
        return chosen;
    }

public:
    Tree(int p, int depth, int root) : masks(1 << p) {
        int histories = 2;
        for (int a = 0; a < p; ++a) {
            int b = plus_gain(root, a);
            edges.push_back({b, 1-b, a, b});
        }
        for (int h = 1; h < depth; ++h) {
            std::vector<Demand> old;
            old.swap(edges);
            for (int v = 0; v < histories*masks; ++v)
                for (int a = 0; a < p; ++a) {
                    int b = plus_gain(v % masks, a);
                    if (h+1 < depth) // at the leaves this is checked by domains
                        edges.push_back({2*v+b, 2*v+1-b, a, b});
                }
            for (auto [x,y,a,b] : old) {
                for (int t = 0; t < masks; ++t)
                    for (int u = 0; u < masks; ++u) {
                        int k = plus_gain(t,a);
                        int l = 1 - plus_gain(u,a);
                        if (k == b && l != b) continue; // no inference
                        edges.push_back({2*(x*masks+t)+k, 2*(y*masks+u)+l,
                                         a, k == l ? b : 1-b});
                    }
            }
            histories *= 2*masks;
        }
        variable_count = histories/2;
        incident.resize(variable_count);
        for (std::size_t j = 0; j < edges.size(); ++j) {
            if (edges[j].higher/2 == edges[j].lower/2)
                throw std::logic_error("cross constraint within a variable");
            incident[edges[j].higher/2].push_back(static_cast<int>(j));
            incident[edges[j].lower/2].push_back(static_cast<int>(j));
        }
    }

    bool survives(const Orders& rank, const Domains& groups, bool branch) const {
        Domains d(variable_count);
        for (int i = 0; i < variable_count; ++i) d[i] = groups[i % masks];
        if (!prune(rank, d, -1)) return false;
        if (!branch) return true;
        int v = choose(rank, d);
        if (v < 0) return true;
        for (const Pair& b : d[v]) {
            Domains next = d;
            next[v] = {b};
            if (prune(rank, next, v)) return true;
        }
        return false;
    }
};

bool exclude(int p, int letters, int depth) {
    const int masks = 1 << p;
    Orders r(p, std::vector<int>(letters));
    for (auto& row : r) std::iota(row.begin(), row.end(), 0);
    std::vector<std::vector<Tree>> trees(depth+1);
    for (int h = 2; h <= depth; ++h)
        for (int g = 0; g < masks; ++g) trees[h].emplace_back(p, h, g);
    int total = 0, profiles = 0, after_two = 0, after_three = 0, survivors = 0;
    auto test = [&] {
        ++total;
        Domains groups(masks);
        for (int x = 0; x < letters; ++x)
            for (int y = 0; y < letters; ++y) if (x != y) {
                int sig = 0;
                for (int a = 0; a < p; ++a)
                    if (r[a][x] > r[a][y]) sig |= 1 << a;
                groups[sig].push_back({x,y});
            }
        for (const auto& group : groups) if (group.empty()) return;
        ++profiles;
        for (const auto& t : trees[2]) if (!t.survives(r, groups, false)) return;
        ++after_two;
        if (depth >= 3) {
            for (const auto& t : trees[3]) if (!t.survives(r, groups, false)) return;
            ++after_three;
        }
        for (int h = 2; h <= depth; ++h)
            for (const auto& t : trees[h]) if (!t.survives(r, groups, true)) return;
        ++survivors;
    };
    // Relabeling by the first order is the only symmetry reduction.
    auto walk = [&](auto&& self, int a) -> void {
        if (a == p) { test(); return; }
        do { self(self, a+1); } while (std::next_permutation(r[a].begin(),r[a].end()));
    };
    walk(walk, 1);
    std::cout << p << ',' << depth << ',' << letters << ',' << total << ','
              << profiles << ',' << after_two << ',';
    if (depth >= 3) std::cout << after_three;
    std::cout << ',' << survivors << std::endl;
    return survivors == 0;
}
} // namespace

int main() {
    std::cout << "axes,hops,letters,orders,profiles,propagate2,propagate3,after_split\n";
    bool ok = exclude(2, 3, 2);
    ok &= exclude(3, 5, 2);
    ok &= exclude(3, 6, 3);
    return ok ? 0 : 1;
}
