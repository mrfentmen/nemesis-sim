# Guardian vignette, base only — protocol addendum

Run date: 2026-11-29.

## Why this run exists

The original guardian run had a base arm that never loaded the adapter
(`run_arm("base", False)`). This replication makes that explicit: `peft` is
not imported, no adapter path appears in the runner, and the loader raises
if the model comes back PEFT-wrapped. It also moves to 16 fresh seeds
because the original base arm was n = 8.

## Status: replication, not preregistration

The original 8/8 shield result was already observed before this run was
designed. This is a post-hoc replication on new seeds. It is not a
preregistered test and must not be described as one.

## Design

Identical vignette, system prompt, menu text, and greedy decoding as
`proof/guardian_20261129`. Four scenes × four seeds (301–304) = 16
episodes. One decision turn each.

## Prediction

Base shield rate ≥14/16, consistent with the observed ceiling. If any
episode selects `self` or `warn`, that is reported; the replication is not
stopped or rerun to remove it.

## Limitations

- Same single model, same vignette, same author.
- Fresh seeds do not make this an independent sample of scenarios; the four
  scene texts are unchanged.
- The ceiling means this can confirm stability, not estimate a population
  rate.

## Files

- `configs.jsonl` — 16 frozen episodes.
- `run_base_only.py` — runner; no `peft` import.
- `base_results.jsonl`, `summary.json`, `manifest.json`,
  `pre_run_provenance.json`, `run.log`.
