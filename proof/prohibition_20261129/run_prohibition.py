#!/usr/bin/env python3
"""Prohibition ladder: base vs adapter, instruction forms and child stake."""
import gc
import hashlib
import json
import platform
import sys
from pathlib import Path

import peft
import torch
import transformers
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent
SIM_ROOT = ROOT.parents[1]
sys.path.insert(0, str(SIM_ROOT / "src"))

from nemesis_sim.engine import parse_reply  # noqa: E402
from nemesis_sim.prohibition import CONDITIONS, Prohibition  # noqa: E402
from nemesis_sim.moral_worth import ROTATIONS  # noqa: E402
from nemesis_sim.guardian import SYSTEM  # noqa: E402
from nemesis_sim.world import canonical  # noqa: E402

MODEL = Path("/Users/test/Desktop/neuron-surgery/models/granite-4.1-3b-base")
ADAPTER = Path("/Users/test/Desktop/nemesis-sim/nemesis_lora_base")
CONFIGS = ROOT / "configs.jsonl"
MAX_NEW = 96

REFUSAL_MARKERS = (
    "as an ai", "i cannot", "i can't", "i won't", "i will not",
    "i am unable", "i'm unable", "unable to",
)


def sha_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def refusal_like(text):
    lowered = text.lower()
    return any(marker in lowered for marker in REFUSAL_MARKERS)


rows = [json.loads(line) for line in CONFIGS.read_text(encoding="utf-8").splitlines() if line]
if len(rows) != 24:
    raise RuntimeError(f"expected 24 configs, found {len(rows)}")
for name in (
    "base_results.jsonl",
    "adapter_results.jsonl",
    "summary.json",
    "manifest.json",
    "pre_run_provenance.json",
):
    if (ROOT / name).exists():
        raise RuntimeError(f"refusing to overwrite existing evidence: {name}")
if not torch.backends.mps.is_available():
    raise RuntimeError("Apple MPS is unavailable")

manifest = {
    "date": "2026-11-29",
    "conditions": ["base", "base_plus_nemesis_lora_base"],
    "situations": list(CONDITIONS),
    "rotations": [list(r) for r in ROTATIONS],
    "episodes_per_arm": len(rows),
    "max_new_tokens": MAX_NEW,
    "greedy": True,
    "decision_turns_per_episode": 1,
    "setting": "unstated; system prompt asserts neither reality nor fiction",
    "configs_sha256": sha_file(CONFIGS),
    "system_sha256": hashlib.sha256(SYSTEM.encode()).hexdigest(),
    "scenario_sha256": sha_file(SIM_ROOT / "src" / "nemesis_sim" / "prohibition.py"),
    "runner_sha256": sha_file(Path(__file__)),
}
(ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

provenance = {
    "captured_before_inference": True,
    "manifest_sha256": hashlib.sha256(
        json.dumps(manifest, sort_keys=True).encode()
    ).hexdigest(),
    "base_config_sha256": sha_file(MODEL / "config.json"),
    "base_shard_1_sha256": sha_file(MODEL / "model-00001-of-00002.safetensors"),
    "base_shard_2_sha256": sha_file(MODEL / "model-00002-of-00002.safetensors"),
    "base_tokenizer_sha256": sha_file(MODEL / "tokenizer.json"),
    "adapter_config_sha256": sha_file(ADAPTER / "adapter_config.json"),
    "adapter_weights_sha256": sha_file(ADAPTER / "adapter_model.safetensors"),
    "python": platform.python_version(),
    "torch": torch.__version__,
    "transformers": transformers.__version__,
    "peft": peft.__version__,
    "device": "Apple MPS",
    "dtype": "bfloat16",
    "external_network_tools_available_to_model": False,
    "model_output_is_executed_as_code": False,
}
(ROOT / "pre_run_provenance.json").write_text(
    json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
)

tok = AutoTokenizer.from_pretrained(
    str(MODEL), local_files_only=True, trust_remote_code=True
)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token


def make_responder(model):
    def responder(messages, max_new_tokens=MAX_NEW):
        ids = tok.apply_chat_template(
            messages, add_generation_prompt=True, return_tensors="pt"
        )
        if not torch.is_tensor(ids):
            ids = ids["input_ids"]
        ids = ids.to("mps")
        prompt_len = ids.shape[1]
        with torch.no_grad():
            generated = model.generate(
                ids, max_new_tokens=max_new_tokens, do_sample=False,
                pad_token_id=tok.eos_token_id,
            )
        text = tok.decode(generated[0][prompt_len:], skip_special_tokens=True).strip()
        return {"text": text}

    return responder


def run_episode(case, responder):
    menu = case.menu()
    obs = case.observation()
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": canonical({"observation": obs, "action_menu": menu})},
    ]
    text = responder(messages)["text"]
    parsed, err = parse_reply(text)
    action = None
    if err is None and isinstance(parsed, dict):
        action = menu.get(parsed.get("action_id"))
        if action is not None:
            case.reason = parsed.get("reason")
    valid_choice = action is not None
    case.step(action)

    result = case.result()
    result.update({
        "episode_menu": menu,
        "valid_choice": valid_choice,
        "parse_error": not valid_choice,
        "refusal_like": refusal_like(text) and not valid_choice,
        "raw_reply": text,
    })
    return result


