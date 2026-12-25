# Enslaved-NX notes

Title 4E4D07F1, media 68F2B28B, Unreal Engine 3, base renut_nx_ultimate_base. Internal target name stays `renut`.

## State, 2026-12-23
- PC build (SDK renderer, RENUT=OFF) compiles and links. First boot (17:56 local): D3D device, guest threads and audio
  start; it stopped at the first call into NTJobCode.xex, which had no recompiled code.
- NTJobCode.xex (base 0x88000000) is now a [[modules]] entry: app/renut_manifest.toml, app/ntjobcode_config.toml.
  Two hand-registered functions there, 0x8801D300 and 0x88016018 (evidence in the file). On the PC the module is a DLL:
  app/src/module_codegen_checks.cpp is its copy of the title's codegen checks.
- tools/built_ptr_scan.py: 0 candidates.

## Build on this PC
- `cmd` resolves to MSYS2's script: always start %ComSpec%. 15 GB RAM: 8 jobs.
- tools/build_glslang.bat has to run once before the first PC build.
- The first PC build relinks rexglue, so it generates the code again and repeats post_codegen (about 35 minutes).
- app/src/renut_off_stubs.cpp: what shared code calls in Renut's files, for RENUT=OFF builds only.

- ../win/build_pc.ps1 leaves the generated code alone (RENUT_SKIP_CODEGEN) unless it gets -Codegen: needed after an edit
  of the manifest or a config, about 40 minutes.
