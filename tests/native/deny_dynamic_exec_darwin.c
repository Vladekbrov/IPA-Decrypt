#include <errno.h>
#include <sys/mman.h>
#include <stddef.h>
#include <unistd.h>
static void *deny_mmap(void *a,size_t n,int p,int f,int d,off_t o){
 if(p&PROT_EXEC){errno=EACCES;return MAP_FAILED;}
 return mmap(a,n,p,f,d,o);
}
static int deny_mprotect(void *a,size_t n,int p){
 if(p&PROT_EXEC){errno=EACCES;return -1;}
 return mprotect(a,n,p);
}
__attribute__((used)) static struct {const void *replacement,*original;} interpose[]
 __attribute__((section("__DATA,__interpose"))) = {
 {(const void*)deny_mmap,(const void*)mmap},
 {(const void*)deny_mprotect,(const void*)mprotect}
};
