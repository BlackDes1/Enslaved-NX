// enslaved-nx (2026-12-25, the user): the Switch's button pictures (Kenney's Input Prompts, CC0) in the game's prompts, while
// the buttons go by letter ("Xbox button layout" off in the options menu, input_xbox_layout). The game's textures stay as
// they are in its memory: the cells that hold a button are replaced in the upload's copy, found by the level 0's hash.
// Included by textures.cpp alone.
#pragma once

#include <rex/cvar.h>

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <string>
#include <vector>

REXCVAR_DEFINE_STRING(enslaved_button_pictures, "auto", "Enslaved",
                      "The buttons in the game's prompts: \"auto\" (the Switch's while input_xbox_layout is false, else the "
                      "game's own), \"switch\" or \"xbox\"");

namespace enslaved::button_pictures {
struct Cell {
  uint8_t level, x, y, width, height;  // blocks
  uint32_t at;
};
struct Picture {
  uint64_t hash;
  uint16_t width, height;
  uint8_t first, count;
};
#include "renut_engine/gpu/render/enslaved_button_pictures.inc"

inline bool g_on = false;              // the renderer's lock guards these two
inline std::vector<uint32_t> g_seen;  // textures of the pictures' sizes, made again when the choice changes

// A DXT5 texture of one of the pictures' sizes.
inline bool MayBe(bool dxt5, uint32_t width, uint32_t height, uint32_t levels, uint32_t depth) {
  if (!dxt5 || depth != 1) return false;
  for (const Picture &p : kPictures)
    if (p.width == width && p.height == height) return levels == 1 || width == 32;
  return false;
}

inline void Seen(uint32_t texture_va) {
  if (std::find(g_seen.begin(), g_seen.end(), texture_va) == g_seen.end()) g_seen.push_back(texture_va);
}

inline const Picture *Find(const uint8_t *blocks, uint32_t row_pitch, uint32_t width, uint32_t height) {
  uint64_t hash = 1469598103934665603ull;
  for (uint32_t y = 0; y < height / 4; ++y)
    for (uint32_t x = 0; x < width * 4; ++x) hash = (hash ^ blocks[y * row_pitch + x]) * 1099511628211ull;
  for (const Picture &p : kPictures)
    if (p.hash == hash && p.width == width && p.height == height) return &p;
  return nullptr;
}

inline void Replace(const Picture &picture, uint32_t level, uint8_t *blocks, uint32_t row_pitch) {
  for (uint32_t i = 0; i < picture.count; ++i) {
    const Cell &c = kCells[picture.first + i];
    if (c.level != level) continue;
    for (uint32_t y = 0; y < c.height; ++y)
      std::memcpy(blocks + (c.y + y) * row_pitch + c.x * 16, kBlocks + c.at + size_t(y) * c.width * 16, size_t(c.width) * 16);
  }
}

// Once a frame: true when the choice changed; g_seen are then to be released.
inline bool Changed() {
  const std::string &choice = REXCVAR_GET(enslaved_button_pictures);
  const bool on = choice == "switch" || (choice != "xbox" && rex::cvar::GetFlagByName("input_xbox_layout") == "false");
  if (on == g_on) return false;
  g_on = on;
  return true;
}
}  // namespace enslaved::button_pictures
