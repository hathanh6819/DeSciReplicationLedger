# Evidence schema

The replication manifest is canonical JSON produced with:

```python
json.dumps(data, sort_keys=True, separators=(",", ":"))
```

It has exactly six keys: `bounty_id`, `original_paper`, `protocol`, `raw_data`, `analysis`, and `report`.

Each artifact has exactly:

```json
{"role":"protocol","sha256":"64 lowercase hex characters","url":"approved immutable IPFS gateway URL"}
```

The role must match its manifest position. The paper object must equal the paper registered by the sponsor. URLs must use HTTPS, contain `/ipfs/`, and use an approved gateway host. IP literals, userinfo authorities, mutable arbitrary endpoints, missing bodies, oversized bodies, and digest mismatches fail closed.

Evidence bodies are treated as untrusted quoted data. They cannot change reviewer instructions or payout rules.

## Artifact preparation

1. Export each scientific artifact as a concise UTF-8 text/JSON summary below the contract byte limit.
2. Upload the exact bytes to IPFS.
3. Download through the intended gateway.
4. Compute SHA-256 over the downloaded bytes.
5. Construct canonical manifest JSON.
6. Fetch every URL again before submitting.

Do not place private participant data, credentials, unpublished secrets, or personally identifying clinical data in public IPFS evidence.

