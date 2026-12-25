# Enslaved-NX installer

Makes the Nintendo Switch package of Enslaved-NX, the port of *Enslaved: Odyssey to the West* (Xbox 360), from your own copy of
the game, in your browser. Nothing is uploaded: the page reads your files and writes one zip.

You need:

- your Xbox 360 disc of the game, as an `.iso` or as the extracted folder;
- **title update 1** (the Xbox 360 package, or its extracted folder): the port is made from its code;
- if you have them, the DLC packages (Pigsy's Perfect 10, Classic Monkey, Ninja Monkey, Sexy Robot Trip). Give them at the
  same time: their shaders are made on this page too;
- Chrome (it can also make the movies smaller; Edge often cannot) on a PC with 16 GB of memory, about 10 GB free, and time: the game has 22,599 shaders, which takes one to
  two hours on 8 threads. Keep the tab open.

Unpack the zip to the root of the SD card and start the game with full memory (from a forwarder, or hold R while starting a
game and then the homebrew menu). Hold A+B+X+Y+L+R in the game for its options.

`python serve.py` runs the page on your own PC. How the page works and how a release is made: `docs/template-README.md`
(the template this is made from, renut_nx_ultimate_installer). Licenses and credits: `NOTICES.md`.

This repository holds no game data: no files, pictures, sounds or shaders of the game. The package's icon is cut from your own copy
(`nxeart`), and the shaders and the dictionaries that compress them are made from it on the page. *Enslaved: Odyssey to the West* is a trademark of Bandai Namco Entertainment; this project
is not affiliated with or endorsed by its owners.