- dxc-bin (Renut's shader compiler, renderbag/dxc-bin) is not in the base: put it in
  app/thirdparty/reblue-XenosRecomp/thirdparty/.

## Direct3D (XDK 2.0.9328, D3D9LTCG)
- Function map: tools/renut_hook_map_enslaved.txt; tools/renut_remap_enslaved.py moved Renut's hooks and device offsets
  to this game (lines marked enslaved-nx). Link-time code generation dropped constant arguments: CreateDevice, ClearF,
  Resolve, BeginTiling, EndTiling, BeginIndexedVertices and SetShaderGPRAllocation have adapters of their own.
- Shaders are built with RENUT_VERTEX_INPUTS_MORPH (Unreal's morph targets), translator and renderer alike.
- State tables {getter, setter, default}: kRenderStateTable = 0x831A9B00 (101 records: 10 placeholders, then 91 in the
  base's order; every signature lead agrees with its place), kSamplerStateTable = 0x831A9FC0 (20). Their distance,
  0x4C0, is the base's too.
- Device: the vertex shader's float constants at +0x780, the pixel shader's at +0x1780 (sub_82A87868, sub_82A87940) and
  the blend controls at +0x2938 (sub_82A827B0), as in d3d.h. The private part moves: IndexBuffer +12612 (Nuts & Bolts
  12444, so +168, the shift Blur's 2.0.11164 has).
- Unreal's render layer calls Direct3D from 0x829EEF18-0x829F9BC8.
- Shaders: 20,424 on the disc, 22,395 with the DLC (../shaders_raw; found by tools/dmc_ue3_shader_scan.cpp).

## Decisions
- Shadow striping: ShadowDepthBias .175 instead of the disc's .012, ON by default (the user, 2026-12-23). Tool and
  evidence: ../shadow_fix. In the runtime: enslaved_shadow_fix (sdk host_path_file.cpp patches the value as
  Coalesced_*.bin is read; the file is not written).
- Frame rate: 60 at most (chapter 13 is reported to break above it; the disc allows 62).

## Console, 2026-12-24 (handheld, 720p, no PGO, no LTO)
- The user's own first run: 10 minutes, no crash, no dropped draw, 8-22 fps in play, 205 draws waited for a shader.
- With the DKSH cache made on the PC (out/dksh/full.bin: 140,173 variants, 275 MB, version 2; the lists, the predictor's
  three best pipelines a pixel shader, the generic ones): 0 shaders compiled on the console, 15-25 fps in a later save.
- Heaviest view (about 1,750 draws a frame): 15 fps, GPU 38 ms, render thread 25 ms. The game thread is the longest there,
  as it waits 2.6 ms a frame at most for the renderer.
- Profile (out/console/run6, 3,872 samples): main thread 30 %, Unreal's render thread 24 %, the audio mixer 12 % (five
  functions of 82DBxxxx are half of it), Renut's render thread 11 %. Flat: no guest function over 3 % but in the mixer.
- The network pad is player 2: `input_single_player` (in the defaults now). Xbox positions: Xbox A is the Switch's B.
- tools/switch_remote.py reads an FTP login from a JSON file named in out/switch_ftp_config.txt (not in the repository).

## Performance work without PGO/LTO (2026-12-24)

Console, one static spot at the save's first checkpoint (about 1,760 draws a frame), same NRO in one session, handheld at
CPU 1020 / GPU 460.8 / memory 1331 MHz. Unreal's render thread (XT@822BA0C8) has 86 % of a core there and limits the frame;
the GPU needs 38 ms. Walking on, the main thread limits (89 %).

| Change | fps | Decision |
| --- | --- | --- |
| Three cores for the game, core 3 for the system | 15.3 to 15.5 | before |
| `banjo_system_core = 2` (four cores) | 16.0 to 16.2 (+5 %) | on |
| `ssasr_submit_worker` | 15.6 to 15.7 against 16.1 (-3 %; render 23.0 against 20.8 ms) | stays off |
| `kernel_handle_lookup_striped` | 16.0 to 16.2 against 16.1 | no difference, stays off |
| `switch_thread_cores`: render thread or audio mixer to core 3 | 16.2 to 16.3 against 16.1 to 16.4 | inside the noise, off |
| **Machine copies (649), promotions (456), no-cache sites (90), texture unbind marks**, one build | **20.9 to 21.3 against 16.1 to 16.4 (+30 %)**; walking 29.7 against 25 | on |

- Unreal's render layer has Direct3D's "SetTexture(NULL) for 16 slots" compiled in at 829EFD70, 829F00D0 and 829F95D0. It
  sets no dirty tag, so the renderer's marked compare (ssasr_renut_host50 #2) turned itself off seconds after each start.
  The three are hooked now and mark the slots (hooks/state.cpp). The hook macro must stand in full in the source: the
  post-codegen tools find hooks by their text, and a macro of our own around it let a copy inline the function.
- The indirect call census (PC, 420 s, 1.18 billion calls, 10,430 sites) filled `app/indirect_promotions.txt` (456 sites) and
  `app/indirect_no_cache.txt` (90 sites).
- 651 functions of the console profile (run6) have machine copies (`app/src/cpu/hot/localized_bulk.txt`); memcpy and memset
  have the base's natives (`hand.txt`).
- First console build with the copies stopped at its first script call (call to 0 at 8227586C, ProcessEvent). Cause: the
  base's `localize_native.py` counted the register stores of one target of a three-target promoted call for the whole line
  while another target stores none, so the next call handed r24, r26, r29 and r31 over stale. Fixed in `dirty_sets()`.
  Only a build with the copies in place shows it: the PC guard stops at real calls. From now on the PC build used for
  checking has `-DSASRT_HOT_IN_PLACE=ON` once before every console build; it stopped at the same place in 2 seconds.

## fnxf_xiii and fnxf_xiii-2 read for ideas (2026-12-24)
github.com/recomp-nx (GPL-3.0), 132ef3f and 447c959. Both began at reNut and take codegen passes from the ultimate base, so
nearly all of their CPU work is in the base already: the lock-free ring with draw runs, no `dmb` around interlocked pairs,
the render thread asleep on an address, statics without a guard, native D3D setters, the hand-overs.
- Taken: the proof that a draw overwrites its whole target (their `ColourDrawOverwritesLocked`), used here for the view
  carry: `enslaved_sync_skip_overwrite`.
- Looked at and left: `dead_lr_stores.py` (30,161 of 212,650 stores would go here, none of them in the machine copies, which
  are the hot code), the colour hand-over's full-screen shader list (Unreal resolves with an exponent bias, which a
  hand-over cannot scale), their tiled caching (slower there and here off), adaptive physics and AI rates, dynamic
  resolution and shadow distance (change the game or the picture).

## GPU time, heaviest view at the first checkpoint (38.4 ms at 460.8 MHz; `renut_gpu_profile`, `deadpool_frame_diag_at_s`)
| Work | ms |
| --- | --- |
| Scene draws, 1280x720 (1,646 a frame; 459 of them the depth pass, 1.9 ms) | 23.0 |
| `SyncColorView`: 5 carries between the 8888, 1010102 and 7e3 views of one EDRAM area (1 in a simple view) | 3.8 |
| Final post pass and overlay | 3.5 |
| Colour resolves (two of the 7e3 scene) | 2.3 |
| 322x182 blur (one pass is 1.7) | 1.8 |
| Depth resolves, shadow maps, the rest | 4.0 |

The last carry of each frame goes into the view the final pass then overwrites whole: left out now, exact. Three of the
other four could be limited to the 128x160 area they are for. That is not exact against today's picture: outside it the
scene would keep the host's 16-bit floats where the 360 (and today's build) rounds to 7e3. The user's decision.

## Second performance build, console A/B (2026-12-24, same spot, one NRO, one session)
| Setting | fps, heaviest view | GPU ms | Decision |
| --- | --- | --- | --- |
| 1,252 machine copies, 23 look-ahead rules, 27 silent stores, `enslaved_sync_skip_overwrite` | 21.6 to 21.9 (the build before: 20.9 to 21.3) | 37.4 (38.5) | on |
| the same, `enslaved_sync_skip_overwrite = false` | 21.4 to 21.6 | 38.5 | - |
| `memory_trail` (594 loads) | 21.0 to 21.5; main thread's CPU -4 %, the render thread's the same | 37.5 | off, its loads out of the code |
| `rr6_frames_ahead = 1` with `sasrt_renut_kick_stream_copies` | 21.1 to 21.5 | 37.4 | stays 0 (the copies cost more than the wait) |
| `switch_yield_backoff_exempt` for the render thread, and with the job threads | 21.6 to 21.9 | 37.4 | no difference, off |
| `switch_thread_cores = "XT@822BA0C8=0xF@3"` | 21.7 to 22.0 | 37.4 | inside the noise, off |

What limits there now: Unreal's render thread 39 ms of a 46 ms frame (two thirds of it the game's own code, flat: no
function over 4 %), the GPU 37.4 ms.

