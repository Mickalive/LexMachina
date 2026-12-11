"""Contract tests for the v68 item-(2) precondition gate.

These exercise the pure decision helpers, never a benchmark or the product.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from evaluation import v68_item2_precondition_gate as G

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


def test_hypothesis_family_pins_resolve_on_the_mount_if_present():
    if not (G.MOUNT / "state/product.json").is_file():
        pytest.skip("accepted product mount not present in this environment")
    hyp = json.loads((REPO / G.HYP_REL).read_text(encoding="utf-8"))
    res = G.verify_pins(hyp)
    assert res["all_match"] is True, [c for c in res["checks"] if not c["match"]]
