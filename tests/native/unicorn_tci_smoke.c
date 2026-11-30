#include <assert.h>
#include <dlfcn.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>
#include <unicorn/unicorn.h>
extern int uc_ipa_uses_tci(void);
static unsigned hooks;
static uc_engine *nested;
static void code_hook(uc_engine *engine, uint64_t address, uint32_t size, void *data) {
    (void)engine; (void)address; (void)data;
    assert(size == 4);
    ++hooks;
    if (hooks == 1) {
        assert(uc_emu_start(nested, 0x10000, 0x10004, 1000000, 0) == UC_ERR_OK);
        uint64_t result = 0;
        assert(uc_reg_read(nested, UC_ARM64_REG_X0, &result) == UC_ERR_OK && result == 42);
    }
}
int main(void) {
    /* Negative control: prove the denial shim is active before checking TCI. */
    size_t size = (size_t)getpagesize();
    void *page = mmap(NULL, size, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON, -1, 0);
    assert(page != MAP_FAILED);
    errno = 0;
    assert(mprotect(page, size, PROT_READ | PROT_EXEC) == -1 && errno == EACCES);
    assert(munmap(page, size) == 0);
    assert(uc_ipa_uses_tci() == 1);
    assert(uc_open(UC_ARCH_ARM64, UC_MODE_ARM, &nested) == UC_ERR_OK);
    const uint8_t code[] = {0x40, 0x05, 0x80, 0xd2, 0x20, 0x00, 0x00, 0xf9}; // mov x0,42; str x0,[x1]
    assert(uc_mem_map(nested, 0x10000, 0x4000, UC_PROT_ALL) == UC_ERR_OK);
    assert(uc_mem_write(nested, 0x10000, code, 4) == UC_ERR_OK);
    uc_engine *engine = NULL;
    assert(uc_open(UC_ARCH_ARM64, UC_MODE_ARM, &engine) == UC_ERR_OK);
    assert(uc_mem_map(engine, 0x10000, 0x4000, UC_PROT_ALL) == UC_ERR_OK);
    assert(uc_mem_map(engine, 0x20000, 0x4000, UC_PROT_ALL) == UC_ERR_OK);
    assert(uc_mem_write(engine, 0x10000, code, sizeof(code)) == UC_ERR_OK);
    uint64_t pointer = 0x20000;
    assert(uc_reg_write(engine, UC_ARM64_REG_X1, &pointer) == UC_ERR_OK);
    uc_hook hook;
    assert(uc_hook_add(engine, &hook, UC_HOOK_CODE, code_hook, NULL, 1, 0) == UC_ERR_OK);
    for (int i = 0; i < 2; ++i) {
        assert(uc_emu_start(engine, 0x10000, 0x10008, 1000000, 0) == UC_ERR_OK);
        uint64_t value = 0;
        assert(uc_mem_read(engine, 0x20000, &value, sizeof(value)) == UC_ERR_OK && value == 42);
    }
    assert(hooks == 4);
    assert(uc_hook_del(engine, hook) == UC_ERR_OK);
    assert(uc_close(engine) == UC_ERR_OK && uc_close(nested) == UC_ERR_OK);
    puts("PASS TCI: executable-memory denial control; ARM64, memory, hooks, nested and repeated execution");
    return 0;
}
