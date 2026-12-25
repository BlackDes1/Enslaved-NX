// Port 508 (2026-12-02): dmc_devil-nx v1.0.1's tools/dmc_ue3_shader_scan.cpp (github.com/BanhMi93P/dmc_devil-nx
// 546fed5, GPL-3.0), as it is: a UE3 game's shader containers from its packages and caches, DLC packages included (DmC's
// Costume Pack 1 brought 114 pixel shaders this way), one {vs,ps}_<xxh3_64>.bin per unique container.
// Build (devkitPro's MSYS2 clang64; libmspack and xxHash from sdk/thirdparty), from the base's root:
//   M=sdk/thirdparty/libmspack/libmspack/mspack
//   clang -O2 -c -I $M $M/lzxd.c -o lzxd.o && clang -O2 -c -I $M $M/system.c -o system.o
//   clang++ -O2 -std=c++20 -static -DXXH_INLINE_ALL -I $M -I sdk/thirdparty/xxHash tools/dmc_ue3_shader_scan.cpp //       lzxd.o system.o -o dmc_ue3_shader_scan.exe
//   dmc_ue3_shader_scan.exe <out_dir> <file_or_dir> [...]   (.xxx / .bin / .upk in a folder; any file named)
// Checked 2026-12-02: built as above; a non-UE3 archive (Beautiful Katamari's d02.dat) ran to the end, its raw scan
// finding 8 containers.
// Fast UE3 Xbox 360 shader container extractor for DmC - Devil May Cry.
// Scans raw binaries (GlobalShaderCache-Xbox360.bin, renut_image.bin) and UE3
// .xxx packages (both whole-file LZX compressed 0x9E2A83C1+0x20000 and
// PKG_StoreCompressed chunked LZX), writing unique Xenos containers as
// {vs,ps}_<xxh3_64>.bin.

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <string>
#include <unordered_set>
#include <vector>

#include "lzx.h"
#include "mspack.h"
#include "system.h"
#include "xxhash.h"

namespace fs = std::filesystem;