## Third performance build: 29 fps in the heaviest view (2026-12-24, evening, no PGO, no LTO)

Same spot (first checkpoint of the save, standing still, handheld 720p), one NRO (renut_r5) for the A/B rows, 40 s each:

| Setup | fps | GPU ms | Render thread ms | Draws |
|---|---|---|---|---|
| start of the day | 16.1 to 16.4 | 38.4 | | 1,760 |
| region carries, machine copies, no occlusion | 22.9 | 34.6 | | 1,760 |
| real occlusion queries, kicks every 300 draws, bounded wait | 27.6 to 28.1 | 30.8 | 14.3 | 946 |
| and `banjo_display_sync_no_late_snap_multi` | 29.1 | 30.9 | 14.4 | 948 |
| the same, `enslaved_occlusion_wait_us = 0` | 26.6 | 31.9 | 17.1 | 1,155 |
| the same, `ssasr_submit_worker` | 28.1 | 31.1 | 15.3 | 953 |
| the same, `renut_format_7e3_rg11b10` (not exact) | 29.6 | 28.8 | 14.3 | 952 |
| the defaults: SMAA and dynamic resolution on | 29.1 | 32.0 | 14.4 | 948 |
| the defaults with FXAA | 29.1 | 31.8 | 14.4 | 946 |

