// Enslaved-NX (2026-12-23): what the shared code calls in Renut's files, for a build without them (BANJO_RENUT_RENDERER
// OFF: the first PC boots on the SDK's own renderer). No display thread: the frame limiter paces on its own clock.
#include "renut_engine/display_sync.h"
#include "renut_engine/gpu/banjo_renut_tuning.h"
#include "renut_engine/perf/frame_stats.h"

namespace renut::frame_stats {
Snapshot Get() { return {}; }
PacingSnapshot GetPacingSnapshot() { return {}; }
void OnGameThreadWait(double, int) {}
}  // namespace renut::frame_stats

namespace banjo::display_sync {
void Start() {}
uint64_t NextRelease(uint64_t, uint64_t, uint64_t, bool* anchored) {
  *anchored = false;
  return 0;
}
void NoteRelease(uint64_t, bool) {}
bool QueueDrainOn() { return false; }
bool FramePacingOn() { return false; }
void WaitForFrameStart() {}
bool TakeHold() { return false; }
}  // namespace banjo::display_sync

namespace banjo::renut_gpu {
uint64_t g_ab_draws = 0;
bool SmaaPerMode() { return false; }
bool MsaaPerMode() { return false; }
}  // namespace banjo::renut_gpu
