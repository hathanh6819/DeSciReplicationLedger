# DeSciReplicationLedger specification

## Actors

- **Sponsor:** defines the original claim and funds one bounty.
- **Replicator:** must differ from the sponsor and submits the active evidence package.
- **Keeper:** any account may conduct review, finalize consensus, release a matured payout, or invoke an available refund. Permissionless progress prevents censorship and abandonment locks.

The contract does not prove institutional independence. It only enforces sponsor/replicator address separation and describes this limitation truthfully.

## Original claim profile

The sponsor supplies canonical JSON with exactly:

- `outcome_label`: bounded natural-language primary endpoint;
- `effect_direction`: `-1` or `1`;
- `effect_size_milli`: positive scaled integer;
- `tolerance_bps`: positive integer tolerance;
- `minimum_sample_size`: positive integer.

This profile narrows the semantic question and prevents a reviewer from choosing a different endpoint after results are known.

## Persistent records

- `Bounty`: sponsor, immutable paper, claim profile, funding, deadline, status, active replication.
- `Replication`: replicator, canonical manifest and hash, revision, outcome, payout, recovery/settlement deadlines.
- `Review`: method fidelity, data support, outcome, confidence, unavailable mask, failure stage.

All stored composite records are canonical JSON strings to keep the public ABI simple and audit readbacks easily.

## Review semantics

`method_fidelity`, `data_support`, and `confidence` are integers `0..2`. `outcome` is one of `FULL`, `PARTIAL`, `CONTRADICTION`, `INVALID`. A non-invalid outcome cannot have zero method fidelity or zero data support.

Source unavailability takes precedence over semantic output and produces `UNRESOLVED`. Low-confidence or unsupported results deterministically become `INVALID` during finalization.

## Invariants

- `locked + paid + refunded == funded` globally.
- A revision never requests new custody.
- Only `release_bounty` changes a settled replication into a terminal payout/refund.
- Every terminal transfer uses an explicit EOA contract interface.
- A missing submission, abandoned unresolved review, exhausted revision, or invalid consensus has a sponsor refund path.
- Historical manifest/review fields are not silently overwritten after a terminal result.

## Explicit non-goals

- Running untrusted Jupyter notebooks inside validators.
- Computing statistics from arbitrary large CSV/video evidence.
- Proving researcher identity, laboratory independence, peer-review credentials, or scientific truth.
- Supporting multiple simultaneous replicators against the same escrow.
- A frontend.

