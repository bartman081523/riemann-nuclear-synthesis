"""Preserve the preregistered 090–092 corpus snapshot after the ABC extension.

Only the explicitly audited import-free valuation module is projected away
for comparisons to the historical frozen summaries. Current-corpus tests
still count and inspect every file, including the new module. No raw ledger,
preregistration, or historical decision threshold is changed.
"""
def snapshot_090_092(summary: dict) -> dict:
    filename = "Weil/WittValuationVerified.lean"
    added = [row for row in summary["per_file"] if row["file"] == filename]
    assert len(added) == 1, "expected exactly one audited Witt valuation extension"
    row = added[0]
    assert row == {
        "file": filename, "imports": 0, "mathlib_imports": 0,
        "mathlib_modules": [], "local_structs": [], "assumed_props": 0,
        "assumed_detail": {}, "theorems": 15, "defs": 4,
        "sorries": 0, "axioms": 0,
    }
    projected = dict(summary)
    for field, decrement in (("n_files", 1), ("n_theorems", 15), ("n_defs", 4)):
        projected[field] -= decrement
    projected["per_file"] = [r for r in summary["per_file"] if r["file"] != filename]
    projected["ratio_assumed_per_theorem"] = (
        projected["n_assumed_props"] / projected["n_theorems"])
    # The current build artifact count belongs to the current corpus, not this snapshot.
    projected["olean_count"] = None
    return projected
