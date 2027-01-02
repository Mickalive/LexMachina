"""Contract tests for the v68 item-(2) precondition gate, run 53229679985.

Exercises the pure helpers of the v4 successor instrument, the frozen
hypothesis/freeze pins, the reported-only product-claim read and the
reported-only path-delta helper. It never calls a benchmark, never invokes a
D1-D4 classifier and never mutates state.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evaluation import v68_item2_precondition_gate_v4 as G

REPO = Path(__file__).resolve().parents[2]


def test_multiset_relation_is_a_set_relation_not_a_total():
    # equal totals must NOT satisfy the relation when a role is short
    rel = G.multiset_relation({"a": 4}, {"a": 3, "b": 1})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"a": 1}
    assert rel["per_role"]["a"] == {"frozen": 4, "post_repair": 3,
                                   "satisfied": False, "deficit": 1}


def test_multiset_relation_superset_and_extra_roles():
    rel = G.multiset_relation({"a": 1, "b": 1}, {"a": 2, "b": 1, "c": 9})
    assert rel["superset"] is True
    assert rel["deficit_roles"] == {}


def test_multiset_relation_missing_role_is_a_deficit():
    rel = G.multiset_relation({"a": 1, "b": 1}, {"a": 2})
    assert rel["superset"] is False
    assert rel["deficit_roles"] == {"b": 1}


def test_marker_lines_present_and_absent():
    text = "alpha\nbeta token\ngamma\ntoken again\n"
    assert G.marker_lines(text, "token") == [2, 4]
    assert G.marker_lines(text, "absent_9f3a") == []


def test_role_of_server_and_offline():
    assert G.role_of("results/product/server_slice/x/served.bundle.json") == "server/served"
    assert G.role_of("results/product/offline_slice/x/rent-default.bundle.json") == "offline/rent-default"


def test_classify_language_on_frozen_texts():
    fr = ("Sous quelles conditions un bailleur peut-il résilier un bail "
          "d'habitation pour retard dans le paiement du loyer selon le droit "
          "suisse, et quelles exceptions ou limites jurisprudentielles existent ?")
    de = "Kündigung Mietvertrag Mietrecht"
    it = ("In quali condizioni il locatore può risolvere un contratto di "
          "locazione per ritardo nel pagamento dell'affitto secondo il diritto "
          "svizzero, e quali eccezioni o limiti giurisprudenziali esistono?")
    assert G.classify_language(fr) == "fr"
    assert G.classify_language(de) == "de"
    assert G.classify_language(it) == "it"


def test_sha256_json_is_key_order_invariant():
    assert G.sha256_json({"a": 1, "b": 2}) == G.sha256_json({"b": 2, "a": 1})
    assert G.sha256_json({"a": 1}) != G.sha256_json({"a": 2})


def test_bundle_path_delta_is_path_set_only():
    d = G.bundle_path_delta(["a", "b", "c"], ["b", "c", "d"])
    assert d["added"] == ["d"]
    assert d["removed"] == ["a"]
    assert d["added_count"] == 1 and d["removed_count"] == 1
    assert d["n_prior"] == 3 and d["n_current"] == 3


def test_prior_gate_delta_paths():
    # The prior gate result must exist and the current gate must report a delta.
    prior = REPO / "results/evaluation/v68_item2_precondition_gate/50370939399.json"
    assert prior.is_file()
    rec = G.inventory_delta(
        "results/evaluation/v68_item2_precondition_gate/50370939399.json",
        [{"path": "a"}, {"path": "b"}])
    assert rec["available"] is True
    assert rec["prior_run_id"] == "50370939399"
    assert isinstance(rec["added"], list)


def test_hypothesis_pins_resolve_on_the_mount_if_present():
    mount = Path("/tmp/lex_accepted/product")
    if not (mount / "state/product.json").is_file():
        pytest.skip("accepted product mount not present in this environment")
    hyp = json.loads((REPO / G.HYP_REL).read_text(encoding="utf-8"))
    res = G.verify_pins(hyp)
    assert res["all_match"] is True, [c for c in res["checks"] if not c["match"]]


def test_freeze_record_pins_hypothesis_instrument_and_test():
    freeze_path = REPO / G.FREEZE_REL
    assert freeze_path.is_file()
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    hyp_path = REPO / G.HYP_REL
    inst_path = REPO / "evaluation/v68_item2_precondition_gate_v4.py"
    test_path = REPO / "tests/evaluation/test_v68_item2_precondition_gate_53229679985.py"
    assert freeze["hypothesis"]["sha256"] == hashlib.sha256(hyp_path.read_bytes()).hexdigest()
    assert freeze["instrument"]["sha256"] == hashlib.sha256(inst_path.read_bytes()).hexdigest()
    assert freeze["contract_test"]["sha256"] == hashlib.sha256(test_path.read_bytes()).hexdigest()


def test_mount_advance_disclosure_reports_without_gating():
    hyp = {
        "prior_gate_result": {
            "run_id": "50370939399",
            "mount_head_at_that_run": "fe3e1030b55760a1d4bc4d6e29ad98693bb0c9d3",
            "mount_state_sha256_at_that_run": "31100e105eb0d389ca358c5c3f9809fb164811c39b334885ed1416066f9a70ab",
            "leg_source_sha256_at_that_run": "82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce",
        },
        "leg_markers_FROZEN": {
            "sha256_at_mount": "82cea13122b13a60e4da746072af4a185f9e4b2e0ef51853d6273acb7a1bb6ce",
        },
        "population_FROZEN": {
            "mount_state_product_json": {
                "sha256": "38c1d704987a4e2e04b3b76cbb945dd02d9861d6f21bd1f41ac19e4692e351f7",
            },
        },
    }
    r4 = {
        "mount_head": "dfd1d947c0bb7e78ffea1a6092a309c7f504ad6f",
        "accepted_cycle_pointer_in_product_state": "CYCLE_40284658455",
        "expected_cycle_pointer": "CYCLE_40284658455",
        "accepted_commit_pointer_in_product_state": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
        "expected_commit_pointer": "7be4480ed3ca623b77ea082404ca3b5b7ac5ee83",
    }
    d = G.mount_advance_disclosure(hyp, r4)
    assert d["mount_head_advanced"] is True
    assert d["mount_state_changed"] is True
    assert d["leg_source_unchanged"] is True
    assert d["accepted_pointer_unchanged"] is True
    # pure function must not gate: no verdict key
    assert "verdict" not in d


def test_product_own_family_claim_helper_is_reported_only():
    mount = Path("/tmp/lex_accepted/product")
    claim = mount / "results/product/counter_content_family/CYCLE_40257275384.json"
    if not claim.is_file():
        pytest.skip("accepted product mount without the product claim file")
    hyp = json.loads((REPO / G.HYP_REL).read_text(encoding="utf-8"))
    out = G.product_own_family_claim(hyp)
    assert out["available"] is True
    assert out["sha_matches"] is True
    assert out["ordered_work_2_full_success_rule_met"] is True
    assert "verdict" not in out
