#!/usr/bin/env python3
"""Run one payout and one expiry-refund lifecycle. Never deploys or retries."""

import hashlib
import json
import os
import time

import requests
from genlayer_py import create_account, create_client, studionet
from genlayer_py.types.transactions import TransactionStatus


CONTRACT = os.environ["DESCI_CONTRACT_ADDRESS"]
WEI = 10**18
EVIDENCE = {
    "analysis": {"role": "analysis", "sha256": "891cff96dbedf30e0755ce6603d81e32fd0cb3ed85f9de73d4872028853933b0", "url": "https://gateway.pinata.cloud/ipfs/QmZ3D9hWLuKULfqqyhvZGcqDpJgosPanWfL4C9ZYJZ7rWh"},
    "original_paper": {"role": "original_paper", "sha256": "0574988812b44db5b220caf17af41abbf0c1fe56b81aa004d043caa837c523da", "url": "https://gateway.pinata.cloud/ipfs/QmZH34XYfSE95ZKVbbgKcHndxpZq2u1B81dyYsRQVvRhsH"},
    "protocol": {"role": "protocol", "sha256": "7e97d4b1014540d7ff5d932b6c53aefda931a9dfced8975bbad32a1390e99b13", "url": "https://gateway.pinata.cloud/ipfs/QmNy9unMcRnyUebqcu2EHnNJ9rpXVQJrpLyNSLYZRkDfce"},
    "raw_data": {"role": "raw_data", "sha256": "e29c2bde3858d14806c1b04eecb8a430772d7b833e51fea61f806838aa7602e5", "url": "https://gateway.pinata.cloud/ipfs/QmQy9fAy85rXDxoRrUGc84sTqDtjWpK25DKFcASsUVvExG"},
    "report": {"role": "report", "sha256": "7b30c24236f52bc6433dc6eedfffd367ca6752a24de393dca6c3b68a06cd91a7", "url": "https://gateway.pinata.cloud/ipfs/QmNaqyYPU6JvwcqF3n2yFiSU7zCRH4pYUzUyVLkyLUYahS"},
}


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def check(condition, label):
    if not condition:
        raise RuntimeError("CHECKPOINT FAILED: " + label)
    print("CHECKPOINT OK:", label, flush=True)


def read(client, method, args=None):
    result = client.read_contract(address=CONTRACT, function_name=method, args=args or [])
    print(f"READ {method}={canonical(result)}", flush=True)
    return result


