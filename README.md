# Enslaved-NX

An unofficial Nintendo Switch port of *Enslaved: Odyssey to the West* (Xbox 360), made by static recompilation with ReXGlue
and Renut's Direct3D renderer on deko3d. It also builds for Windows, which is where most of it is tested.

**You need your own copy of the game.** This repository holds no game files and no pictures of the game, and this branch no
code generated from it (the `installer` branch has the finished program, which is the game's code translated for the Switch). The Switch package is made in your browser from your own copy:
the installer is this repository's `installer` branch (`python serve.py 8193 .` there, then http://127.0.0.1:8193/ in Chrome).

## What works

- The whole game's code from title update 1, and the downloadable content (*Pigsy's Perfect 10* and the three costumes).
- 30 frames a second in handheld mode, measured on a console in chapter 1 (its fights included) and in *Pigsy's Perfect 10*.
  The 3D picture's height follows the load: 504, 612 or 720 lines handheld, 720 to 1080 docked. The HUD is always sharp.
- Movies on the Switch's video hardware (H.265, made by the installer), or the original Bink ones.
- The Switch's button pictures in the prompts when the buttons go by letter (the option in the menu).
- The options menu: hold A+B+X+Y+L+R during the game.

## Not tested

Docked mode on a console, the chapters after the first, the costumes in play and frame generation with your own
`Lossless.dll`. Reports are welcome.

## Building

[docs/building.md](docs/building.md) for the tools, [docs/Enslaved-NX-notes.md](docs/Enslaved-NX-notes.md) for this port: code
generation from your own `default.xex` and title update, the settings and why they are so, and every measurement.

## Credits

This port stands on the work of others:

- [ReXGlue](https://github.com/rexglue) and [Xenia](https://github.com/xenia-project/xenia), the recompiler, SDK and research behind it.
- [reNut](https://github.com/masterspike52/reNut) for the renderer, and XenosRecomp for the shader translator.
- ChanseyIsTheBest's `renut_nx_ultimate_base` and ports, and the ports its fixes come from: renut-nx, sa2-nx, NetherSX2_nx,
  battd_nx, bejeweled3-nx and the Zuma port, dmc_devil-nx, fnxf_xiii and fnxf_xiii-2, blur-nx, Gears-NX, LP3-nx, rr6-nx,
  F3NX and kameo-nx. [docs/base-README.md](docs/base-README.md) and [docs/ultimate-fixes.md](docs/ultimate-fixes.md) name each one.
- [Kenney](https://www.kenney.nl)'s Input Prompts (CC0) for the button pictures.

Licences: [LICENSE](LICENSE) (GPL-3.0) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

*Enslaved: Odyssey to the West* is a trademark of Bandai Namco Entertainment. This project is not affiliated with or endorsed by
Bandai Namco, Ninja Theory, Microsoft or Nintendo.