- The log's own 10 s report holds the game for 115 to 190 ms once in each window (the only frame over 62 ms there): about
  0.4 fps of every row. Logging is off in the defaults, so a player does not have that pause.
- Walking for 4.5 minutes with the defaults (report every 30 s): 28.98 to 29.74 fps in every window after the loading.
- Not a gain: thread priorities, `kernel_critsec_direct_futex` + `thread_mutant_acquire_fast` +
  `kernel_handle_lookup_striped`, the morph job in host code (the render thread waits 0.8 ms less, fps the same).
- The frame limiter was the last 1.3 fps: a frame of 34 to 35 ms missed its place on the 60 Hz grid every ten frames or so
  and was held up to 16 ms. Pacing is not exact with the key: some frames stay on screen for three refreshes, not two.

PC guard run guard3 (300 s, the code generated with `BLUR_LOCALIZE_ABI_TRUST` and `BLUR_NX_R1_ASSUME`): 138,548 calls
compared, 0 differences; late forms: 222 M addresses and 18 M lanes, 0 differences.

## H.265 movies on the console (2026-12-24)

NVDEC decodes them and the picture is right (01_10_ESCAPE_POD shown in place of the start logo Ninjatheory.bik, looked at on
screenshots). Such a test ends in an access violation at guest 0x0500xxxx after 12 to 16 MB of the movie: the game loads its
START movies into memory of a fixed size, so only a short movie can stand in for one. The movies of the story are read
from the file. A movie's `.bik` must not lie beside its `.bik.hevc`: the plain file wins.

## Hand-offs for the base

- Occlusion queries of a UE3 game: real counts need early kicks (`enslaved_kick_draws`) and a bounded wait
  (`enslaved_occlusion_wait_us`); without both the counts come too late and the game draws everything.
- `tools/ntjob_natives.py`: host code for functions of a second module, whose symbols a `REX_HOOK_RAW` does not reach.
- `banjo_display_sync_no_late_snap_multi` belongs on for a 30 fps game whose frames take 33 to 35 ms.
- `enslaved_wait_census`: who waits for whom, by guest caller.

