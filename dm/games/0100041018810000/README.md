# WRC Generations – The FIA WRC Official Game (`0100041018810000`)

Update 1.2.2 (v262144), SDK 13.3.0, on NVN. **Kylotonn's engine** (KT Racing): its files in PPKG archives (`Switch/PKG`, LZ4 blocks), its levels in `.pws` files, FMOD and Wwise for sound, a task scheduler built on enkiTS. The survey's "Unreal 4" marker is a string in `main`; nothing else of Unreal is there.

On the Mac (2026-11-06): the KT Racing and WRC logos, the title over its service-park scene, the main menu, Quick Play's setup (rally, stage, time of day, weather, car) and a stage (Monte Carlo shakedown) driven with the keyboard, at 30 fps, and at about 45 fps on an M1 with `present_interval display`. The iPhone has not been tested.

## What it needs

| Setting | Where | Why |
|---|---|---|
| `mem_reserve 0x140000000`, `mem_alias 0x58000000`, `mem_stack 0x10000000`, `app_pool 0xCD500000`, `sys_resource 0x1000000` | [`game.tsv`](game.tsv) | the iPhone layout: a 3.1 GB heap (`SetHeapSize 0xc6400000`) beside a 1.38 GB alias region ([Memory](#memory)) |
| the arena cut (four `mov w1, #0x40000000` → `#0x10000000`) | [`patches.py`](patches.py) | four 1 GB engine arenas would not fit an iPhone's address space ([Memory](#memory)) |
| the scheduler cuts (`ldaddal` + `dmb ish` at `main+0xfcd730`, `+0xfcdf4c`, `+0xfcdf80`) | `patches.py` | the task scheduler's sleep and wake race on Apple cores ([Threads](#threads)) |
| [`dual_want.tsv`](dual_want.tsv) | profile | three pixel shaders the game blends with their output 1 as the second source, noted with `DM_NVN_DUAL_WANT` |
| `present_interval display` | `game.tsv` | 60 fps: the game asks for interval 2 and steps by the time a frame took ([Frame rate](#frame-rate)) |
| `depth_mode zero` | `game.tsv` | the game calls `nvnDeviceSetDepthMode` with near 0 (the NSP script's region check) |

## Files

- RomFS: 742 files, 14.25 GB: `Switch/PKG` (52 PPKG archives, 6.1 GB), `Switch/LEVELS` (37 `.pws` files, 7.1 GB), `Switch/SOUNDS` (FMOD banks), `Switch/MOVIES`. The update's archives are `CHUNK_<n>_PATCH<nnnn>.PKG` beside the base ones. The five DLC NSPs are licences only, no content.

## Shaders

- **Current:** 1,218 shaders from the PPKG archives' LZ4 blocks, their programs' vertex / pixel pairs from their order: [Code areas followed by their control sections in Kylotonn's PPKG archives](../../../docs/reference/shaders.md#code-areas-followed-by-their-control-sections-in-kylotonns-ppkg-archives). All 134 shaders of the first minute are among them.
- **Open:** `55e6b3021735864d` fails to translate (`SPIRV-Cross threw an exception: Subgroup builtins are not available in this type of function`, [Subgroup operations rewritten for a one-lane subgroup](../../../docs/reference/shaders.md#subgroup-operations-rewritten-for-a-one-lane-subgroup)); it is first loaded in a stage. `85ecdf89e0ba54ed` loses one `texture2D` read (`Failed to find handle source for bindless access`).
- **Current:** tessellated draws replay with [Tessellation stages drawn without a Metal tessellator](../../../docs/reference/shaders.md#tessellation-stages-drawn-without-a-metal-tessellator) (pull request #2426, merged on main as `48dca7a4` with triangle domains and every spacing): all 9 domain shaders are quad domains, all translate (`55e6b3021735864d` with the one-lane subgroup rewrite, which now covers domain shaders), and `2841793b262e235a`, which reads no control point and no per-patch output, is rewritten since `dmsh_tess.domain()` gives it an empty `main0_patchIn` (main refused it, 8 red lines a stage). That pair (vertex `acd9a7ae819f75e8`, hull `58cd196a7217729c` with one point a patch, fragment `58c35ab6ccd76bd7`) writes depth only, into 256-pixel tiles of a 1024×1024 depth target. On the Mac in the Portugal shakedown on main: no refused draws, no red line, 1 to 214 entries a drawn patch depending on the view, GPU 18-23 ms a frame over the long frames (17 with that pair skipped). The grey frame with a red cross seen once while driving came with the car off the road (the game's "Return to the track" countdown); it cannot come from this depth-only pass. **Open:** whether the gravel ruts and water splashes the iPhone lacked are back (a wet stage not tested), and the cost on the phone.

## Rendering

- **Resolved:** the graded scene drew black under its HUD: the colour table (32x32x32 RGBA16F) is built from 2D copies into its slices, [A 2D texture copied into a slice of a 3D texture](../../../docs/reference/rendering.md#a-2d-texture-copied-into-a-slice-of-a-3d-texture).
- **Resolved:** the cars drew black: the light probes are encoded into BC6H at run time through RGBA32_UI textures over their storage and copied into the 64-cube probe arrays (ser 1665, 128x128; 1666, 32x32), [A BC texture written through an uncompressed texture over its storage](../../../docs/reference/rendering.md#a-bc-texture-written-through-an-uncompressed-texture-over-its-storage).
- **Resolved:** the cars looked like chrome in the menus and the title and flat in stages on the phone: the probes' prefiltered levels were written through a 2D array over the cube's storage, [A cube and a 2D array over the same storage](../../../docs/reference/rendering.md#a-cube-and-a-2d-array-over-the-same-storage).
- `2414` (1024x1024 Depth32, sampled with LESS by the lighting and the probe relighting) is cleared to 0 once and then only gets thin strips from a full-width quad each frame; the sun's shadow map is `2415` (1024x512, two 512x512 cascades). Forcing `2414`'s clear to 1 changed nothing visible, so it is not what the lighting lacked.

## Memory

- The engine reserves four arenas of 1 GB each at start (`main+0x10d0b68`, through the reserve at `main+0xf8159c`, which stores the size at arena +0xc) and commits them 2 MB at a time with `AllocateMemoryPages` (`main+0xf815a8`, no check against the size). With the 3.1 GB heap that is 7.4 GB of address space. On a Switch the heap is backed by memory when it is set, so the four arenas can map only what the pool leaves, about 0.1 GB; at boot they map 6, 6, 4 and 2 MB. The cut gives each 256 MB, and the region check puts the alias region's mark at +1.09 GB of 1.38 GB in the first 15 s in `nnMain` (+4.09 GB without it). **Open:** the arenas' peak in a long stage.
- About 3.3 GB resident on the Mac in a stage.

## Threads

- **Resolved:** the KT Racing logo froze about 1 boot in 3: [enkiTS's sleep and wake miss each other on Apple cores](../../../docs/reference/threads.md#enkitss-sleep-and-wake-miss-each-other-on-apple-cores). With the cuts, 6 boots of 6 passed frame 900.

## Frame rate

- **Current:** with `present_interval display` the stage clock keeps time (10.39 s of stage time in 10.38 s at about 45 fps on an M1 Mac). The Mac's GPU takes about 20 ms a frame in a stage at 1080p (docked), so it does not reach 60 there; without the key the game holds 30 (interval 2).
- **Open:** the frame rate on an iPhone.

## Driving it on the Mac

- The NSP script's `--platform mac` prints the run command (with `DM_WINDOW=1 DM_AUDIO=1`). Keyboard: J confirms (A), K goes back (B), the arrows move in menus, A / D steer, C accelerates (ZR), Z brakes (ZL).
- Quick Play from the main menu: down once, then A through the setup's seven screens and Start Stage. Leagues needs the game's servers and stops on a connection error offline.

## Found on this game

- [Code areas followed by their control sections in Kylotonn's PPKG archives](../../../docs/reference/shaders.md#code-areas-followed-by-their-control-sections-in-kylotonns-ppkg-archives)
- [A BC texture written through an uncompressed texture over its storage](../../../docs/reference/rendering.md#a-bc-texture-written-through-an-uncompressed-texture-over-its-storage)
- [A 2D texture copied into a slice of a 3D texture](../../../docs/reference/rendering.md#a-2d-texture-copied-into-a-slice-of-a-3d-texture)
- [A cube and a 2D array over the same storage](../../../docs/reference/rendering.md#a-cube-and-a-2d-array-over-the-same-storage)
- [enkiTS's sleep and wake miss each other on Apple cores](../../../docs/reference/threads.md#enkitss-sleep-and-wake-miss-each-other-on-apple-cores)
- [Account, friends, play data and Nintendo Account calls](../../../docs/reference/services.md#account-friends-play-data-and-nintendo-account-calls): the friends overloads without a `Uid`
