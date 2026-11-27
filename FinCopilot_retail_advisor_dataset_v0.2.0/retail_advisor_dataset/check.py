"""Verify a packaged dataset without regenerating or modifying it."""
import hashlib
import json
import sys
from pathlib import Path

from generate import validate


def check(root):
    root=Path(root)
    manifest=json.loads((root/"manifest.json").read_text(encoding="utf-8"))
    for name,digest in manifest["sha256"].items():
        actual=hashlib.sha256((root/name).read_bytes()).hexdigest()
        if actual!=digest: raise ValueError(f"Checksum failed: {name}")
    rows=[]
    for split in ("train","validation","test"):
        current=[json.loads(line) for line in (root/f"{split}.jsonl").read_text(encoding="utf-8").splitlines() if line]
        if len(current)!=manifest["rows_by_split"][split] or any(r["split"]!=split for r in current):
            raise ValueError(f"Split inconsistent: {split}")
        rows.extend(current)
    validate(rows)
    if len(rows)!=manifest["rows"] or len({r["scenario_group"] for r in rows})!=manifest["unique_scenarios"]:
        raise ValueError("Manifest counts inconsistent")
    print(f"Verified {len(rows)} rows, {manifest['unique_scenarios']} scenario groups, {manifest['scenario_families']} families. Review status: {manifest['review_status']}.")


if __name__=="__main__": check(Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/"data")
