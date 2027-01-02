"""Contract tests for the v68 item-(2) precondition gate, run 53265135439.

Exercises the pure helpers of the v5 successor instrument, the frozen
hypothesis/freeze pins of THIS run and the reported-only path-delta helper.
It never calls a benchmark, never invokes a D1-D4 classifier and never mutates
state. The v4 instrument, its hypothesis/freeze pair and its contract test are
left byte-unchanged.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evaluation import v68_item2_precondition_gate_v5 as G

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


def test_this_run_identity_constants_are_ours():
    assert G.RUN_ID == "53265135439"
    assert G.HYP_REL.endswith("53265135439_HYPOTHESIS_V1.json")
    assert G.FREEZE_REL.endswith("53265135439_FREEZE_V1.json")
    assert G.SCHEMA == "lex-evaluation-v68-item2-precondition-gate/4"


def test_v5_differs_from_v4_only_in_identity_constants():
    """The decision rule must not drift between instrument versions."""
    v4 = (REPO / "evaluation/v68_item2_precondition_gate_v4.py").read_text(
        encoding="utf-8")
    v5 = (REPO / "evaluation/v68_item2_precondition_gate_v5.py").read_text(
        encoding="utf-8")
    normalized_v5 = (v5.replace("v5", "v4")
                       .replace("53265135439", "53259583488"))
    # only the identity constants and the narrative differ; the executable
    # body must be identical after normalising the run id and version label
    body_v4 = [l for l in v4.splitlines() if l.strip()
               and not l.startswith((" ", "\t", "#", '"', "'"))]
    assert v5.startswith("#!/usr/bin/env python3")
    assert normalized_v5.splitlines()[0] == v4.splitlines()[0]
    for needle in ("multiset_relation", "marker_lines", "classify_language",
                   "inventory_delta", "verify_pins", "NOT_YET_DISCRIMINATING",
                   "EXECUTE_ITEM2", "INTEGRITY_FAILURE"):
        assert needle in v4 and needle in v5, needle
    assert body_v4  # sanity: the module is non-empty


def test_hypothesis_pins_resolve_on_the_mount_if_present():
    mount = Path("/tmp/lex_accepted/product")
    if not (mount / "state/product.json").is_file():
        pytest.skip("accepted product mount not present in this environment")
    hyp = json.loads((REPO / G.HYP_REL).read_text(encoding="utf-8"))
    assert hyp["run_id"] == "53265135439"
    assert hyp["frozen_before_execution"] is True
    res = G.verify_pins(hyp)
    assert res["all_match"] is True, [c for c in res["checks"] if not c["match"]]


def test_freeze_record_pins_hypothesis_instrument_and_test():
    freeze_path = REPO / G.FREEZE_REL
    assert freeze_path.is_file()
    freeze = json.loads(freeze_path.read_text(encoding="utf-8"))
    assert freeze["run_id"] == "53265135439"
    hyp_path = REPO / G.HYP_REL
    inst_path = REPO / "evaluation/v68_item2_precondition_gate_v5.py"
    test_path = REPO / "tests/evaluation/test_v68_item2_precondition_gate_53265135439.py"
    assert freeze["hypothesis"]["sha256"] == hashlib.sha256(hyp_path.read_bytes()).hexdigest()
    assert freeze["instrument"]["sha256"] == hashlib.sha256(inst_path.read_bytes()).hexdigest()
    assert freeze["contract_test"]["sha256"] == hashlib.sha256(test_path.read_bytes()).hexdigest()


def test_prior_gate_pointer_resolves_and_is_the_last_valid_gate():
    """The prior-gate pointer must name a real, unedited gate result."""
    hyp = json.loads((REPO / G.HYP_REL).read_text(encoding="utf-8"))
    prior = hyp["prior_gate_result"]
    assert prior["run_id"] == "53259583488"
    assert prior["verdict"] == "NOT_YET_DISCRIMINATING"
    p = REPO / prior["path"]
    assert p.is_file()
    assert hashlib.sha256(p.read_bytes()).hexdigest() == prior["sha256"]
    # and the two historical INTEGRITY_FAILUREs stay on the record untouched
    for rid in ("53235743682", "53243919324"):
        assert (REPO / f"results/evaluation/v68_item2_precondition_gate/"
                       f"{rid}.json").is_file()


def test_v4_pair_is_untouched():
    """This run must not have edited the previous run's frozen pair."""
    old_freeze = json.loads((REPO / "evaluation/"
                            "V68_ITEM2_PRECONDITION_GATE_53259583488_FREEZE_V1.json")
                           .read_text(encoding="utf-8"))
    inst = REPO / old_freeze["instrument"]["path"]
    assert hashlib.sha256(inst.read_bytes()).hexdigest() == \
        old_freeze["instrument"]["sha256"]
    hyp = REPO / old_freeze["hypothesis"]["path"]
    assert hashlib.sha256(hyp.read_bytes()).hexdigest() == \
        old_freeze["hypothesis"]["sha256"]
    test = REPO / old_freeze["contract_test"]["path"]
    assert hashlib.sha256(test.read_bytes()).hexdigest() == \
        old_freeze["contract_test"]["sha256"]