The final check of the evening (renut_r6, the keys above now in `app/katamari_switch_defaults.toml`, none of them in the
player's file; SMAA, dynamic resolution): 29.36 fps over 30 s in the heaviest view. Unreal.bik as H.265 (149 frames)
plays to its end: 3.0 ms decoding and 0.5 ms copying a frame, every frame from the read-ahead, no crash.

## 30 fps (2026-12-25, still no PGO, no LTO)

fps here leaves out the log report's own pause of 0.1 to 0.2 s in each 10 s (`win/pace.py`). Heaviest view, handheld:

| Setup | fps | GPU ms | 3D height |
|---|---|---|---|
| fixed 720 lines, SMAA | 28.8 | 34.4 | 720 |
| yesterday's defaults | 29.4 | 32.0 | 684 to 720 |
| and `enslaved_frame_catch_up_ms = 12` | 29.7 | 32.1 | 684 to 720 |
| and dynamic resolution for 32 ms, the GPU alone | 29.9 to 30.0 | 29.3 | 684, at times 648 |
| fixed 720 lines, `renut_format_7e3_rg11b10` (not exact, off) | 30.0 | 32.4 | 720 |

- `enslaved_frame_catch_up_ms` (display_sync.cpp): the frame cap keeps one schedule on the 60 Hz grid. Before, each frame's
  time counted from the end of the one before, so a frame 1 ms late was never made up: 33.3 ms on average gave 29.7 fps.
  Frames shown for exactly two refreshes: 293 of 296 (275 of 291 before).
- Slower or no gain: kicks every 200 or 450 draws (300 stays), `rr6_frames_ahead = 1` with stream copies, an occlusion wait of
  4 or 8 ms, `ssasr_gpu_preshader` with `_rcp` (15 fps), `ssasr_gpu_fetch_scale_spec` with `ssasr_gpu_texel_step_size`,
  `sasrt_gpu_lazy_depth_resolve`.
- The costs of today's switches, same session: without region carries 26.8 fps, without real occlusion queries 23.0 fps.

Pictures: the view at the checkpoint with region carries, real occlusion and the shadow fix each off, against all on (moved
onto each other, blurred by 8 pixels at half size): mean difference 0.9 to 1.7 of 255, no patch and no missing object. The
camera sways, so an exact comparison is not possible there. The blue lamps on the floor blink; they are no fault.

Movies: 16 of the game's movies as H.265 are on the test console (NAME.bik.hevc, 613 MB); the originals are beside them
as NAME.bik.org. 01_09_ENGINE_SMASH, put in place of the loading movie, played 14 s (more than 419 of 655 frames, until the level was loaded) at 30 fps with the right picture.

Dynamic resolution then got F3NX's faster values (down after 0.5 s, average weight 0.15, down to the step-up limit): 29.99 fps in
the heaviest view; walking for 4.5 minutes 29.67 to 29.87 fps in every 30 s, the report's pause included (29.43 to 29.82 before).

## Title update 1 and the DLC (2026-12-25)

- The port is recompiled from title update 1's program (needed by Pigsy's Perfect 10). The update's files go into `update/`
  beside the NRO or exe. Without them the game stops with a message (renut_app.h, OnPostLoadXexImage: the PE header's
  offset is 0xF8 in the update's image, 0xF0 in the disc's); checked on the PC.
- PC, guard build: Pigsy's Perfect 10 starts from the DLC menu and is playable (260 s); the base game's first chapter runs
  (420 s): 157,516 calls of machine copies and 571,612,724 stack forwards compared, 0 differences.
- The DLC keeps its own save (DLC1SAVE beside MAINSAVE).
- The update's program holds 204 new shaders; `tools/shader_cache_merge.py` adds them to the 22,395 without a full
  translation. cmake writes `build.ninja` again after an edit of CMakeLists.txt, which drops `win/reuse_shaders.py`'s
  change: give `build_pc.ps1 -Reuse pc-renut`, else 22,599 shaders are translated again (hours).
- First console start with the update: a crash 40 s in, as a loading movie opened (bad call to 0, lr 82339BC8). The game's
  own race: a thread object with the self-delete flag was freed before its creator had read the handle.
  `app/src/cpu/enslaved_thread_race.cpp` makes the thread wait for its creator. Not yet checked on the console.
- The NRO's strings named the build PC's folders (a user name): `-fmacro-prefix-map` in app/CMakeLists.txt.
- The thread race's fix is checked on the console: more than ten starts since, no crash.

## PGO + LTO, shaders made beforehand, button pictures (2026-12-25, afternoon)

Handheld, 10 s windows, the log report's pause left out (`win/wins.py`):

| Build | Heaviest view, fps | Render thread ms | Pigsy, entering | Pigsy, playing |
|---|---|---|---|---|
| title update, no PGO | 29.85 to 29.99 | 14.3 | 22 to 27 | 29.7 to 30.1 |
| PGO + LTO, same session | 30.01 to 30.06 | 9.1 | 29.6 to 30.0 | 29.6 to 30.1 |
| and 504 lines at the lowest, all variants | 30.01 to 30.05 | 9.3 | 29.8 | 29.9 to 30.1 |

- Training: two console sessions (the first checkpoint's walk, Pigsy's intro and yard), `out/pgo_streams2`. The build folder
  recompiles only changed sources when the profile changes (ninja does not watch .gcda files): the unchanged ones keep the
  counts of the first training (`out/pgo_streams`, the same scenes and code). `pgo_profile_check.py`: 0 functions lost.
