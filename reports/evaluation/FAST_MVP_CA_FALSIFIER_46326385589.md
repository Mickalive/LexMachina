# FAST-MVP CA falsifier — run 46326385589

- Verdict: **SOUND_COUNTER_ROW_PRESENT** (exit 0)
- Product mount head: `7be4480ed3ca623b77ea082404ca3b5b7ac5ee83`
- Direction: v68
- Population: 6 bundles (4 offline flagship + 2 server) from 40247189361 family, sha256-pinned
- Pins before/after: True/True; controls: True
- Enriched bundles: 5; verified scored rows: 9; defective: 0; sound rows: 9
- Defect histogram: {}
- Distinct defective decision IDs: []

## Per-bundle

- `offline_business_judgment_rule_40247189361` enriched=True scored=1 verified=0 defective=0 sound=0 surface_n_issued=1 src_missing=0 dupes=0
- `offline_corporate_criminal_liability_40247189361` enriched=True scored=6 verified=6 defective=0 sound=6 surface_n_issued=6 src_missing=0 dupes=0
  - bstger_SK.2023.49 [candidate-limiting] COUNTER_REASONING defects=[]
  - bge_BGE_142_IV_333 [candidate-limiting] COUNTER_REASONING defects=[]
  - bge_BGE_146_IV_68 [candidate-limiting] COUNTER_REASONING defects=[]
  - bger_6B_750_2020 [candidate-limiting] COUNTER_REASONING defects=[]
  - bger_6B_7_2014 [candidate-limiting] COUNTER_REASONING defects=[]
  - bger_6B_31_2019 [candidate-limiting] COUNTER_REASONING defects=[]
- `offline_petty_theft_dismissal_40247189361` enriched=True scored=1 verified=0 defective=0 sound=0 surface_n_issued=1 src_missing=0 dupes=0
- `offline_rent_default_40247189361` enriched=True scored=4 verified=3 defective=0 sound=3 surface_n_issued=4 src_missing=0 dupes=0
  - bger_4A_556_2024 [candidate-limiting] COUNTER_REASONING defects=[]
  - vd_findinfo_HC___2009___267 [candidate-limiting] COUNTER_REASONING defects=[]
  - vd_findinfo_HC___2013___801 [candidate-limiting] COUNTER_REASONING defects=[]
- `server_first_page_40247189361` enriched=False scored=0 verified=0 defective=0 sound=0 surface_n_issued=0 src_missing=0 dupes=0
- `server_served_40247189361` enriched=True scored=1 verified=0 defective=0 sound=0 surface_n_issued=1 src_missing=0 dupes=0

## Claim ceiling

Descriptive FAST-MVP falsification on NEW product bytes only. Does NOT re-run/replace/weaken/move the benchmark of record PRODUCT_FALSIFIED on packet-of-record 39319405429; does NOT discharge v68 item (2) full-family re-measure (this is a 6-bundle current-head family, not the 15-bundle frozen probe baseline); does NOT edit any frozen bar/rubric/threshold/predicate/verdict contract; issues NO serve verdict, lifts NO DO-NOT-SERVE order, admits NO packet; makes NO jurist-utility claim; runs NO 174k benchmark. Posture fail-closed: packet_admitted=false, machine_gate_ready=false, human_gate_ready=false, ready_for_owner_session=false, owner_decision_required=false.

Benchmark of record (packet-of-record 39319405429, PRODUCT_FALSIFIED) untouched. No bar/rubric/threshold changed. No 174k rerun. No serve verdict.
