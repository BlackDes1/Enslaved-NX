// enslaved-nx (2026-12-23): on the PC a second guest module (NTJobCode.xex) is a DLL of its own, so the counters and
// reports of app/src/cpu/banjo_codegen_checks.cpp, which its generated code calls too, are not in reach. This is the
// module's copy: a wrong forwarding says so and stops. The Switch links the module into the NRO and does not need it.
#include <cstdio>
#include <cstdlib>

extern "C" {
volatile unsigned long long g_rex_ro_checked = 0;
volatile unsigned long long g_rex_stack_fwd_checked = 0;
volatile unsigned long long g_rex_call_fwd_checked = 0;
unsigned char g_rex_indirect_census = 0;  // never set: the module's indirect calls are not counted
void RexIndirectCensus(unsigned, unsigned, unsigned) noexcept {}
void RexRoMismatch(unsigned address) noexcept {
  std::fprintf(stderr, "[module] a constant read from read-only data differs at %08X\n", address);
  std::abort();
}
void RexStackFwdMismatch(unsigned address) noexcept {
  std::fprintf(stderr, "[module] a forwarded stack load differs at %08X\n", address);
  std::abort();
}
void RexCallFwdMismatch(unsigned address, unsigned long long kept, unsigned long long loaded) noexcept {
  std::fprintf(stderr, "[module] a forwarded reload differs at %08X: kept %llX, loaded %llX\n", address, kept, loaded);
  std::abort();
}
}
