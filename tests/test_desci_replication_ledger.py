import hashlib
import json

import pytest
import gltest.direct.loader as direct_loader


CONTRACT = "contracts/DeSciReplicationLedger.py"
PAPER_URL = "https://gateway.pinata.cloud/ipfs/paper"
PROTOCOL_URL = "https://gateway.pinata.cloud/ipfs/protocol"
DATA_URL = "https://gateway.pinata.cloud/ipfs/data"
ANALYSIS_URL = "https://gateway.pinata.cloud/ipfs/analysis"
REPORT_URL = "https://gateway.pinata.cloud/ipfs/report"
PAPER = "Original study reports a positive primary outcome with effect size 500 milli-units."
PROTOCOL = "Replication follows the registered population, intervention, controls, and primary endpoint."
DATA = "Raw-data summary: n=180, complete records, positive primary effect of 490 milli-units."
ANALYSIS = "The preregistered analysis reproduces the primary outcome within the declared tolerance."
REPORT = "Independent replication reports a full replication of the registered primary claim."


@pytest.fixture(autouse=True)
def _windows_fd0_workaround(monkeypatch):
    original = direct_loader._inject_message_to_fd0

    def inject(vm):
        try:
            original(vm)
        except PermissionError:
            pass

    monkeypatch.setattr(direct_loader, "_inject_message_to_fd0", inject)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def claim_profile():
    return json.dumps({
        "effect_direction": 1,
        "effect_size_milli": 500,
        "minimum_sample_size": 100,
        "outcome_label": "primary biomarker reduction",
        "tolerance_bps": 1500,
    }, sort_keys=True, separators=(",", ":"))


def item(role, url, body):
    return {"role": role, "sha256": digest(body), "url": url}


def manifest(bounty_id=1, data_url=DATA_URL, data_body=DATA):
    return json.dumps({
        "analysis": item("analysis", ANALYSIS_URL, ANALYSIS),
        "bounty_id": bounty_id,
        "original_paper": item("original_paper", PAPER_URL, PAPER),
        "protocol": item("protocol", PROTOCOL_URL, PROTOCOL),
        "raw_data": item("raw_data", data_url, data_body),
        "report": item("report", REPORT_URL, REPORT),
    }, sort_keys=True, separators=(",", ":"))


def review(outcome="FULL", method=2, support=2, confidence=2):
    return json.dumps({
        "confidence": confidence, "data_support": support,
        "method_fidelity": method, "outcome": outcome,
    })


def mock_sources(vm, result=review(), data_body=DATA):
    for url, body in (
        (PAPER_URL, PAPER), (PROTOCOL_URL, PROTOCOL), (DATA_URL, data_body),
        (ANALYSIS_URL, ANALYSIS), (REPORT_URL, REPORT),
    ):
        vm.mock_web(url.replace(".", r"[.]"), {"status": 200, "body": body})
    vm.mock_llm(r"independent scientific replication reviewer", result)


def deploy_bounty(vm, direct_deploy, owner):
    vm.strict_mocks = True
    vm.check_pickling = True
    vm.sender = owner
    contract = direct_deploy(CONTRACT)
    vm.value = 10_000
    bounty_id = contract.submit_bounty(
        "Replication bounty", "doi:10.1000/demo", PAPER_URL, digest(PAPER),
        claim_profile(), 3600, 5,
    )
    vm.value = 0
    return contract, bounty_id


def log(contract, vm, replicator, body=None):
    vm.sender = replicator
    return contract.log_replication(1, body or manifest())


def unlock(contract, replication_id=1):
    value = json.loads(contract.replications[replication_id])
    value["settlement_available_at"] = "0"
    contract.replications[replication_id] = json.dumps(value, sort_keys=True, separators=(",", ":"))


def test_full_replication_releases_full_bounty(direct_vm, direct_deploy, direct_owner, direct_alice):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    mock_sources(direct_vm)
    assert log(contract, direct_vm, direct_alice) == 1
    direct_vm.sender = direct_owner
    assert contract.conduct_dual_review(1) == "DUAL_REVIEW"
    assert contract.finalize_consensus(1) == "FULL"
    unlock(contract)
    assert contract.release_bounty(1) == 10_000
    assert contract.get_bounty(1)["status"] == "BOUNTY_RELEASED"
    assert contract.get_accounting() == {
        "funded_wei": "10000", "locked_wei": "0", "paid_wei": "10000", "refunded_wei": "0"
    }


