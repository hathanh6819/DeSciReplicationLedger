# State and custody matrix

| Current state | Action | Caller | Next state | Custody effect |
| --- | --- | --- | --- | --- |
| none | `submit_bounty` | sponsor | `SUBMITTED` | attached GEN becomes locked |
| `SUBMITTED` | `log_replication` | non-sponsor | `REPLICATION_LOGGED` | none |
| `REPLICATION_LOGGED` | `conduct_dual_review` | anyone | `DUAL_REVIEW` | none |
| `REPLICATION_LOGGED` | unavailable review | anyone | `UNRESOLVED` | none; recovery deadline starts |
| `UNRESOLVED` | `revise_unresolved` | replicator | `REPLICATION_LOGGED` | none; one revision maximum |
| `DUAL_REVIEW` | `finalize_consensus` | anyone | `CONSENSUS_SETTLED` | payout/refund calculated only |
| `CONSENSUS_SETTLED` | `release_bounty` | anyone after delay | `BOUNTY_RELEASED` or `REFUNDED` | real EOA transfers; locked becomes zero |
| expired `SUBMITTED` | `refund_expired` | anyone | `REFUNDED` | 100% sponsor refund |
| abandoned/exhausted `UNRESOLVED` | `refund_expired` | anyone | `REFUNDED` | 100% sponsor refund |

No action creates additional funding or a second active replication. Transaction success alone is insufficient evidence of payout: a live release must verify the recipient balance delta and reconciled accounting.

