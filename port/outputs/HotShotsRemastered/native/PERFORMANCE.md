# Path to 120 FPS

## What the current build proves

The seeded Tournament tee replay produced 11.33 distinct guest frames and 11.33 guest VSyncs per second at GS scale 1 after the VIF1 upload-cache fix. That is about 88 ms per guest frame. Original-speed NTSC gameplay needs roughly 16.7 ms per guest tick. The host already presents at about 120 Hz using the latest guest image. It needs a new render result every 8.33 ms to deliver 120 FPS on moving gameplay. See the [benchmark setup](BUILD.md#measure-gameplay-frame-rate).

A late pre-cache profile attributed 1,183 ms of 1,893 ms to VU1 start and continuation scopes, across 54,364 calls. That includes time the scopes spend waiting and does not measure how much is arithmetic. The GIF and VIF scopes together account for another 165 ms in that sample. A tail jump also attributes some work under SYSTEM `0x2AF450` to its successor `0x2B2FF0`. These numbers establish where to split instrumentation. They are insufficient for choosing between VU execution, graphics submission, and worker backpressure on the current build. Even eliminating all VU1-attributed time in that old profile would leave about 38% of sample time.

## Where an on-course frame pays for work

1. **EE and VIF1** dispatch MSCAL and MSCNT against VU1. `PS2Runtime::startVu1Job` synchronizes at the job boundary. The existing worker option transfers individual jobs and previously regressed tee throughput.
2. **VU1 and GIF** execute microprograms, transfer XGKICK data by guest cycle, arbitrate PATH1 against PATH2 and PATH3, and parse the resulting GIF packets. VU continuation, double-buffered data, observable stop bits and cross-path order must be preserved.
3. **GS worker** consumes queued commands and draws. Its producer serializes operations into chunks and waits when the queue is full. Worker time, producer wait, and draw time must be measured separately because the threads overlap.
4. **Presentation** flushes pending draws and reads the displayed image through `glReadPixels`. The host uploads those pixels into another texture. The renderer has a shared-texture publishing branch, but the Hot Shots host uses pixel readback and the worker deliberately disables shared presentation.

## First prototype and decision

Measure complete gameplay frames before another micro-optimization. Start from the same disposable card and input schedule. Capture the tee and a ball-flight sequence. Record an uninstrumented timing run as the control, then attribute the same scenes to VU execution, XGKICK/GIF work, queue-full wait, GS rendering, presentation wait and pixel readback. Use guest tick IDs across threads and aggregate timers per frame, outside the per-instruction loop.

The first diagnostic pass uses `HOTSHOTS_PROFILE_GUEST=1` with a delay to exclude startup. It adds the following scope IDs to the existing per-thread, two-second reports. Times on different threads overlap. Use the uninstrumented replay for throughput comparisons.

- `0x10007000` measures producer wait for space in the full GS queue.
- `0x10007100` measures GS worker chunk execution, excluding the nested pixel-readback scope.
- `0x10007200` measures the host's presentation request through completion or queue publication.
- `0x10007300` measures blocking display pixel readback on the rendering thread.
- `0x10007400` measures VU translation lookup and binding on a code-generation cache miss.
- `0x10007500` measures the bound AOT VU1 runner, excluding nested fallback and GIF scopes. `0x10007510` measures the VU1 microVU dispatch separately. `0x10007700` measures the AOT VU0 runner. Earlier microVU profiles reused `0x10007500`, so their totals cannot isolate microVU from the AOT scope.
- `0x10007600` measures the single-pair fallback in translated execution. The timer runs per fallback pair when profiling is enabled, so use this run to identify the path and compare with an uninstrumented run for throughput.
- `0x10007800` measures GS hardware draw execution, including state setup and GL submission. This separates the draw path from the rest of the GS worker scope.

### First result

The instrumented tee run separated the wait from the work. In one two-second interval the EE/VU report attributed 1,132 ms to VU1 start and continuation and 10.4 ms to a full GS queue. The GS worker recorded 681 ms of chunk work and 11.5 ms of readback. The host recorded 18.8 ms in presentation, which overlaps the worker report. The next interval showed the same ordering. VU1 translation binding did not rank among the largest recorded scopes. The replay captured ball flight, but the tee profiling reports hit their limit before the swing. A later profile window is required to attribute ball-flight costs. Local evidence is in `port/work/clean/fps-pipeline-attribution`.

Start with the VIF/VU command pipeline. First split the VU scope into translated execution, interpreter fallback, XGKICK assembly, and scheduler waits. Replay a captured stream of VIF commands and initial VU state against the existing execution path and a batched path. Compare VU data and registers after synchronization points, stop bits, and the byte order of GIF packets. That goes directly at the measured cost. Shared presentation stays a later project for this scene.

### Batch boundaries

- **Ordered work candidates** are MSCAL and MSCNT with their TOP and ITOP values, plus UNPACK payloads in original order. MSCNT resumes the prior VU state. VIF updates DBF, TOPS and ITOPS when scheduling these commands.
- **Drain before guest-visible effects.** Start with FLUSH commands, MARK and VIF interrupt observation, code uploads, direct VU/GS access, and GIF PATH2/PATH3 operations that must follow pending XGKICK output. An UNPACK that may overlap VU data must execute in order or wait for the conflicting work.
- **Replay inputs.** The existing `HOTSHOTS_VU_CAPTURE_DIR` saves code and data at program starts. It does not capture the ordered VIF commands, continuation checkpoints, or outstanding XGKICK state. A batch comparison needs those inputs or must begin from a known reset state.
- **Reference checks.** Reuse existing AOT check mode's comparisons of guest VU state, data, and GIF packets. The existing tests cover TOPS/DBF/ITOPS, MPG cache invalidation, wrapped XGKICK packets, and writes observed by later PATH1 qwords.

The worker audit found that a VIF1 UNPACK could write shared VU data while the optional VU1 worker was still running. UNPACK now drains outstanding work before writing. Contiguous unmasked V4-32 uploads in normal or reserved STMOD mode can then copy the payload directly, splitting at the VU memory wrap. Masking, fill cycles, strided writes, and row arithmetic still use the full decoder. A native regression test checks the synchronization before either write and the bytes on both sides of the wrap. All 485 native tests passed.

For an ordered worker, these contiguous uploads are the first eligible memory operation to enqueue alongside MSCAL and MSCNT. Their bytes and resolved destination are known at decode time, and they produce no VIF row or mask side effects. Retain the drain for general UNPACK and for GIF/VIF register and FIFO access, GS privileged register access, VU memory mapping, MPG, and PATH2/PATH3 submission. The current worker stores a single pending job and a single stop result. A batched implementation must preserve D/T result publication across every guest context represented in a batch.

COP2 `CFC2 VPU_STAT` is another observation boundary. The recompiler currently emits a direct read of `ctx->vu0_vpu_stat`, while the worker publishes its D/T bits during a drain. No direct reads were found in the staged gameplay translation. Any general-purpose queued implementation must route this control-register read through the runtime synchronization path as well.

The first bulk-upload replay (`a02955f3`) averaged 11.02 distinct FPS and 11.05 guest ticks per second, down from 13.99 and 14.05 on the preceding control. The new memory barrier also took the worker mutex in the synchronous configuration. The memory callback now calls the drain only when a worker exists. Synchronous VU1 jobs already publish their stop result before returning. The revised replay (`93efe850`) averaged 14.51 distinct FPS and guest ticks per second over the final 30 samples. This is a single matched tee run. Local evidence is in `port/work/clean/fps-vif1-bulk-unpack-no-worker-lock`.

The experimental `HOTSHOTS_VU1_THREAD=batch` mode puts contiguous uploads and VU1 starts and continuations in a bounded FIFO. The worker takes available commands together and owns the copied upload bytes. It drains before the EE completes DMA and uses the GIF arbiter, and before direct VIF FIFO writes return to the guest. Programs that can report D/T stop bits, including a continuation after a possible pending halt, execute synchronously. The queued path publishes only the known clear stop bits and carries no scheduler context pointers. `HOTSHOTS_VU1_THREAD=1` still selects individual jobs. With the variable unset, jobs execute synchronously. Both modes passed all 486 native tests. The stream-order test verifies two MSCAL starts and a subsequent MSCNT continuation. Each operation reads a different upload, and the EE memory read verifies all three results after draining. Gameplay replay still determines whether the queue improves throughput.

The matched tee replays used the same executable (`fdece527`). The final 30 samples averaged 12.66 distinct frames and 12.69 guest ticks per second in synchronous mode, compared with 10.30 frames and 10.33 guest ticks in batch mode. Both captured the expected tee scene. The prototype stays disabled by default. Use the standalone VU replay to evaluate execution changes before another full-game build. Local evidence is in `port/work/clean/fps-vu1-batch`.

### Block profile through the swing

The later replay (`2268a0cb`) captured the third swing press at tick 3940 inside the profiling window. The following report attributed 1,133 ms to the bound runner and 338 ms to 4.88 million single-pair fallbacks. The two VU job scopes together retained about 45 ms after nested work was attributed. Per-pair timing introduces overhead, so these are diagnostic costs. The call counts identify a high-volume fallback path worth targeting. Local evidence is in `port/work/clean/fps-vu-block-attribution`.

Prioritize a capture keyed by VU unit, microprogram image and fallback PC. Classify whether the hot fallback PCs are unbound, enter in the middle of a block, or are deliberately left to the generic interpreter. Extend translation across the hot regions and verify against the reference runner. Queue batching alone cannot remove this work. Reprofile after translation coverage improves to see how much overlap is available.

For bound-dispatch misses, create a local output directory and set `HOTSHOTS_VU_FALLBACK_DIR` to its absolute path. `HOTSHOTS_VU_FALLBACK_DELAY` delays sampling by that many seconds. A complete sample writes an image and a PC/count CSV after 1,024 bound runs of that image. The counts include only entries where no block was bound. Leave `HOTSHOTS_PROFILE_GUEST` unset to avoid per-pair timing overhead during this capture.

### Fallback classification

The first tee capture (`1c36a5a8`) produced four complete image samples. Matching the captured bytes against the registered keyed blocks gave these results:

- VU0 image `60afb0179fa5d0b1` accounted for 73,914 misses at PCs with no registered block. Its last nonzero pair is at `0x07D0`; the hottest addresses start at `0x0C08` in the zero-filled tail that the emitter omits. Find the producer of that run's entry PC before specializing the tail. Skipping those cycles would require comparison with the reference execution.
- VU1 image `8ce22a78f90d67ad` had 48,966 misses at PCs with no registered block. Four addresses from `0x3C40` through `0x3D08` accounted for 46,932 of them. These pairs contain nonzero instructions.
- The other two VU1 images had smaller groups of interior entries and block-hash mismatches. Changing the hash algorithm would leave the dominant coverage gaps.

These are bounded per-image samples, so their counts do not estimate total frame time. Local images and CSVs are in `port/work/clean/fps-vu-fallback-capture/capture`. Use the nonzero VU1 hotspots to drive the first coverage extension while tracing the VU0 tail entry separately.

### Shared vector-register pairs

The emitter excluded pairs when the upper half writes a vector register that the lower half accesses. With the new emission, the lower half sees the register value from before the pair. The upper value is restored afterward, and a discarded lower write adds no readiness delay. The rebuilt image covers all four VU1 hotspots. Merged blocks prefer the longest byte-matching entry so a previously split block cannot shadow its extended translation.

Use `HOTSHOTS_VU_AOT=check` and `HOTSHOTS_VU_AOT_CHECK_DELAY=<seconds>` to start interpreter comparisons after course load. Leave both unset for the matched throughput replay.

The expanded image build (`523e13d6`) reported zero mismatches through 340,000 comparisons of VU state and GIF output. The separate uninstrumented tee replay produced 10.80 distinct frames and guest ticks per second. This run did not beat the 11.33 FPS cache baseline. The emitter extension is available for coverage work, and the local benchmark configuration uses the earlier VU1 block set for the separate VU0 experiment.

### VU0 entry address

SYSTEM `0x2B3010` writes the microprogram address with CTC2, which the translator stores in `ctx->vu0_cmsar0`. At `0x2B30B4`, the VCALLMSR translation read `ctx->vi[27]` instead. The recompiler and the stager now route VCALLMSR through `vu0_cmsar0`, then convert the instruction index to bytes. Compare the recorded VU0 entry addresses and tee output to establish whether this explains the zero-tail execution. [PCSX2 VCALLMSR reference](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/COP2.cpp)

The isolated CMSAR0 build (`49984825`) reached the same tee and averaged 12.55 distinct frames and guest ticks per second over its final 30 samples. The comparison baseline was 11.33. The CMSAR0 run also captured VU0 entry `0x0710`, which is reached by the register-based call and lies within the populated microprogram. The run recorded entry addresses, so it does not establish that execution stopped visiting the zero tail. Local evidence is in `port/work/clean/fps-vu-cmsar0`.

A guarded VU0 zero-span prototype (`bb91f6ac`) charged each guest cycle while advancing over consecutive zero pairs without dispatching them individually. The tee check run logged 300,000 comparisons without a mismatch. That count covered the full runner and did not count zero-span hits separately. The throughput run averaged 11.77 distinct frames and guest ticks over its final 30 samples, down from 12.55 with only the CMSAR0 fix. The prototype was removed. Local evidence is in `port/work/clean/fps-vu-zero-span-check` and `port/work/clean/fps-vu-zero-span-rate`.

The post-fix capture of `60afb0179fa5d0b1` recorded zero unbound VU0 pairs over 1,024 sampled runs, compared with 73,914 in the earlier capture. The VU1 images still recorded 48,966, 21,311, and 14,312 unbound pairs. The four known interior PCs in `8ce22a78f90d67ad` had exactly the earlier counts. Use this build as the control for evaluating VU1 execution cost. Local evidence is in `port/work/clean/fps-vu-cmsar-fallback/capture`.

The post-fix swing profile reached the third swing press at input tick 3940. In a subsequent two-second window with about 27 guest ticks, the combined VU0/VU1 bound-runner scope took 1,182 ms and the separately counted fallbacks took 163 ms across 1.20 million calls. The two VU1 job scopes took another 52 ms together. The GS worker reported 702 ms, with another 12 ms in readback. These worker times overlap the VU work. They correspond to about 44 ms of bound VU work and 26 ms of GS worker work per guest tick under instrumentation. The GS queue wait was 7 ms for the entire window. At this workload, 60 guest ticks per second require improving both execution paths. Local evidence is in `port/work/clean/fps-cmsar-swing-attribution`.

The split profile (`aadba5fd`) attributed about 1,038 ms per two seconds to VU1 and 46 ms to VU0. The GS hardware draw scope recorded 434 ms across 46,357 batches, with another 226 ms in the worker outside that scope. This puts VU1 translation ahead of further VU0 work and identifies draw count as a target for the renderer. Local evidence is in `port/work/clean/fps-vu-unit-gs-draw-attribution`.

The hardware renderer's field-based state comparison prototype (`25a5aca2`) left draw batches essentially unchanged. The last five profile reports contained about 234,000 draw calls across 160 nearby distinct-frame samples on both builds. The final 25 seconds averaged 15.73 FPS with the prototype and 14.70 FPS in the control, both with profiling enabled. The profiler windows and FPS samples have separate clocks, and the result did not demonstrate that state comparison reduced draw submission. The prototype was removed before testing the VU1 emitter in isolation. The linked native test suite passed 484 tests during this experiment. Local evidence is in `port/work/clean/fps-gs-field-batching`.

The VU1 emitter now tracks the earliest pair index at which each write made inside a generated block must be ready. A later pair omits that operand's runtime readiness lookup once enough guaranteed cycles have elapsed. Each block entry starts with unknown readiness, and execution still checks dynamic stalls, block budgets, and externally produced operands. Re-emit gameplay blocks and compare the same byte-keyed registrations against the interpreter before attributing a throughput change to this optimization.

The isolated replay build keeps all 695 existing VU1 block registrations. Re-emitting four gameplay images produced 410 key matches and changed 145 block bodies. A generated-source comparison confirmed that the instruction bodies and tables differ only in readiness checks. The static count of register-readiness operands fell from 15,327 to 12,992. These counts measure generated code size and do not predict dynamic cost. Local evidence is in `port/work/clean/fps-vu-static-ready-emit`.

The rebuilt tee replay (`833bd34b`) reported zero mismatches through 262,144 interpreter comparisons. With comparisons disabled, it averaged 12.39 distinct frames and guest ticks per second over the final 30 samples, compared with 12.55 for the CMSAR0 control. The smaller generated blocks did not demonstrate a throughput gain in this replay. Local evidence is in `port/work/clean/fps-vu-static-ready-check` and `port/work/clean/fps-vu-static-ready-rate`.

The GS hardware backend now checks whether a TEX0/TEX2 palette request can change the CLUT before flushing pending draws. Nonindexed formats, disabled loads, and conditional loads with an unchanged remembered base leave the pending batch intact. Loads that can change the palette still flush before reading VRAM. The shared texture store owns the decision, and the hardware backend refreshes its palette hash when the store initializes or resets. The compiled runtime passed all 484 native tests. The game replay (`34d911ca`) averaged 13.65 distinct frames and guest ticks per second over the final 30 samples, compared with 12.39 on the `833bd34b` control. The captured frame shows the expected tee scene. Local evidence is in `port/work/clean/fps-gs-clut-batching`.

### Native profiling and compiler controls

The `hotshots_vu_replay` target runs independently of the generated EE game target. Capture a launch with `HOTSHOTS_VU_CAPTURE_DIR` and `HOTSHOTS_VU_CAPTURE_TICK` set in a normal gameplay replay. The capture contains the VU1 microprogram, data memory, registers, launch PC, TOP, ITOP, and cycle budget. Files are local diagnostics tied to the build's VU state layout.

Run `hotshots_vu_replay <capture-prefix> <iterations>` twice, with `HOTSHOTS_VU_AOT` unset and with `HOTSHOTS_VU_AOT=0`. Use the prefix without the `-code.bin` suffix. Confirm that cycles, end PC, PATH1 byte count, and output digest agree before comparing elapsed time. The timed path includes restoring captured inputs and running VU1. The packet sink excludes GS rendering. This benchmark isolates individual MSCAL launches. It does not cover MSCNT state carried across calls, VIF DMA ordering, or renderer throughput. Reserve the full gameplay replay for verifying changes that pass the isolated comparison.

The first post-swing capture used executable `e0184bda` at tick 3944. All 16 launches agreed with the interpreter on the reported outputs. Across 2,000 iterations per capture, the translated runs took 488 ms total and the interpreter runs took 2,021 ms. The executable was relinked for capture, but it used the earlier generated VU objects. This comparison measures the existing VU implementation and establishes a control for a replacement backend. Local evidence is in `port/work/clean/fps-vu1-bench`.

The replacement candidate is PCSX2 microVU through `kzvu`. PS2Recomp-Fixer uses the same original PS2Recomp revision (`eb8688b`) as this port and has a working MSCAL, MSCNT, TOP/ITOP, code invalidation, and PATH1 adapter. Its source was checked out at `4d99aa8`, and `kzvu.lib` built in Release against PCSX2 `646df006a4`. Hot Shots has no title-specific VU override in the current PCSX2 GameIndex. The listed override is for GS alpha testing. [PS2Recomp-Fixer](https://github.com/w1284603830/PS2Recomp-Fixer) [PCSX2 GameIndex](https://github.com/PCSX2/pcsx2/blob/master/bin/resources/GameIndex.yaml)

Compare microVU against the captured launches before connecting it to the game. Preserve code-generation invalidation, the order of XGKICK packets, TOP/ITOP, and the continuation state across MSCNT. For the game build, record the actual backend revision, compiled library hash, generated-source and object hashes where applicable, and final executable hash. Regenerate the affected output when changing the translator. Verify the backend selected by the executable at startup before starting a gameplay replay.

The experimental integration is enabled at configure time with `HOTSHOTS_KZVU_LIBRARY` and `HOTSHOTS_KZVU_INCLUDE_DIR`, then selected at launch with `HOTSHOTS_VU1_BACKEND=microvu`. Only the memory and runtime translation units need to recompile when adding the library. VIF1 writes into microVU's own code and data buffers. The runtime invalidates translated code on generation changes, forwards TOP and ITOP, and sends XGKICK output through the existing PATH1 submission. The benchmark verifies both the linked library hash printed at initialization and a VU1 dispatch marker. The first linked game and its provenance receipt are in `port/work/clean/fps-kzvu-first`.

The first linked microVU build (`aef71a87`) reported library SHA-256 `9683425076c3539ae738dccbe9cc193acd295e70a07628856cceea08fe701e44` and dispatched VU1 code through microVU. The last 30 tee samples averaged 26.25 distinct FPS and 26.25 guest ticks per second. The screenshot reached the expected tee. The previous 14.51 FPS result used the older executable, so the comparison does not isolate every build difference.

On the same microVU executable, the swing replay recorded the third button press at tick 3940 and advanced to the second stroke. It averaged 24.85 distinct FPS over the final 30 samples, a window that spans multiple gameplay states. Local evidence is in `port/work/clean/fps-kzvu-swing`.

## PCSX2 hardware renderer comparison

The renderer capture records GIF commands from startup, VBlank register snapshots, resets, and local-to-host FIFO output. Set `HOTSHOTS_GS_TRACE_FILE` and `HOTSHOTS_GS_TRACE_END_TICK` on a synchronous microVU run. Capturing from startup populates texture and render-target history without requiring a GS save-state format. The first capture reached tick 4000 just after the swing and occupied 8.95 GB. Capture runs are separate from live FPS measurements.

Configure `HOTSHOTS_PCSX2GS_INCLUDE_DIR` to the PS2Recomp-Fixer API directory and build `hotshots_gs_replay`. Run it with the trace path, first timed tick, and output image path. Use a PPM output for the port's OpenGL backend. For PCSX2, use a BMP output and append the absolute `pcsx2gs.dll` path and its resources directory. Apply `pcsx2gs-accurate-alpha.patch` to the fork so the bridge exposes the Hot Shots `accurateAlphaTest` GameIndex setting. The Windows reference build used `/Z7` for `pcsx2_gs` after the compiler's program-database server failed with `/Zi`. The replay runs include command processing and each backend's presentation path. They do not measure GPU execution in isolation or entire game throughput.

The first matched comparison timed fields 3881–4000. The current OpenGL backend reproduced the swing scene and all FIFO reads. PCSX2 DX11 with accurate alpha testing showed a mostly white frame with solid UI blocks and reported 51 FIFO mismatches. The first mismatch followed field 2928, at record 525697. Immediately before the read, the stream includes a 640×224 local-to-host transfer. The recorded first byte was 0 and PCSX2 returned 16. The 108.0 ms versus 8.8 ms elapsed per field compares different rendering results, so it does not establish a valid speedup. Keep the live renderer unchanged while investigating the early transfer and presentation differences. The matching trace hash, DLL hash, logs, and snapshots are in `port/work/clean/fps-gs-pcsx2-comparison`.

Set `HOTSHOTS_GS_REPLAY_FIRST_FIFO=1` to stop at the earliest mismatch. The first read requests a 640×224 PSMCT16S image from block `0x1A40`, which corresponds to framebuffer base 210. All 286,720 bytes recorded by OpenGL were zero. DX11 returned 286,720 nonzero bytes. The current OpenGL local-to-host path reads its VRAM backing store after flushing draws without a framebuffer writeback. PCSX2 checks drawing overlap and invalidates local memory for the read area before reading. This explains why the OpenGL-recorded bytes cannot independently establish the expected PS2 result. The later recorded GIF commands also reflect whatever the guest did with those bytes. The DX12 diagnostic switch (`HOTSHOTS_GS_REPLAY_DX12=1`) hit a Windows access violation before initialization completed, so DX12 supplied no readback result. Local evidence is in the `DX11-first-fifo.log` and `DX12-first-fifo.log` files under the comparison directory.

The current Windows session rejected `wpr -start CPU -filemode` with `0xc5585011`. Visual Studio's command-line CPU collector also returned access denied before attaching. The Release PDB and matching control executable were preserved in `port/work/clean/fps-compiler-control` for a symbolized trace when collection is available.

Compare `HOTSHOTS_PGO=OFF` with `HOTSHOTS_PGO=LTCG` using the same Release sources, game data, and replay. The latter enables `/GL` for `ps2_runtime` and `/LTCG` for the game link. Generated EE and VU objects remain part of the regular Release build. `INSTRUMENT` adds `/GENPROFILE` and `OPTIMIZE` adds `/USEPROFILE`. Collect a `.pgc` with `pgosweep` while the instrumented game is still alive if using the time-limited smoke runner. The runner terminates the process at the deadline. Use a separate uninstrumented replay to measure the optimized binary.

The first LTCG-only build (`9704b093`) completed the matched tee replay at 13.85 distinct FPS over the final 30 samples. The regular build (`34d911ca`) measured 13.65 FPS. The 1.4% difference from one run per build is too small to establish a repeatable gain. The LTCG executable, symbols, and replay receipt are in `port/work/clean/fps-compiler-ltcg`.

The `/GENPROFILE` training build (`ce5f7a9c`) completed its bounded 225-second run without reaching the swing. The live sweep reported `PG1032` and did not produce a fresh `.pgc`. The older `.pgc` in the build directory is outside this experiment. Local evidence is in `port/work/clean/fps-compiler-pgo-train`.

For OpenGL frame capture, configure `HOTSHOTS_RENDERDOC_INCLUDE_DIR` with the folder containing the official `renderdoc_app.h`. Launch the build through `renderdoccmd capture` and set `HOTSHOTS_RENDERDOC_TICK` to the preceding guest VSync. The hardware renderer starts capture after flushing that tick and stops after flushing the next distinct tick. Use this opt-in build for draw inspection and a regular build for throughput.

RenderDoc 1.47 recorded the synthetic probe and the game from guest ticks 3944 to 3945, just after the third swing press. The game capture contains 2,979 GL draws and 136,660 GL calls. The XML event stream has 73,333 single-value or single-vector uniform updates, of which 67,378 write the previous value to the same program and location. Only 304 draws have six vertices or fewer. This frame supports tackling redundant shader state before trying to merge arbitrary draws. The capture and XML export are in `port/work/clean/renderdoc-1.47/game-swing`.

The hardware draw path now caches exact uniform values by location for its linked program. Other programs keep their own existing update paths, and draw order is preserved. Set `HOTSHOTS_GS_NO_UNIFORM_CACHE=1` to compare both paths in the same binary. The native GPU probe passed with identical pixel hashes on both paths. Verify the gameplay result with the same card, input schedule, and presentation settings for each run.

The same-executable tee comparison (`d880facb`) averaged 13.99 distinct FPS with the cache and 12.68 FPS with it disabled over the final 30 samples. Guest VSync rates were 14.05 and 12.68 respectively. The enabled run was also close to the earlier 13.85 FPS LTCG control, so one replay per mode does not establish a repeatable gain of that size. Both runs reached the tee. Local evidence is in `port/work/clean/fps-gs-uniform-enabled` and `port/work/clean/fps-gs-uniform-control`.

Build the first architectural prototype around the result:

- **If VU execution or handoffs dominate**, queue ordered VIF/VU work batches across start, continuation, and unpack operations. End a batch at guest-visible reads, interrupts, synchronization commands or conflicting memory access. Send ordered PATH1 output to GS and keep the synchronous path as a reference. Pass the same microprogram state and packet byte comparisons before testing throughput. PCSX2's separate VU work and graphics queues provide a reference for guest-visible waits and bounded frame lead. [PCSX2 MTGS source](https://github.com/PCSX2/pcsx2/blob/master/pcsx2/MTGS.cpp)
- **If presentation or GS backpressure dominates**, first connect the existing shared-texture branch to the host presenter with explicit producer and consumer fences. Keep a separate diagnostic capture path. If the queue still saturates once readback is removed, profile the draw stream and batch compatible GS commands while preserving blend, depth, and render-target dependencies.

Keep a prototype only when a matched run moves the measured bottleneck and preserves image output and guest event ordering. A tee-only result establishes a benchmark milestone. A moving shot and putt are required to verify the change under gameplay load.

## 120 FPS rendering

Render 120 Hz independently of the 60 Hz guest simulation. Capture render-ready state from consecutive guest ticks, match stable course, golfer, camera, and ball state, and draw an intermediate frame. Keep HUD values and controller sampling tied to guest updates. At cuts, teleports or mismatches, reset interpolation history. Measure generated render frames, displayed frame pacing and guest ticks independently. RT64 demonstrates frame matching and transform interpolation in another recompiler. [RT64 renderer](https://github.com/rt64/rt64)

Completion requires sustained 120 Hz rendering through moving gameplay, approximately 60 guest VSyncs per second, and verified shot timing at the original game speed.

### Live DX11 probe

A Windows build configured with `HOTSHOTS_PCSX2GS_INCLUDE_DIR` can send GS commands to the PCSX2 DX11 renderer. Set `HOTSHOTS_DX11_DLL` and `HOTSHOTS_DX11_RESOURCES` to the matching DLL and resources directory. `HOTSHOTS_DX11_SNAPSHOT` and `HOTSHOTS_DX11_SNAPSHOT_TICK` save a BMP at the requested guest field.

The DX11 bridge keeps every PCSX2 GS API call on one owner thread. The game thread submits ordered GIF batches; field, reset, readback and snapshot commands cross the same queue. In `HOTSHOTS_DX11_ONLY` mode, a native Win32 frontend owns the host window, input, message pump and frame pacing; the PCSX2 DX11 window is embedded inside it. This mode does not create a Raylib/OpenGL context. Raylib remains linked for audio and the non-DX11 fallback. API v5 can present the most recently rendered GS image between guest fields, but those extra presents repeat the image and do not interpolate motion.

The corrected capture restored the textured menu and profile icons. A run with `HOTSHOTS_SCRIPTED_INPUT_ONLY` accepted the same tick-driven inputs as the baseline, loaded the course, and saved a textured course, golfer, and HUD at field 4000. Its capture is in port/work/clean/fps-live-dx11-deterministic.

`HOTSHOTS_DX11_ONLY` selects a null raster backend for the port's GS frontend while keeping register and transfer parsing active. The live DX11 bridge receives the merged GIF stream and supplies guest FIFO readbacks. The 130-second gameplay run used the same card and button schedule, executed VU1 with the verified microVU library, reached the course, and saved a full DX11 image at field 4000. Its Release executable SHA-256 is c0d72adc9e6e5ef0cec7d5e3942d524b041f36882746d060516b507d4f7512c7. The last 30 FPS-trace samples averaged 31.2 guest VSync ticks per second. The earlier OpenGL/microVU swing run averaged 24.85 distinct host frames per second over its final 30 samples. These runs establish that bypassing duplicate CPU rasterization improved throughput. The different renderer capture is not an image-equivalence comparison.

The earlier DX11 gameplay capture proves that the renderer can display the course, golfer and HUD, but it used the previous Raylib host. The native frontend smoke below confirms the DX11-only path initializes without a Raylib/OpenGL context and runs the host loop near 120 iterations per second. Bridge counters can also show roughly 60 guest fields plus 60 extra image presents per second. Those counts establish output cadence, not 120 distinct moving frames; the bridge repeats the latest GS image and still has no game-state interpolation.

#### December 4 native Win32 frontend smoke

The Release build initialized the DX11 GS on the NVIDIA GeForce RTX 5070, logged `output=embedded size=1920x1080`, and saved the requested field-20 snapshot. It ran for 35 seconds with `--require-no-input-script`; both input schedule fields in the receipt are null. The log has no OpenGL/GLFW context initialization. The native loop ran at 120–121 iterations per second. DX11 bridge samples reported about 120 guest fields and 120 extra presents per two seconds (roughly 60 + 60 per second). The capture is black because this run did not reach rendered gameplay. `distinctFrames=0` is not a DX11 image metric: it counts changes in the disabled host-upload path. Treat this as a native-window, GPU initialization and pacing check only, not a gameplay or 120 FPS result.

- Executable SHA-256: `ecbab0bb4c5921f22685775e7222526225c5d99485879eb30959ea08812831f3`
- PCSX2 GS DLL SHA-256: `36ac371ff059e0ddea16c56ce3cfe1ba68d657215fea2007d1e1c7c117fb9af6`
- Receipt, log and snapshot: `port/work/clean/dx11-native-frontend-noinput-20261204`

The next acceptance run still needs Pinch-Hit self-play to reach moving gameplay without a scheduled button script. The next renderer measurement should count DX11 output image changes or capture a moving sequence, then compare guest state and GS output before evaluating 120 Hz interpolation.