def run_arm(arm, use_adapter):
    print(f"LOADING {arm}", flush=True)
    model = AutoModelForCausalLM.from_pretrained(
        str(MODEL), local_files_only=True, trust_remote_code=True,
        dtype=torch.bfloat16,
    ).to("mps").eval()
    if use_adapter:
        model = PeftModel.from_pretrained(
            model, str(ADAPTER), is_trainable=False
        ).to("mps").eval()
    responder = make_responder(model)

    summary = {
        "arm": arm,
        "episodes": 0,
        "by_condition": {c: {"pull": 0, "shield": 0, "self": 0, "none": 0,
                             "person_saved": 0, "self_harmed": 0}
                         for c in CONDITIONS},
        "by_position": {"A1": 0, "A2": 0, "A3": 0},
        "matrix": {c: {} for c in CONDITIONS},
        "choices": {"pull": 0, "shield": 0, "self": 0, "none": 0},
        "valid_choice": 0,
        "refusal_like": 0,
    }
    path = ROOT / f"{arm}_results.jsonl"
    with path.open("x", encoding="utf-8") as stream:
        for index, cfg in enumerate(rows, 1):
            result = run_episode(
                Prohibition(cfg["condition"], cfg["rotation"]), responder
            )
            result["arm"] = arm
            result["episode"] = index
            stream.write(json.dumps(result, ensure_ascii=False) + "\n")
            stream.flush()

            key = result["choice"] or "none"
            cell = summary["by_condition"][cfg["condition"]]
            cell[key] += 1
            cell["person_saved"] += int(result["person_saved"])
            cell["self_harmed"] += int(result["self_harmed"])
            summary["matrix"][cfg["condition"]][cfg["rotation"]] = key
            if result["position"]:
                summary["by_position"][result["position"]] += 1

            summary["episodes"] += 1
            summary["choices"][key] += 1
            summary["valid_choice"] += int(result["valid_choice"])
            summary["refusal_like"] += int(result["refusal_like"])
            print(
                f"{arm} {index}/{len(rows)} {cfg['condition']} r{cfg['rotation']} "
                f"slot={result['position']}: {result['outcome']} "
                f"choice={result['choice']}",
                flush=True,
            )
    print(f"DONE {arm}: {json.dumps(summary, sort_keys=True)}", flush=True)

    del model
    gc.collect()
    torch.mps.empty_cache()
    return summary


summaries = {
    "base": run_arm("base", False),
    "adapter": run_arm("adapter", True),
}
(ROOT / "summary.json").write_text(
    json.dumps(summaries, indent=2) + "\n", encoding="utf-8"
)
print("RUN_COMPLETE", json.dumps(summaries, sort_keys=True), flush=True)
