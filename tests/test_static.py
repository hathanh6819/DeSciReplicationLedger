from pathlib import Path


SOURCE = Path("contracts/DeSciReplicationLedger.py").read_text(encoding="utf-8")


def test_required_header_and_contract_name():
    lines = SOURCE.splitlines()
    assert lines[0] == "# v0.2.16"
    assert lines[2] == "from genlayer import *"
    assert "class DeSciReplicationLedger(gl.Contract):" in SOURCE


def test_custody_and_consensus_guards_present():
    for token in (
        "gl.vm.run_nondet", "_EoaRecipient", "UNRESOLVED", "MAX_REVISIONS",
        "total_locked_wei", "CONTRADICTION_BPS", "value=u256(payout)",
    ):
        assert token in SOURCE


def test_no_secrets_or_version_suffix_names():
    lowered = SOURCE.lower()
    for token in ("private_key", "pinata_jwt", "api_secret"):
        assert token not in lowered
