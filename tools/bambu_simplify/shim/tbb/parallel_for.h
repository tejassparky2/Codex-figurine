// Minimal stand-in for oneTBB's parallel_for / blocked_range (glue, not Bambu code): splits the range over
// std::thread workers, the way QuadricEdgeCollapse.cpp's init() uses it (independent per-triangle work).
#pragma once
#include <thread>
#include <vector>
#include <algorithm>
#include <cstddef>
namespace tbb {
template<class T> class blocked_range {
public:
    blocked_range(T b, T e) : b_(b), e_(e) {}
    T begin() const { return b_; }
    T end() const { return e_; }
    std::size_t size() const { return std::size_t(e_ - b_); }
private:
    T b_, e_;
};
template<class T, class F> void parallel_for(const blocked_range<T> &r, const F &f) {
    std::size_t n = r.size();
    unsigned k = std::max(1u, std::thread::hardware_concurrency());
    if (n < 10000 || k == 1) { f(r); return; }
    std::vector<std::thread> th;
    std::size_t step = (n + k - 1) / k;
    for (unsigned i = 0; i < k; ++i) {
        T b = r.begin() + T(i * step), e = std::min(r.end(), r.begin() + T((i + 1) * step));
        if (b >= e) break;
        th.emplace_back([&f, b, e]() { f(blocked_range<T>(b, e)); });
    }
    for (auto &t : th) t.join();
}
}