namespace {

inline uint32_t Be32(const uint8_t *p) {
  return (uint32_t(p[0]) << 24) | (uint32_t(p[1]) << 16) |
         (uint32_t(p[2]) << 8) | uint32_t(p[3]);
}
inline int32_t Be32s(const uint8_t *p) { return static_cast<int32_t>(Be32(p)); }

struct MemReader {
  const uint8_t *data;
  size_t size;
  size_t pos;
};

struct MemWriter {
  uint8_t *data;
  size_t capacity;
  size_t pos;
};

struct MemFile {
  bool is_write;
  MemReader r;
  MemWriter w;
};

struct mspack_file *MemOpen(struct mspack_system *, const char *, int) {
  return nullptr;
}
void MemClose(struct mspack_file *) {}
int MemRead(struct mspack_file *file, void *buffer, int bytes) {
  auto *mf = reinterpret_cast<MemFile *>(file);
  if (!mf || mf->is_write || bytes < 0)
    return -1;
  size_t avail = (mf->r.pos < mf->r.size) ? (mf->r.size - mf->r.pos) : 0;
  size_t n = std::min<size_t>(static_cast<size_t>(bytes), avail);
  if (n > 0) {
    std::memcpy(buffer, mf->r.data + mf->r.pos, n);
    mf->r.pos += n;
  }
  return static_cast<int>(n);
}
int MemWrite(struct mspack_file *file, void *buffer, int bytes) {
  auto *mf = reinterpret_cast<MemFile *>(file);
  if (!mf || !mf->is_write || bytes < 0)
    return -1;
  size_t n = static_cast<size_t>(bytes);
  if (mf->w.pos + n > mf->w.capacity)
    return -1;
  if (n > 0) {
    std::memcpy(mf->w.data + mf->w.pos, buffer, n);
    mf->w.pos += n;
  }
  return static_cast<int>(n);
}
int MemSeek(struct mspack_file *file, off_t offset, int mode) {
  auto *mf = reinterpret_cast<MemFile *>(file);
  if (!mf)
    return -1;
  size_t sz = mf->is_write ? mf->w.capacity : mf->r.size;
  size_t cur = mf->is_write ? mf->w.pos : mf->r.pos;
  int64_t next = 0;
  if (mode == MSPACK_SYS_SEEK_START)
    next = offset;
  else if (mode == MSPACK_SYS_SEEK_CUR)
    next = static_cast<int64_t>(cur) + offset;
  else if (mode == MSPACK_SYS_SEEK_END)
    next = static_cast<int64_t>(sz) + offset;
  else
    return -1;
  if (next < 0 || static_cast<size_t>(next) > sz)
    return -1;
  if (mf->is_write)
    mf->w.pos = static_cast<size_t>(next);
  else
    mf->r.pos = static_cast<size_t>(next);
  return 0;
}
off_t MemTell(struct mspack_file *file) {
  auto *mf = reinterpret_cast<MemFile *>(file);
  if (!mf)
    return 0;
  return static_cast<off_t>(mf->is_write ? mf->w.pos : mf->r.pos);
}
void MemMessage(struct mspack_file *, const char *, ...) {}
void *MemAlloc(struct mspack_system *, size_t bytes) {
  return std::malloc(bytes);
}
void MemFree(void *ptr) { std::free(ptr); }
void MemCopy(void *src, void *dest, size_t bytes) {
  std::memcpy(dest, src, bytes);
}

struct mspack_system g_mem_sys = {
    MemOpen,    MemClose, MemRead, MemWrite, MemSeek, MemTell,
    MemMessage, MemAlloc, MemFree, MemCopy,  nullptr,
};

bool DecompXMemBlock(const uint8_t *bp, size_t csz, uint8_t *out, size_t usz,
                     int wbits) {
  std::vector<uint8_t> stripped;
  size_t pos = 0;
  size_t u_acc = 0;
  while (pos + 2 <= csz && u_acc < usz) {
    uint32_t sub_u = 0x8000;
    uint32_t sub_c = 0;
    if (bp[pos] == 0xFF) {
      if (pos + 5 > csz)
        break;
      sub_u = (uint32_t(bp[pos + 1]) << 8) | bp[pos + 2];
      sub_c = (uint32_t(bp[pos + 3]) << 8) | bp[pos + 4];
      pos += 5;
    } else {
      sub_c = (uint32_t(bp[pos]) << 8) | bp[pos + 1];
      pos += 2;
    }
    if (sub_c == 0 || pos + sub_c > csz)
      break;
    stripped.insert(stripped.end(), bp + pos, bp + pos + sub_c);
    pos += sub_c;
    u_acc += sub_u;
  }

  const uint8_t *feed_ptr = stripped.empty() ? bp : stripped.data();
  size_t feed_sz = stripped.empty() ? csz : stripped.size();

  MemFile fin{};
  fin.is_write = false;
  fin.r = {feed_ptr, feed_sz, 0};
  MemFile fout{};
  fout.is_write = true;
  fout.w = {out, usz, 0};

  struct lzxd_stream *lzx = lzxd_init(
      &g_mem_sys, reinterpret_cast<struct mspack_file *>(&fin),
      reinterpret_cast<struct mspack_file *>(&fout), wbits, 0, 0x8000,
      static_cast<off_t>(usz), 0);
  if (!lzx)
    return false;
  int err = lzxd_decompress(lzx, static_cast<off_t>(usz));
  lzxd_free(lzx);
  return err == MSPACK_ERR_OK;
}

bool DecompressLzxChunk(const uint8_t *data, size_t size, size_t offset,
                        std::vector<uint8_t> &out, size_t *next_off = nullptr) {
  if (offset + 16 > size)
    return false;
  uint32_t magic = Be32(data + offset);
  if (magic != 0x9E2A83C1u)
    return false;
  uint32_t block_size = Be32(data + offset + 4);
  uint32_t total_comp = Be32(data + offset + 8);
  uint32_t total_uncomp = Be32(data + offset + 12);
  if (block_size == 0 || block_size > 0x100000 || total_uncomp == 0 ||
      total_uncomp > 256u * 1024u * 1024u) {
    return false;
  }
  uint32_t num_blocks = (total_uncomp + block_size - 1) / block_size;
  size_t table_off = offset + 16;
  size_t payload_off = table_off + size_t(num_blocks) * 8;
  if (payload_off > size)
    return false;

  struct Blk {
    uint32_t comp;
    uint32_t uncomp;
  };
  std::vector<Blk> blocks(num_blocks);
  size_t sum_comp = 0, sum_uncomp = 0;
  for (uint32_t i = 0; i < num_blocks; ++i) {
    blocks[i].comp = Be32(data + table_off + i * 8);
    blocks[i].uncomp = Be32(data + table_off + i * 8 + 4);
    sum_comp += blocks[i].comp;
    sum_uncomp += blocks[i].uncomp;
  }
  if (payload_off + sum_comp > size)
    return false;

  out.resize(sum_uncomp);
  size_t in_cursor = payload_off;
  size_t out_cursor = 0;
  int wbits = 17;
  if (block_size <= 0x8000)
    wbits = 15;
  else if (block_size <= 0x10000)
    wbits = 16;
  for (uint32_t i = 0; i < num_blocks; ++i) {
    uint32_t csz = blocks[i].comp;
    uint32_t usz = blocks[i].uncomp;
    if (usz == 0 || in_cursor + csz > size || out_cursor + usz > out.size())
      return false;
    if (!DecompXMemBlock(data + in_cursor, csz, out.data() + out_cursor, usz,
                         wbits))
      return false;

    in_cursor += csz;
    out_cursor += usz;
  }
  if (next_off)
    *next_off = in_cursor;
  return true;
}


// ---- records: where each container sits, for the web installer's release/manifest.json (codec "ue3") ----
struct Seg { uint64_t v; uint32_t u; uint64_t f; uint32_t c; int w; };  // v/u in the unpacked file, f/c in the file; w 0: stored
std::string g_name;
void Hit(const char *kind, uint64_t h, size_t at, size_t len, const std::string &src) {
  std::printf("H %s_%016llx %zu %zu %s\n", kind, (unsigned long long)h, at, len, src.c_str());
}
template <class F> void Scan(const uint8_t *buf, size_t len, F f) {
  if (len < 0x24) return;
  for (size_t i = 0; i + 0x24 <= len; ++i) {
    if (buf[i] != 0x10 || buf[i + 1] != 0x2A || buf[i + 2] != 0x11) continue;
    uint32_t flags = Be32(buf + i), virt = Be32(buf + i + 4), phys = Be32(buf + i + 8);
    uint32_t ct = Be32(buf + i + 0x10), dt = Be32(buf + i + 0x14), so = Be32(buf + i + 0x18);
    if (virt < 0x24 || virt >= 0x10000 || phys == 0 || phys >= 0x100000 || i + virt + phys > len) continue;
    if (ct >= virt || dt >= virt || so < 0x24 || so + 8 > virt) continue;
    if (Be32(buf + i + so) + Be32(buf + i + so + 4) != phys) continue;
    size_t n = size_t(virt) + phys;
    f(flags & 1 ? "vs" : "ps", XXH3_64bits(buf + i, n), i, n);
    i += n - 1;
  }
}
// the segments that hold [a, a + n) of the unpacked file: "skip|f,c,u,w;..."
std::string Src(const std::vector<Seg> &segs, uint64_t a, uint64_t n, uint64_t *first) {
  std::string s; bool any = false;
  for (const auto &g : segs)
    if (g.v < a + n && g.v + g.u > a) {
      if (!any) { *first = g.v; any = true; }
      char b[96]; std::snprintf(b, sizeof b, "%llu,%u,%u,%d;", (unsigned long long)g.f, g.c, g.u, g.w); s += b;
    }
  return s;
}
bool AddChunk(const std::vector<uint8_t> &d, size_t off, std::vector<uint8_t> &vb, std::vector<Seg> &segs, size_t *next) {
  std::vector<uint8_t> out;
  if (!DecompressLzxChunk(d.data(), d.size(), off, out, next)) return false;
  uint32_t bs = Be32(d.data() + off + 4), tu = Be32(d.data() + off + 12), n = (tu + bs - 1) / bs;
  size_t in = off + 16 + size_t(n) * 8; int w = bs <= 0x8000 ? 15 : bs <= 0x10000 ? 16 : 17; uint64_t v = vb.size();
  for (uint32_t i = 0; i < n; ++i) {
    uint32_t c = Be32(d.data() + off + 16 + i * 8), u = Be32(d.data() + off + 20 + i * 8);
    segs.push_back({v, u, in, c, w}); v += u; in += c;
  }
  vb.insert(vb.end(), out.begin(), out.end());
  return true;
}
void File(const std::string &path) {
  FILE *fp = std::fopen(path.c_str(), "rb"); if (!fp) return;
  std::fseek(fp, 0, SEEK_END); long z = std::ftell(fp); std::rewind(fp);
  std::vector<uint8_t> d(z > 0 ? z : 0); size_t got = std::fread(d.data(), 1, d.size(), fp); std::fclose(fp);
  if (got != d.size() || d.size() < 32) return;
  std::printf("F %s %zu\n", path.c_str(), d.size());
  std::vector<uint8_t> vb; std::vector<Seg> segs;
  if (Be32(d.data()) != 0x9E2A83C1u) { vb = d; segs.push_back({0, uint32_t(d.size()), 0, uint32_t(d.size()), 0}); }
  else {
    uint32_t w1 = Be32(d.data() + 4);
    if (w1 == 0x20000u || w1 == 0x10000u || w1 == 0x8000u) {
      size_t off = 0, nx = 0;
      while (off + 16 <= d.size() && Be32(d.data() + off) == 0x9E2A83C1u) { if (!AddChunk(d, off, vb, segs, &nx) || nx <= off) break; off = nx; }
    } else {
      size_t p = 12; int32_t l = Be32s(d.data() + p); p += 4 + (l > 0 ? size_t(l) : size_t(-int64_t(l)) * 2);
      if (p + 72 > d.size()) return;
      uint32_t fl = Be32(d.data() + p); p += 4 + 60;
      uint32_t gc = Be32(d.data() + p); p += 4 + size_t(gc) * 12 + 8;
      if (gc > 64 || p + 8 > d.size()) return;
      uint32_t cf = Be32(d.data() + p), cc = Be32(d.data() + p + 4); p += 8;
      if (!(fl & 0x02000000u) || cf != 4 || !cc || cc > 4096) { vb = d; segs.push_back({0, uint32_t(d.size()), 0, uint32_t(d.size()), 0}); }
      else {
        uint32_t u0 = Be32(d.data() + p); vb.assign(d.begin(), d.begin() + u0); segs.push_back({0, u0, 0, u0, 0});
        for (uint32_t c = 0; c < cc; ++c)
          if (!AddChunk(d, Be32(d.data() + p + c * 16 + 8), vb, segs, nullptr)) { std::printf("X %s chunk %u\n", path.c_str(), c); return; }
      }
    }
  }
  Scan(vb.data(), vb.size(), [&](const char *k, uint64_t h, size_t i, size_t n) {
    uint64_t f0 = 0; std::string s = Src(segs, i, n, &f0); Hit(k, h, i - f0, n, "O|" + s); });
  // the shader code Unreal packed again (FCompressedShaderCodeChunk): u32 unpacked size, u32 packed size, XMem LZX frames (0xFF..)
  std::vector<uint8_t> out;
  for (size_t q = 0; q + 12 < vb.size(); ++q) {  // no export table walk: the frame's own header is the check
    if (vb[q] != 0 || vb[q + 4] != 0) continue;
    uint32_t cu = Be32(&vb[q]), c = Be32(&vb[q + 4]);
    if (cu < 0x40 || cu > 0x800000 || c < 8 || c > cu + 1024 || q + 8 + c > vb.size()) continue;
    size_t r = q + 8, e = r + c; uint64_t us = 0; bool ok = true, last = false;
    while (r < e) {
      if (last) { ok = false; break; }
      uint32_t su = 0x8000, sc;
      if (vb[r] == 0xFF) { if (r + 5 > e) { ok = false; break; } su = (vb[r + 1] << 8) | vb[r + 2]; sc = (vb[r + 3] << 8) | vb[r + 4]; r += 5; last = true; }
      else { if (r + 2 > e) { ok = false; break; } sc = (vb[r] << 8) | vb[r + 1]; r += 2; }
      if (!sc || r + sc > e) { if (us == cu) break; ok = false; break; }
      us += su; r += sc;
    }
    if (!ok || us != cu) continue;
    out.assign(cu, 0); int w = 0;
    for (int t : {17, 16, 15}) if (DecompXMemBlock(&vb[q + 8], c, out.data(), cu, t)) { w = t; break; }
    if (!w) continue;
    uint64_t f0 = 0; std::string s = Src(segs, q + 8, c, &f0); char b[96];
    std::snprintf(b, sizeof b, "I%llu,%u,%u,%d|", (unsigned long long)(q + 8 - f0), c, cu, w);
    bool any = false;
    Scan(out.data(), out.size(), [&](const char *k, uint64_t h, size_t i, size_t n) { any = true; Hit(k, h, i, n, b + s); });
    if (any) q += 7 + c;
  }
}
}  // namespace
int main(int argc, char **argv) {
  for (int i = 1; i < argc; ++i) File(argv[i]);
}