@pytest.mark.parametrize("outcome,bps", [("PARTIAL", 6000), ("CONTRADICTION", 8000)])
def test_proportional_outcome_and_sponsor_refund(
    direct_vm, direct_deploy, direct_owner, direct_alice, outcome, bps
):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    mock_sources(direct_vm, review(outcome))
    log(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_owner
    contract.conduct_dual_review(1)
    assert contract.finalize_consensus(1) == outcome
    unlock(contract)
    payout = 10_000 * bps // 10_000
    assert contract.release_bounty(1) == payout
    accounting = contract.get_accounting()
    assert accounting["paid_wei"] == str(payout)
    assert accounting["refunded_wei"] == str(10_000 - payout)


def test_invalid_review_refunds_sponsor(direct_vm, direct_deploy, direct_owner, direct_alice):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    mock_sources(direct_vm, review("INVALID", 0, 0, 1))
    log(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_owner
    contract.conduct_dual_review(1)
    assert contract.finalize_consensus(1) == "INVALID"
    unlock(contract)
    assert contract.release_bounty(1) == 10_000
    assert contract.get_accounting()["refunded_wei"] == "10000"


def test_unavailable_is_retryable_then_succeeds(direct_vm, direct_deploy, direct_owner, direct_alice):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    direct_vm.mock_web(DATA_URL.replace(".", r"[.]"), {"status": 503, "body": "down"})
    log(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_owner
    assert contract.conduct_dual_review(1) == "UNRESOLVED"
    assert contract.get_review(1)["unavailable_mask"] != 0
    assert contract.get_accounting()["locked_wei"] == "10000"
    direct_vm.clear_mocks()
    mock_sources(direct_vm)
    direct_vm.sender = direct_alice
    assert contract.revise_unresolved(1, manifest()) == 2
    direct_vm.sender = direct_owner
    assert contract.conduct_dual_review(1) == "DUAL_REVIEW"


def test_second_unresolved_can_refund_without_new_funding(direct_vm, direct_deploy, direct_owner, direct_alice):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    direct_vm.mock_web(DATA_URL.replace(".", r"[.]"), {"status": 503, "body": "down"})
    log(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_owner
    contract.conduct_dual_review(1)
    direct_vm.clear_mocks()
    direct_vm.mock_web(DATA_URL.replace(".", r"[.]"), {"status": 503, "body": "down"})
    direct_vm.sender = direct_alice
    contract.revise_unresolved(1, manifest())
    direct_vm.sender = direct_owner
    assert contract.conduct_dual_review(1) == "UNRESOLVED"
    assert contract.refund_expired(1) == 10_000
    assert contract.get_bounty(1)["status"] == "REFUNDED"


def test_abandoned_first_unresolved_has_deadline_recovery(direct_vm, direct_deploy, direct_owner, direct_alice):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    direct_vm.mock_web(DATA_URL.replace(".", r"[.]"), {"status": 503, "body": "down"})
    log(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_owner
    contract.conduct_dual_review(1)
    replication = json.loads(contract.replications[1])
    replication["recovery_available_at"] = "0"
    contract.replications[1] = json.dumps(replication, sort_keys=True, separators=(",", ":"))
    assert contract.refund_expired(1) == 10_000
    assert contract.get_accounting()["locked_wei"] == "0"


def test_sponsor_cannot_self_replicate(direct_vm, direct_deploy, direct_owner):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    direct_vm.sender = direct_owner
    with pytest.raises(Exception, match="replicator"):
        contract.log_replication(1, manifest())


def test_manifest_must_be_canonical_and_paper_bound(direct_vm, direct_deploy, direct_owner, direct_alice):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    direct_vm.sender = direct_alice
    with pytest.raises(Exception, match="canonical"):
        contract.log_replication(1, json.dumps(json.loads(manifest()), indent=2))
    bad = json.loads(manifest())
    bad["original_paper"]["sha256"] = "0" * 64
    with pytest.raises(Exception, match="paper binding"):
        contract.log_replication(1, json.dumps(bad, sort_keys=True, separators=(",", ":")))


def test_model_extra_key_fails_closed(direct_vm, direct_deploy, direct_owner, direct_alice):
    contract, _ = deploy_bounty(direct_vm, direct_deploy, direct_owner)
    value = json.loads(review())
    value["reason"] = "extra"
    mock_sources(direct_vm, json.dumps(value))
    log(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_owner
    assert contract.conduct_dual_review(1) == "UNRESOLVED"
    assert contract.get_review(1)["failure_stage"] == "MODEL_INVALID"


def test_unknown_bounty_views_are_empty(direct_vm, direct_deploy, direct_owner):
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT)
    assert contract.get_bounty(1) == {}
    assert contract.get_replication(1) == {}
    assert contract.get_review(1) == {}
