# Enslaved-NX: what is not exact, and the censuses

Census run: PC, 2026-12-24, 600 s, title, menu, the opening cutscene and the start of chapter 1 (out/pc_runs/census1).
One scene set only: no fight, no later chapter yet.

| Item | Measured | Now | Decision |
|---|---|---|---|
| CG-13, one flush mode (`BLUR_FPCR_ONE_MODE`) | 58 of 59 windows met scalar denormals, at most 1,770 of about 210,000 regions a second; about 419,000 mode switches a second would come back without it | ON on the Switch | Not decided. The main sites are dot products and scales (sub_8236EF80 57 %, sub_82278418 20 %); what they compute is not read yet |
| Relaxed floats (step 7 g) | 993,549 of 1,980 M single operations had an input that is not a single; 255,982 differ by one ulp or less, 0 by more, 0 NaN or infinite | off | The user's |
| Float copies' flush (7 h) | 15,506 denormal singles in 600 s | off | Stays off: the rule is 0 in every window |
| `kernel_handle_lookup_striped` (7 k) | 26,225 handle lookups a second, 258 found the lock taken | off | Worth turning on after a check run |
| `kernel_critsec_direct_futex` | 34 waits a second | off | Stays off |
| `thread_mutant_acquire_fast` | 4 waits a second | off | Stays off |
| `thread_event_pulse_exact` | 0 | off | Stays off |
| Audio channels | all six filled (1,875 of 3,751 frames each) | six mixed | `audio_speaker_config = 1` is still to be tried |

Second round (2026-12-24, the user's word: every improvement of the base; not measured on the console yet):

| Item | Measured (PC) | Now |
|---|---|---|
| `BLUR_NEAR_EXACT` #1, #2, #5, #17, #19 | census1, 600 s: 0 signalling NaNs, 0 NaNs into integers, 0 XER[SO] copies, 0 divisions by zero | on; in every Switch build since 2026-12-24 |
| `BLUR_NEAR_EXACT` #41, #42 | 56,926 compares with a NaN; 27 M of 309 M vector max/min lanes differ | stays off |
| `BLUR_NX_R1_ASSUME`, `BLUR_LOCALIZE_ABI_TRUST` | checked by the guard run guard3 (r1 checks on every assumed call) | in the code generated on 2026-12-24, 16:24 |
| `enslaved_sync_region` | the view carries copy the distortion pass's rectangle only; a use outside it makes the view whole first. Assumed: Unreal's quad stays in its own rectangle | on; picture compared on the console 2026-12-25: no patch, no missing object |

The guard run guard2 (300 s, every copy against its original) reported two differences, both races, read in the code:
sub_822430B0 leaves in r10 the GPU's read position of a ring it waits on (r10 is dead at its return); sub_82D9F130 (a TLSF
allocator) writes into the null block that all heaps of all threads share, whose links nothing reads.

Exact forms checked in the same run: stack forwards 855,776,292 loads, 0 differences; the device layout guard retired after
32 clean looks.

Calling convention: `cc_entry_census.py`: none of the 29,284 pointer-reached functions reads v0 or v32-v63 on entry.
`cc_exit_census.py`: 819 of 44,495 sites. 812 are `mfcr`, whose cr6 field alone is used; 7 are in sub_82549EE8, where
`vpkuwus128` / `vpkuhus128` write the whole register (the tool counts the destination as read). Value-independent.

Changes the picture, ON by the user's word: `enslaved_shadow_fix` (2026-12-23).

The guard run guard3 (300 s) with `BLUR_NX_R1_ASSUME` and `BLUR_LOCALIZE_ABI_TRUST`: 138,548 calls compared, 0 differences.

Not exact in pacing or picture, on: `enslaved_frame_catch_up_ms` (a late frame is made up by a shorter one),
`banjo_renut_dynamic_resolution_handheld` / `_docked` (the user, 2026-12-24), SMAA. Off, the user's decision:
`renut_format_7e3_rg11b10` (the scene without alpha, GPU -2 ms).
