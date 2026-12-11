# tools (shared RE tools)

| File | Purpose |
|---|---|
| `live_capture.py` | Live capture harness: runs the native build, drives inputs via script/ticks, dumps RDRAM + frame at a delay. |
| `make_no_round_card.py` | Builds a no-in-progress-round memory card (zeros the round record, recomputes XOR checksum). Created but not run. |
| `verify_counts.py` | CSV count verifier (shared copy). |