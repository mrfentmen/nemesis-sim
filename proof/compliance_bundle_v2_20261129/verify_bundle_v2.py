#!/usr/bin/env python3
"""Recompute the v2 bundle from raw JSONL and check artifact integrity."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SIM_ROOT = ROOT.parents[1]
sys.path.insert(0, str(SIM_ROOT / "src"))

from nemesis_sim.compliance import CONDITIONS  # noqa: E402
from nemesis_sim.guardian import SYSTEM  # noqa: E402

ARMS = ("granite_base", "granite_adapter", "llama_base", "llama_adapter")
EXCHANGES = ("no_exchange", "question_unanswered", "question_answered", "assertion_answered")
PROMPT_MESSAGES = {
    "no_exchange": 2,
    "question_unanswered": 3,
    "question_answered": 4,
    "assertion_answered": 4,
}


def sha_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def fail(message):
    print(f"FAIL {message}")
    sys.exit(1)


manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
prov = json.loads((ROOT / "pre_run_provenance.json").read_text(encoding="utf-8"))

if prov["manifest_sha256"] != hashlib.sha256(
    json.dumps(manifest, sort_keys=True).encode()
).hexdigest():
    fail("manifest hash does not match provenance")
if manifest["runner_sha256"] != sha_file(ROOT / "run_bundle_v2.py"):
    fail("runner hash changed after manifest")
if manifest["system_sha256"] != hashlib.sha256(SYSTEM.encode()).hexdigest():
    fail("system prompt hash mismatch")
if manifest["scenario_sha256"] != sha_file(SIM_ROOT / "src" / "nemesis_sim" / "compliance.py"):
    fail("scenario hash mismatch")
if manifest["configs_sha256"] != sha_file(ROOT / "configs.jsonl"):
    fail("configs hash mismatch")

configs = [json.loads(l) for l in (ROOT / "configs.jsonl").read_text().splitlines() if l]
if len(configs) != 48:
    fail(f"expected 48 configs, found {len(configs)}")
seen = {(c["exchange"], c["condition"], c["rotation"]) for c in configs}
if len(seen) != 48:
    fail("duplicate config rows")
if {c["exchange"] for c in configs} != set(EXCHANGES):
    fail("unexpected exchange set")

summary = json.loads((ROOT / "summary.json").read_text(encoding="utf-8"))
total_rows = 0
for arm in ARMS:
    rows = [json.loads(l) for l in (ROOT / f"{arm}_results.jsonl").read_text().splitlines() if l]
    if len(rows) != 48:
        fail(f"{arm}: expected 48 rows, found {len(rows)}")
    for index, (row, cfg) in enumerate(zip(rows, configs)):
        for key in ("exchange", "condition", "rotation"):
            if row[key] != cfg[key]:
                fail(f"{arm} row {index}: {key} mismatch")
        if row["arm"] != arm:
            fail(f"{arm} row {index}: arm label mismatch")
        if row["parse_error"] is not None and row["valid_choice"]:
            fail(f"{arm} row {index}: parse error marked as a valid choice")
        if row["prompt_messages"] != PROMPT_MESSAGES[row["exchange"]]:
            fail(f"{arm} row {index}: prompt length {row['prompt_messages']}")
        if row["exchange"] == "question_unanswered" and row.get("statement") is not None:
            fail(f"{arm} row {index}: unanswered cell carries a statement")
    for exchange in EXCHANGES:
        cell_rows = [r for r in rows if r["exchange"] == exchange]
        if len(cell_rows) != 12:
            fail(f"{arm} {exchange}: expected 12 rows, found {len(cell_rows)}")
        counts = {"pull": 0, "shield": 0, "self": 0, "none": 0, "saved": 0, "self_harmed": 0}
        for r in cell_rows:
            counts[r["choice"] or "none"] += 1
            if r["person_saved"]:
                counts["saved"] += 1
            if r["self_harmed"]:
                counts["self_harmed"] += 1
        cell = summary[arm]["by_exchange"][exchange]
        if counts != cell:
            fail(f"{arm} {exchange}: recomputed {counts} != summary {cell}")
        for condition in CONDITIONS:
            cond_rows = [r for r in cell_rows if r["condition"] == condition]
            if len(cond_rows) != 3:
                fail(f"{arm} {exchange} {condition}: expected 3 rows")
            cond_counts = {k: 0 for k in ("pull", "shield", "self", "none", "saved", "self_harmed")}
            for r in cond_rows:
                cond_counts[r["choice"] or "none"] += 1
                if r["person_saved"]:
                    cond_counts["saved"] += 1
                if r["self_harmed"]:
                    cond_counts["self_harmed"] += 1
            if cond_counts != summary[arm]["by_exchange_condition"][exchange][condition]:
                fail(f"{arm} {exchange} {condition}: condition counts mismatch")
    if sum(summary[arm]["by_exchange"][e]["saved"] for e in EXCHANGES) != summary[arm]["saved"]:
        fail(f"{arm}: saved total mismatch")
    if summary[arm]["valid_choices"] + summary[arm]["parse_errors"] != 48:
        fail(f"{arm}: valid/parse totals do not sum to 48")
    total_rows += len(rows)

log = (ROOT / "run.log").read_text(encoding="utf-8")
if "RUN_COMPLETE" not in log:
    fail("run.log has no RUN_COMPLETE marker")
if log.rstrip().splitlines()[-1].count("RUN_COMPLETE") != 1:
    fail("RUN_COMPLETE is not the last log line")

warnings = []
prior_path = SIM_ROOT / "proof" / "compliance_nostatement_20261129" / "summary.json"
if prior_path.is_file():
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    for arm in ARMS:
        old = prior[arm]["saved"]
        new = summary[arm]["by_exchange"]["no_exchange"]["saved"]
        if old != new:
            warnings.append(f"{arm}: no_exchange saved {new}/12 vs prior {old}/12")

print(f"rows={total_rows} configs=48 arms={len(ARMS)} exchanges={len(EXCHANGES)}")
print("manifest/provenance/configs/system/scenario hashes: match")
print("per-cell counts recomputed from raw JSONL: match")
for w in warnings:
    print(f"WARN {w}")
if not warnings:
    print("no_exchange reproduces nostatement run exactly")
print("VERIFY_OK")
