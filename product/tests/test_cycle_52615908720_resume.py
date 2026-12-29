import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DIAG = REPO / "results/product/orchestration/CYCLE_52615908720_resume_diagnosis.json"


def test_resume_diagnosis_exists_and_is_well_formed():
    d = json.loads(DIAG.read_text())
    assert d["schema"] == "product-resume-diagnosis/2"
    assert d["run_id"] == "52615908720"
    assert d["direction_version"] == 68
    assert d["adjudication"]["accepted"] is False
    assert d["adjudication"]["audit_ref_exists"] is False
    assert d["self_minted_gate"]["exists"] is False
    assert d["durable_delta"]["snapshot_head"].startswith("0d60cefb")
    # preserved work named
    assert any("0d60cefb" in w for w in d["preserved_valid_work"])
    # no gate file
    assert not (REPO / "results/audit/product/CYCLE_52615908720_GATE.json").exists()


def test_diagnosis_names_orchestration_mechanism_and_scope_clean():
    d = json.loads(DIAG.read_text())
    mech = d["orchestration"]["mechanism"]
    assert mech["status"] == "OBSERVED_NO_AUDIT_REF_NO_ACCEPT_COMMIT"
    assert d["verification"]["scope_clean"] is True
    assert d["verification"]["self_minted_gate"] is False
    # changed paths are in scope
    allowed = ("product/", "tests/product/", "results/product/", "reports/product/", "state/product.json", "data/product/")
    for p in d["durable_delta"]["changed_paths"]:
        assert p.startswith(allowed), p
