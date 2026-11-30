#ifndef IPALAB_DYNAMIC_CODE_SUPPORT_H
#define IPALAB_DYNAMIC_CODE_SUPPORT_H

#include <errno.h>
#include <stddef.h>
#include <stdint.h>
#include <sys/mman.h>
#include <unistd.h>

/* Match the 4 MiB translation buffer configured by the embedded engine. */
#define IPALAB_PROBE_BYTES (4u << 20)

typedef struct {
    size_t page_size;
    void *(*allocate)(size_t);
    int (*protect)(void *, size_t, int);
    int (*release)(void *, size_t);
} ipalab_memory_operations;

typedef struct {
    int supported;
    int phase; /* 1 configuration, 2 allocate, 3 first RX, 4 rewrite, 5 second RX, 6 release */
    int error_number;
    size_t page_size;
} ipalab_dynamic_code_result;

static ipalab_dynamic_code_result ipalab_probe_dynamic_code_details(const ipalab_memory_operations *ops) {
    ipalab_dynamic_code_result result = {0, 1, 0, ops ? ops->page_size : 0};
    if (!ops || !ops->page_size || ops->page_size > IPALAB_PROBE_BYTES ||
        IPALAB_PROBE_BYTES % ops->page_size || !ops->allocate ||
        !ops->protect || !ops->release) return result;
    errno = 0;
    void *page = ops->allocate(IPALAB_PROBE_BYTES);
    if (page == MAP_FAILED || !page) {
        result.phase = 2; result.error_number = errno; return result;
    }
    volatile unsigned char *bytes = (volatile unsigned char *)page;
    /* Preserve the engine's dirty-page W/RX cycle. Diagnostics never relax
     * protections, request RWX, or attempt to enable JIT. */
    for (int cycle = 0; cycle < 2; ++cycle) {
        if (cycle) {
            errno = 0;
            if (ops->protect(page, IPALAB_PROBE_BYTES, PROT_READ | PROT_WRITE)) {
                result.phase = 4; result.error_number = errno; goto done;
            }
        }
        for (size_t offset = 0; offset < IPALAB_PROBE_BYTES; offset += ops->page_size)
            bytes[offset] = (unsigned char)(0xa5 + cycle);
        errno = 0;
        if (ops->protect(page, IPALAB_PROBE_BYTES, PROT_READ | PROT_EXEC)) {
            result.phase = cycle ? 5 : 3; result.error_number = errno; goto done;
        }
    }
    result.supported = 1; result.phase = 0;
done:
    errno = 0;
    if (ops->release(page, IPALAB_PROBE_BYTES) && result.supported) {
        result.supported = 0; result.phase = 6; result.error_number = errno;
    }
    return result;
}
static int ipalab_probe_dynamic_code(const ipalab_memory_operations *ops) {
    return ipalab_probe_dynamic_code_details(ops).supported;
}

static void *ipalab_probe_allocate(size_t size) {
    return mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
}
static ipalab_dynamic_code_result ipalab_dynamic_code_status(void) {
    const int size = getpagesize();
    const ipalab_memory_operations ops = {
        size > 0 ? (size_t)size : 0, ipalab_probe_allocate, mprotect, munmap
    };
    return ipalab_probe_dynamic_code_details(&ops);
}
/* Native iOS links this identity from the same uc.c object as uc_version.
 * A host-only classifier test has no linked iOS library and remains JIT mode. */
static int ipalab_engine_backend(void) {
#if defined(__ENVIRONMENT_IPHONE_OS_VERSION_MIN_REQUIRED__)
    extern int uc_ipa_uses_tci(void);
    return uc_ipa_uses_tci();
#else
    return 0;
#endif
}
#endif
