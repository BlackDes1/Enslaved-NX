// enslaved-nx (2026-12-25): the game's threads that delete themselves, against the thread that made them.
//
// Unreal's FRunnableThreadWin::Create (sub_82339778; title update 1) starts the new thread, waits for the event the
// thread sets once it has begun, and then reads its own fields again: +12 (the event, to destroy) and +4 (the handle; 0
// means "not made"). A thread with the self-delete flag (+16) whose work is over at once has closed the handle and freed
// the object by then. The creator reads 0, takes the thread for not made and deletes the freed object: a call to
// address 0 (seen on the console on 2026-12-25 while a loading movie opened; bad call, lr 82339BC8).
//
// Here the thread's own procedure (sub_823399D0) deletes the object only after the creator has written 0 to +12, its last
// use of it. The rest is the game's code, in its order.
// shortcut: the flag is 0 while the thread runs, so a thread killed after a timeout (sub_823398F0) leaks its 32 bytes.

#include "renut_pch.h"

#include <rex/hook.h>

#include <chrono>
#include <thread>

REX_EXTERN(__imp__sub_823399D0);
REX_EXTERN(sub_82F14A08);  // CloseHandle

REX_HOOK_RAW(sub_823399D0) {
  const uint32_t self = ctx.r3.u32;
  const bool self_delete = REX_LOAD_U32(self + 16) == 1;
  if (self_delete) REX_STORE_U32(self + 16, 0);
  __imp__sub_823399D0(ctx, base);
  if (!self_delete) return;

  const uint64_t result = ctx.r3.u64;
  while (__atomic_load_n(reinterpret_cast<const uint32_t*>(base + self + 12), __ATOMIC_ACQUIRE) != 0) {
    std::this_thread::sleep_for(std::chrono::microseconds(100));
  }
  ctx.r3.u64 = REX_LOAD_U32(self + 4);
  sub_82F14A08(ctx, base);
  REX_STORE_U32(self + 4, 0);
  const uint32_t factory = REX_LOAD_U32(0x8330B320u);  // GThreadFactory
  ctx.r3.u64 = factory;
  ctx.r4.u64 = self;
  REX_CALL_INDIRECT_FUNC(REX_LOAD_U32(REX_LOAD_U32(factory) + 4));  // Destroy(thread)
  ctx.r3.u64 = result;
}
