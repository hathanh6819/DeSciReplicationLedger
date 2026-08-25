# DeSciReplicationLedger

`DeSciReplicationLedger` is a single GenLayer Intelligent Contract that escrows GEN for independent scientific replication work. A sponsor locks a bounty against an immutable paper and a bounded original-claim profile. An independent replicator submits a canonical IPFS evidence package. GenLayer validators review methodology and result support, while deterministic contract code derives payout and refund amounts.

There is no frontend and no deployment automation in this repository.

Verified StudioNet deployment: `0x97A00f8e25e857AF2e6C123eFFE94198D2b16ecF`. The deployed source matches the local contract exactly. A bounded lifecycle produced a `FULL` consensus result, a real `1 GEN` replicator balance increase, and a separate exact `0.2 GEN` expiry refund. See [verification/studionet-lifecycle-2026-08-25.md](verification/studionet-lifecycle-2026-08-25.md).

## Lifecycle

`SUBMITTED -> REPLICATION_LOGGED -> DUAL_REVIEW -> CONSENSUS_SETTLED -> BOUNTY_RELEASED | REFUNDED`

Evidence failure produces `UNRESOLVED`. The replicator may submit one bounded revision without additional funding. If they abandon it—or the second review is still unresolved—the sponsor has a deadline-based refund path.

## Outcomes and custody

| Outcome | Replicator | Sponsor |
| --- | ---: | ---: |
| `FULL` | 100% | 0% |
| `PARTIAL` | 60% | 40% |
| `CONTRADICTION` | 80% | 20% |
| `INVALID` | 0% | 100% |
| No submission / unresolved recovery | 0% | 100% |

Rewarding a credible contradiction is intentional: discovering that a published claim does not replicate is valuable research output.

## Evidence boundary

The contract does not execute notebooks, parse arbitrary CSV tables, or certify scientific truth. It reviews four immutable, digest-bound textual artifacts:

- `protocol`: replication design and deviations;
- `raw_data`: bounded data summary and provenance statement;
- `analysis`: statistical analysis report;
- `report`: final replication conclusion.

The manifest also rebinds the sponsor-registered `original_paper`. Every artifact has an exact role, approved IPFS gateway URL, and SHA-256 digest. Validators fetch and verify all bodies independently.

## Consensus output

The model may return exactly:

```json
{"confidence":2,"data_support":2,"method_fidelity":2,"outcome":"FULL"}
```

Leader and validators independently evaluate the same package and must agree exactly on the complete six-field tuple, including unavailable mask and failure stage. Deterministic code then applies payout percentages.

## Verification

```powershell
python -m pip install -r requirements.txt
genvm-lint check contracts/DeSciReplicationLedger.py
python -m pytest tests -q
python scripts/verify_release.py
```

Deployment is manual. Do not fund a deployment until its source matches the local SHA-256 and a bounded live recovery plus real-balance payout lifecycle is planned.

See [SPEC.md](SPEC.md), [docs/evidence-schema.md](docs/evidence-schema.md), and [docs/custody-matrix.md](docs/custody-matrix.md).
