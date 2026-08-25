from pathlib import Path
import ast
import hashlib


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "contracts" / "DeSciReplicationLedger.py"
source = CONTRACT.read_bytes()
text = source.decode("ascii")
ast.parse(text, filename=str(CONTRACT))

required = (
    "class DeSciReplicationLedger(gl.Contract)", "gl.vm.run_nondet", "_EoaRecipient",
    "UNRESOLVED", "recovery_available_at", "CONTRADICTION_BPS", "total_locked_wei",
)
for token in required:
    if token not in text:
        raise SystemExit("FAIL missing invariant: " + token)

lowered = text.lower()
for token in ("private_key", "pinata_jwt", "api_secret"):
    if token in lowered:
        raise SystemExit("FAIL forbidden token: " + token)

print("OK contract_sha256=" + hashlib.sha256(source).hexdigest())
print("OK release invariants complete")
