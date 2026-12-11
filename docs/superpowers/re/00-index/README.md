# 00-index

Master index files for the reverse-engineering tree.

| File | Purpose |
|---|---|
| `RE-INDEX.md` | Master inventory: 19 domains, counts, gaps, read order. |
| `gaps.md` | Gap register (45 gaps: 2 P0, 29 P1, 14 P2). |
| `canonical-data.md` | Authoritative data sources when two inventories conflict. |
| `rebuild-order.md` | Phases 0–4, acceptance gates, first five tasks. |
| `coverage.csv` | Domain coverage counts. |
| `live-captures-20261208.md` | Notes on the 2026-12-08 live capture batch. |
| `verification.txt` | Historical verifier transcript (superseded; see `gaps.md`). |
| `check_index.py` | Index consistency checker. |
| `verify_counts.py` | CSV count verifier (shared copy lives in `../tools/`). |
| `check_coupon_views.py` / `sync_coupon_views.py` | Coupon view validators/sync. |
| `phase0/` | Row-level worklists + `build_worklists.py`. |
