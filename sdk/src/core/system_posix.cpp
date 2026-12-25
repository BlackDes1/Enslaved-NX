/**
 * @file        core/system_posix.cpp
 * @brief       POSIX implementations of rex/system.h platform helpers.
 *
 * @copyright   Copyright (c) 2026 Tom Clay
 * @license     BSD 3-Clause License
 */

#include <cstdio>

#include <rex/system.h>
#if defined(__SWITCH__)
#include <string>

#include <switch.h>
#endif

namespace rex {

// TODO(tomc): add linux support for showing a native message box
void ShowSimpleMessageBox(SimpleMessageBoxType type, std::string_view message) {
  const char* level = "INFO";
  switch (type) {
    case SimpleMessageBoxType::Help:
      level = "INFO";
      break;
    case SimpleMessageBoxType::Warning:
      level = "WARNING";
      break;
    case SimpleMessageBoxType::Error:
      level = "ERROR";
      break;
  }
  std::fprintf(stderr, "[%s] %.*s\n", level, static_cast<int>(message.size()), message.data());
  std::fflush(stderr);
#if defined(__SWITCH__)
  // enslaved-nx (2026-12-25): the console's own error window. stderr goes nowhere there, so a missing game file only
  // closed the game.
  if (type == SimpleMessageBoxType::Error) {
    const std::string text(message);
    ErrorApplicationConfig config;
    if (R_SUCCEEDED(errorApplicationCreate(&config, text.c_str(), nullptr))) {
      errorApplicationShow(&config);
    }
  }
#endif
}

}  // namespace rex
