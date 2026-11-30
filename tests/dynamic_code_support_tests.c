#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../apps/ios/Tools/ipatool/dynamic_code_support.h"

static size_t page_size;
static int fail_at, protection_calls, releases, allocation_failure;
static void *allocation;
static void *allocate_memory(size_t size) {
    assert(size == IPALAB_PROBE_BYTES);
    if (allocation_failure) { errno = ENOMEM; return MAP_FAILED; }
    allocation = calloc(1, size);
    assert(allocation);
    return allocation;
}
static int protect_memory(void *page, size_t size, int protection) {
    assert(page == allocation && size == IPALAB_PROBE_BYTES);
    ++protection_calls;
    assert(protection == (PROT_READ | (protection_calls == 2 ? PROT_WRITE : PROT_EXEC)));
    /* Model a system that permits RX on empty pages but rejects modified pages.
     * Every attempted RX transition must already contain actual writes. */
    unsigned char expected = protection_calls == 3 ? 0xa6 : 0xa5;
    for (size_t i = 0; i < size; i += page_size)
        assert(((unsigned char *)page)[i] == expected);
    if (protection_calls == fail_at) { errno = EACCES; return -1; }
    return 0;
}
static int release_memory(void *page, size_t size) {
    assert(page == allocation && size == IPALAB_PROBE_BYTES);
    ++releases;
    free(page);
    allocation = NULL;
    errno = EIO; /* Cleanup must not overwrite a captured protection error. */
    return 0;
}
static void run_case(int fail, int failed_allocation, size_t pages) {
    fail_at = fail; allocation_failure = failed_allocation; page_size = pages;
    protection_calls = releases = 0;
    const ipalab_memory_operations ops = {pages, allocate_memory, protect_memory, release_memory};
    ipalab_dynamic_code_result result = ipalab_probe_dynamic_code_details(&ops);
    assert(result.supported == (!fail && !failed_allocation));
    assert(result.page_size == pages);
    assert(result.phase == (failed_allocation ? 2 : (fail ? fail + 2 : 0)));
    assert(result.error_number == (failed_allocation ? ENOMEM : (fail ? EACCES : 0)));
    assert(protection_calls == (failed_allocation ? 0 : (fail ? fail : 3)));
    assert(releases == !failed_allocation);
    assert(allocation == NULL);
}
int main(void) {
    for (size_t size = 4096; size <= 16384; size *= 4) {
        run_case(0, 0, size);
        run_case(0, 1, size);
        for (int fail = 1; fail <= 3; ++fail) run_case(fail, 0, size);
    }
    const ipalab_memory_operations invalid = {0, allocate_memory, protect_memory, release_memory};
    assert(!ipalab_probe_dynamic_code(NULL));
    assert(!ipalab_probe_dynamic_code(&invalid));
    puts("PASS dynamic-code preflight: dirty 4/16 KiB pages, repeated W/RX transitions, allocation/protection denial, early return and mapping cleanup");
    return 0;
}