def write(client, method, args, value=0, timeout=900):
    tx = client.write_contract(address=CONTRACT, function_name=method, args=args, value=value)
    print(f"WRITE {method} tx={tx}", flush=True)
    receipt = client.wait_for_transaction_receipt(
        tx, status=TransactionStatus.FINALIZED, interval=3000,
        retries=max(1, timeout // 3), full_transaction=False,
    )
    status = str(receipt.get("status_name", receipt.get("status", ""))).upper()
    result = str(receipt.get("result_name", receipt.get("result", ""))).upper()
    print(f"FINAL {method} status={status} result={result}", flush=True)
    check("ERROR" not in result and "FAILED" not in status, method + " finalized")
    return str(tx)


def wait_until(timestamp, label):
    while True:
        remaining = int(timestamp) - int(time.time()) + 3
        if remaining <= 0:
            return
        print(f"WAIT {label}: {remaining}s", flush=True)
        time.sleep(min(remaining, 10))


def verify_evidence():
    for role, item in EVIDENCE.items():
        body = requests.get(item["url"], timeout=60).content
        observed = hashlib.sha256(body).hexdigest()
        check(observed == item["sha256"], role + " gateway digest " + observed)


def main():
    sponsor = create_account(os.environ["DESCI_SPONSOR_PRIVATE_KEY"])
    replicator = create_account(os.environ["DESCI_REPLICATOR_PRIVATE_KEY"])
    sponsor_client = create_client(chain=studionet, account=sponsor)
    replicator_client = create_client(chain=studionet, account=replicator)
    print(f"contract={CONTRACT}", flush=True)
    print(f"sponsor={sponsor.address}", flush=True)
    print(f"replicator={replicator.address}", flush=True)
    verify_evidence()
    check(read(sponsor_client, "get_counts") == {"bounties": "0", "replications": "0"}, "fresh deployment")

    claim = canonical({
        "effect_direction": 1, "effect_size_milli": 500,
        "minimum_sample_size": 100, "outcome_label": "simulated biomarker reduction",
        "tolerance_bps": 1500,
    })
    common = [
        "Synthetic replication bounty", "synthetic:biomarker-demo",
        EVIDENCE["original_paper"]["url"], EVIDENCE["original_paper"]["sha256"], claim,
    ]
    txs = {}
    txs["submit_payout_bounty"] = write(sponsor_client, "submit_bounty", common + [3600, 5], value=WEI)
    txs["submit_recovery_bounty"] = write(
        sponsor_client, "submit_bounty",
        ["Synthetic recovery bounty", "synthetic:recovery-demo"] + common[2:] + [60, 5],
        value=WEI // 5,
    )
    payout_bounty = read(sponsor_client, "get_bounty", [1])
    recovery_bounty = read(sponsor_client, "get_bounty", [2])
    check(payout_bounty["locked_wei"] == str(WEI), "payout custody locked")
    check(recovery_bounty["locked_wei"] == str(WEI // 5), "recovery custody locked")

    manifest = canonical({"bounty_id": 1, **EVIDENCE})
    print("manifest=" + manifest, flush=True)
    print("manifest_sha256=" + hashlib.sha256(manifest.encode()).hexdigest(), flush=True)
    check(manifest == canonical(json.loads(manifest)), "canonical manifest")
    txs["log_replication"] = write(replicator_client, "log_replication", [1, manifest])
    check(read(replicator_client, "get_replication", [1])["status"] == "REPLICATION_LOGGED", "replication logged")

    txs["conduct_dual_review"] = write(sponsor_client, "conduct_dual_review", [1], timeout=1200)
    review = read(sponsor_client, "get_review", [1])
    check(review["status"] == "DUAL_REVIEW" and review["unavailable_mask"] == 0, "dual review available")
    txs["finalize_consensus"] = write(sponsor_client, "finalize_consensus", [1])
    replication = read(sponsor_client, "get_replication", [1])
    check(replication["outcome"] == "FULL" and replication["payout_wei"] == str(WEI), "full replication consensus")

    wait_until(replication["settlement_available_at"], "settlement delay")
    replicator_before = int(replicator_client.get_balance(replicator.address))
    txs["release_bounty"] = write(replicator_client, "release_bounty", [1])
    time.sleep(5)
    replicator_after = int(replicator_client.get_balance(replicator.address))
    check(replicator_after - replicator_before == WEI, "replicator received exactly 1 GEN")
    check(read(replicator_client, "get_replication", [1])["status"] == "BOUNTY_RELEASED", "payout terminal state")

    wait_until(recovery_bounty["submission_deadline"], "recovery deadline")
    sponsor_before = int(sponsor_client.get_balance(sponsor.address))
    txs["refund_expired"] = write(sponsor_client, "refund_expired", [2])
    time.sleep(5)
    sponsor_after = int(sponsor_client.get_balance(sponsor.address))
    check(sponsor_after - sponsor_before == WEI // 5, "sponsor received exactly 0.2 GEN refund")
    accounting = read(sponsor_client, "get_accounting")
    check(accounting == {
        "funded_wei": str(WEI + WEI // 5), "locked_wei": "0",
        "paid_wei": str(WEI), "refunded_wei": str(WEI // 5),
    }, "final accounting reconciled")
    check(read(sponsor_client, "get_bounty", [2])["status"] == "REFUNDED", "recovery terminal state")
    print("LIFECYCLE_COMPLETE", flush=True)
    print("transactions=" + canonical(txs), flush=True)
    print("review=" + canonical(review), flush=True)


if __name__ == "__main__":
    main()