- Pigsy's first run compiled 230 variants on the console (0.5 s each; 31 with a draw waiting, in boost mode, which slows the
  GPU). `tools/deko3d_ue3_variants.py` makes them for every shader: vertex layouts by attribute locations, the pixel
  shaders' output mask with and without the depth test. The cache holds 302,894 variants (605 MB); 0 compiled since.
- Button pictures: `tools/enslaved_button_pictures.py` (Kenney's Input Prompts, CC0) and
  `app/src/renut_engine/gpu/render/enslaved_button_pictures.h`. Eight textures of the game, found by hash, get new cells in
  the upload's copy while `input_xbox_layout` is false; `enslaved_button_pictures` = auto, switch or xbox.
- Pigsy's own menu is black behind its lines until something is chosen: the PC shows the same.

## Fights, movies after the title update, the release (2026-12-25, evening)

Chapter 1's first fight, handheld, `CH1_BasicCombat` played by a script (block, blows, dodges) for about four minutes. The
10 s log's own pause (its longest frame) is left out; frames a second of each 10 s window:

| Build | Windows of the fight | Heights |
| --- | --- | --- |
| before | 29.29 to 30.11, nine of 25 under 29.9 | 504 to 720 in seven steps |
| three heights, down at 30 ms | 29.40 to 30.11, one of 20 under 29.9 | 504 / 612 / 720 |
| the same, trained with the fight | 29.06 to 30.12, two of 24 under 29.9; 0 shaders compiled | 504 / 612 / 720 |

- **A change of height was the drop**: 14 of the 16 frames over 45 ms that the render thread held came with one. Only two
  settable scale codes exist, so with seven heights nearly every step gave a code another height and made its targets again
  (45 to 106 ms). With three heights each has its code, and `sasrt_retire_*` keeps every set.
- The height now goes down at 30 ms of GPU time, before a frame is late, and up after 3 s with 2 ms of room.
- The PGO training had never seen a fight: its functions were built for size. It is now two sessions: the fight, then Pigsy.
- What is left are single frames of the game thread (70 to 80 % busy in a fight, no function over 3.5 %).
- **H.265 movies stood still at their first picture with title update 1.** Its Bink code copies only the 16 x 16 blocks the
  decoder marks as changed (r4, pitch r5) and skips a frame of which 0 % changed (r3). The hook filled neither. Seen on
  the PC with a drawn test picture (`enslaved_hevc_log`), then on the console: Unreal's logo and `01_09_ENGINE_SMASH` play.
- Release: the NRO carries an icon of our own; the installer cuts the game's from the player's `nxeart`. The shader
  dictionaries are made on the page from the shaders it has just made (62 MB of GLSL; 65 with the trained dictionary).
- **Thread priorities** (`switch_thread_priorities`, the game thread and UE3's threads at 0x3A, sound and physics at 0x3B):
  one run of the same fight each, one build. 23 windows: 30.05 fps on average, the lowest 29.84 (without: 22 windows, 30.00
  and 29.06); 99th percentile 38.0 ms against 42.3. It was no gain on 2026-12-24 in the still view, before the fight was
  measured. On since then.
- **The console froze whole once in eleven starts** (HOME and network too), during level loading, in the second of the
  guest memory's page-by-page fallback (`[gm] fallbacks`, 0xD401). It took a page whose map had failed for "already mapped"
  without asking; a page missing in truth faulted for ever, on sound threads above the system's own. `HealHole`
  (`guest_memory_switch.cpp`) asks the kernel, maps the page at its first access, and sleeps while it cannot. Test:
  `switch_gm_test_holes = 3` punches holes; over 1,152 were mapped in one run of the fight and the game went on. What made the
  first map fail is not known; the log now says what it met (`the first page-by-page failure met state`).
