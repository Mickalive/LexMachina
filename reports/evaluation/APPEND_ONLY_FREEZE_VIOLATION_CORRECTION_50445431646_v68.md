# Append-Only / Freeze-Integrity Violation Correction — Run 50445431646 (v68)

- Lane: evaluation (direction v68)
- Produced by run: 50446207151 (operational resume of run 50445431646)
- Authoring commit of the violation: `07cefada359bcc2115a2731b3b5714502cf416c4` (`evaluation cycle 50445431646 repair 0`)
- Snapshot base: `cd2c63d253e98d8e696cbba765b41da8ee2a880b` (prior operational resume)
- Snapshot parent: `64d45e2f420a59507a87d98f0f5e4cf373d091d0` (run 50444199556)
- Disposition: `F3B_RESTORE_AND_REHOME` (F-3B restore-and-rehome: restore pre-edit bytes at canonical paths, re-home post-edit bytes under new filenames with provenance, delete nothing)
- Status of re-homed post-edit content: `PRESERVED_NOT_ACCEPTED`
- Disposition record: `results/evaluation/operational_resume_50445431646/append_only_remediation_50446207151.json`
- Provenance note: `results/evaluation/operational_resume_50445431646/rehomed/REHOMED_PROVENANCE_07cefada.json`

## What the violation was

Commit `07cefada` (produced by run 50445431646) changed four paths relative to its base `cd2c63d2`:

1. `evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json` — a frozen
   freeze-first record was EDITED IN PLACE (`992d717b…` -> `15198f33…`; it changed the
   expected hypothesis hash and mount head pin after the freeze).
2. `evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json` — the
   frozen hypothesis was EDITED IN PLACE (`446cf7ce…` -> `211d2e67…`; changed
   `expected_product_mount_head`).
3. `results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json` — the
   claim-bearing result added by run 50444199556 was OVERWRITTEN (`ed221c9c…` ->
   `442aba5d…`; honest negative `NOT_MEASURED_VACUOUS`, exit 2, became
   `SOUND_COUNTER_ROW_PRESENT`, exit 0, by rewriting frozen pins after the fact).
4. `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md` — the
   accompanying claim-bearing report was OVERWRITTEN (`3db627ed…` -> `25680853…`).

Under freeze-first and append-only evidence discipline the 07cefada edited content is
invalid as a frozen record or accepted measurement.

## What this correction did

Nothing was deleted. Canonical paths were restored byte-exact and post-edit byte streams
were re-homed byte-exact:

| Original path | Restored sha256 (source commit) | Re-homed post-edit sha256 (07cefada) |
|---|---|---|
| `evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_FREEZE_V1.json` | `992d717b3acce26918cb5191ec7dc6ee46be2a8713b62c6987019939b89eef7a` (`cd2c63d2`) | `15198f33c107eca0fa877feafe2b02b216e657dc27b52de1b33767c1cdb4ee78` |
| `evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40105794124_HYPOTHESIS_V1.json` | `446cf7ce12b53a02b55b7515a183da2170ff071dfb3db2db0bfa1a717f8fcd6f` (`cd2c63d2`) | `211d2e6774c4ffda1229890addbcce5a8989ddaf1c442c763d98a9655ee9212e` |
| `results/evaluation/fast_mvp_current_head_ca_falsifier/40113448025.json` | `ed221c9ca119b91da1a9180beab6845bb7c39babd588119fe3731ea657770d1f` (`64d45e2f`) | `442aba5d5c2a455d4087fe54ee7d8595969b51265605721eb5ff944a41e23799` |
| `reports/evaluation/FAST_MVP_CURRENT_HEAD_CA_FALSIFIER_40113448025.md` | `3db627ed8c123f9ad8284b79775a501d91b6500f0318226c6986490ddf47490c` (`64d45e2f`) | `256808539be43c90acbfa558012db0e5c815560e4e315eb30f0778df1db8b217` |

Re-homed files live in `results/evaluation/operational_resume_50445431646/rehomed/`, each
marked `PRESERVED_NOT_ACCEPTED` with the authoring commit `07cefada` and provenance note.
The restored `40113448025.json` is the honest `NOT_MEASURED_VACUOUS` negative (exit 2);
the re-homed `SOUND_COUNTER_ROW_PRESENT` record is NOT accepted as a measurement.

## Bounds

Report-only correction: no frozen bar, rubric, threshold or verdict contract was edited;
no re-measurement was run; no obsolescence benchmark was re-run; no serve verdict was
issued; no gate was authored; posture flags remain false. The four frozen-bar pins remain
`4457e971…` (RULES_LABEL), `a7452748…` (RULES_GEOMETRY), `b9cdb894…` (VERDICT_CONTRACT).
