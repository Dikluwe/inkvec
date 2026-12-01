#define _GNU_SOURCE
#include <dlfcn.h>
#include <fenv.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <xmmintrin.h>

static double from_bits(uint64_t bits) {
    double value;
    memcpy(&value, &bits, sizeof value);
    return value;
}

int main(void) {
    void *library = dlopen("libm.so.6", RTLD_NOW);
    if (!library) {
        fprintf(stderr, "%s\n", dlerror());
        return 1;
    }
    void *symbol = dlvsym(library, "hypot", "GLIBC_2.35");
    Dl_info info;
    if (!symbol || !dladdr(symbol, &info)) {
        fputs("could not resolve hypot@GLIBC_2.35\n", stderr);
        return 1;
    }
    double (*apply)(double, double) = (double (*)(double, double))symbol;
    printf("hypot=%s offset=%#" PRIxPTR " rounding=%d mxcsr=%#x\n",
        info.dli_fname, (uintptr_t)symbol - (uintptr_t)info.dli_fbase,
        fegetround(), _mm_getcsr());
    const uint64_t args[][2] = {
        {UINT64_C(0x4000000000000000), UINT64_C(0x3fc7c0e247a4ef48)},
        {UINT64_C(0x3fa9afd82e5fab19), UINT64_C(0x3f9a70313bbc7c87)}
    };
    for (size_t i = 0; i < sizeof args / sizeof args[0]; ++i) {
        double result = apply(from_bits(args[i][0]), from_bits(args[i][1]));
        uint64_t bits;
        memcpy(&bits, &result, sizeof bits);
        printf("hypot(%016" PRIx64 ", %016" PRIx64 ")=%016" PRIx64 "\n",
            args[i][0], args[i][1], bits);
    }
    return 0;
}
