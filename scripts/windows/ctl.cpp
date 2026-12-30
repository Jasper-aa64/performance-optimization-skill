// Programs whose counter readings are known in advance. Run each at N and 3N and
// divide the difference by 2N: process start-up drops out.
//
//   ctl loop N      N iterations of dec/jnz: 2 instructions, 1 branch each
//   ctl predict N   a branch that never changes: about 0 mispredictions
//   ctl random N    a branch on a random bit: about 0.5 mispredictions
//   ctl chase K N   N dependent loads over K KiB in random order, one per cache line
//
// x86-64, GCC-style inline assembly (AT&T syntax). Example with MinGW-w64: g++ -O2 -static ctl.cpp -o ctl.exe
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <numeric>
#include <random>
#include <vector>

// The chase assumes a 64-byte cache line. Check the target before use.
struct alignas(64) Line {
    Line* next;
};

int main(int argc, char** argv) {
    if (argc < 3) return puts("usage: ctl loop|predict|random N | ctl chase KIB N"), 1;
    const char* mode = argv[1];
    long n = atol(argv[argc - 1]);
    uint64_t x = 88172645463325252ull, sum = 0;
    if (!strcmp(mode, "loop")) {
        __asm__ volatile("1: dec %0\n jnz 1b" : "+r"(n) : : "cc");
    } else if (!strcmp(mode, "predict") || !strcmp(mode, "random")) {
        uint64_t mask = !strcmp(mode, "random");
        for (long i = 0; i < n; i++) {
            x ^= x << 13, x ^= x >> 7, x ^= x << 17;
            uint8_t bit = uint8_t(x & mask);
            __asm__ volatile("test $1, %b1\n jz 1f\n add $1, %0\n1:" : "+r"(sum) : "q"(bit) : "cc");
        }
    } else if (!strcmp(mode, "chase") && argc == 4) {
        size_t count = size_t(atol(argv[2])) * 1024 / sizeof(Line);
        std::vector<Line> line(count);
        std::vector<uint32_t> order(count);
        std::iota(order.begin(), order.end(), 0u);
        std::shuffle(order.begin(), order.end(), std::mt19937(1));
        for (size_t i = 0; i < count; i++) line[order[i]].next = &line[order[(i + 1) % count]];
        Line* p = &line[0];
        for (long i = 0; i < n; i++) p = p->next;
        sum = (uint64_t)p;
    } else {
        return puts("unknown mode"), 1;
    }
    printf("%llu\n", (unsigned long long)sum);  // keeps the work from being removed
    return 0;
}
