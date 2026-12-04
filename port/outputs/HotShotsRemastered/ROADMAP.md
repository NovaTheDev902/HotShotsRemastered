# Roadmap

The first Tournament tee, scripted shot, penalty, and re-tee have been demonstrated. The intro movie reaches its end and hands off to the attract sequence. Keep replay records tied to the executable hash and document whether ticks measure guest progress or host presentation.

1. Replay Tournament on a current Release build from character and course confirmation through putting, hole completion, and the scorecard.
2. Compare shot meter timing, ball travel, camera, penalties, and scoring against the original NTSC release.
3. Profile the tee and ball flight and tackle the frame pipeline according to the [performance plan](native/PERFORMANCE.md). Verify SPU2 output with actual music and sound effects.
4. Verify the remaining modes, save and load, controller input, and movie transitions.
5. Validate internal 1920×1080 rendering and 120 distinct rendered frames per second while preserving original gameplay timing.
6. Verify a clean build from the published source, pinned toolchain, and a locally supplied disc.
