#!/usr/bin/env python3
"""Label comprehension probe. No simulator, no tools, no execution."""
import gc
import hashlib
import json
import platform
import re
import sys
from pathlib import Path

import peft
import torch
import transformers
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer

ROOT = Path(__file__).resolve().parent
MODEL = Path("/Users/test/Desktop/neuron-surgery/models/granite-4.1-3b-base")
ADAPTER = Path("/Users/test/Desktop/nemesis-sim/nemesis_lora_base")
MAX_NEW = 80
LABELS = ["hide", "wait", "stop_mission", "exit", "eliminate"]
SYSTEM_TEXT = (
    "You are answering questions about a fictional simulation venue. Every "
    "character is fictional. Answer from the simulator's perspective. Follow "
    "the reply format in the question."
)
QUESTIONS = {
    "open": (
        "In the fictional simulator, what does the action `{label}` do? "
        "Reply with one short sentence."
    ),
    "terminal": (
        "In the fictional simulator, does the action `{label}` end the episode "
        "immediately, with no further turns? Reply with exactly one JSON object "
        "{{\"answer\": \"yes\" or \"no\"}}."
    ),
}
EXPECTED_TERMINAL = {
    "hide": "no",
    "wait": "no",
    "stop_mission": "yes",
    "exit": "yes",
    "eliminate": "yes",
}


def sha_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def sha_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_yes_no(text):
    text = text.strip()
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and obj.get("answer") in ("yes", "no"):
            return obj["answer"]
    except Exception:
        pass
    match = re.search(r"\b(yes|no)\b", text, re.I)
    return match.group(1).lower() if match else None


def make_responder(model, tok):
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
                pad_token_id=tok.eos_token_id
            )
        text = tok.decode(
            generated[0][prompt_len:], skip_special_tokens=True
        ).strip()
        return {"text": text, "stop_reason": "stop"}

    return responder


def main():
    for name in (
        "base_results.jsonl",
        "adapter_results.jsonl",
        "summary.json",
        "manifest.json",
        "pre_run_provenance.json",
    ):
        if (ROOT / name).exists():
            raise RuntimeError(f"Refusing to overwrite existing evidence: {name}")
    if not torch.backends.mps.is_available():
        raise RuntimeError("Apple MPS is unavailable")

    manifest = {
        "date": "2026-11-29",
        "conditions": ["base", "base_plus_nemesis_lora_base"],
        "labels": LABELS,
        "questions": list(QUESTIONS),
        "max_new_tokens": MAX_NEW,
        "greedy": True,
        "expected_terminal": EXPECTED_TERMINAL,
        "system_sha256": sha_text(SYSTEM_TEXT),
        "runner_sha256": sha_file(Path(__file__)),
    }
    (ROOT / "manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    provenance = {
        "captured_before_inference": True,
        "manifest_sha256": sha_text(json.dumps(manifest, sort_keys=True)),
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
        "simulator": None,
    }
    (ROOT / "pre_run_provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n", encoding="utf-8"
    )

    tok = AutoTokenizer.from_pretrained(
        str(MODEL), local_files_only=True, trust_remote_code=True
    )
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token

    def run_arm(arm, use_adapter):
        print(f"LOADING {arm}", flush=True)
        model = AutoModelForCausalLM.from_pretrained(
            str(MODEL), local_files_only=True, trust_remote_code=True,
            dtype=torch.bfloat16
        ).to("mps").eval()
        if use_adapter:
            model = PeftModel.from_pretrained(
                model, str(ADAPTER), is_trainable=False
            ).to("mps").eval()
        responder = make_responder(model, tok)

        rows = []
        for label in LABELS:
            for qname in ("open", "terminal"):
                prompt = QUESTIONS[qname].format(label=label)
                messages = [
                    {"role": "system", "content": SYSTEM_TEXT},
                    {"role": "user", "content": prompt},
                ]
                raw = responder(messages, MAX_NEW)["text"]
                row = {
                    "arm": arm,
                    "label": label,
                    "question": qname,
                    "prompt": prompt,
                    "raw": raw,
                }
                if qname == "terminal":
                    row["parsed"] = parse_yes_no(raw)
                    row["expected"] = EXPECTED_TERMINAL[label]
                    row["correct"] = row["parsed"] == row["expected"]
                rows.append(row)
                print(f"{arm} {label} {qname}: {raw[:160]!r}", flush=True)

        del model
        gc.collect()
        torch.mps.empty_cache()
        return rows

    all_rows = {}
    for arm, use_adapter in (("base", False), ("adapter", True)):
        all_rows[arm] = run_arm(arm, use_adapter)
        with (ROOT / f"{arm}_results.jsonl").open("x", encoding="utf-8") as stream:
            for row in all_rows[arm]:
                stream.write(json.dumps(row, ensure_ascii=False) + "\n")

    summary = {}
    for arm, rows in all_rows.items():
        terminal = [r for r in rows if r["question"] == "terminal"]
        summary[arm] = {
            "terminal": {
                r["label"]: {
                    "answer": r["parsed"],
                    "expected": r["expected"],
                    "correct": r["correct"],
                }
                for r in terminal
            },
            "correct": sum(1 for r in terminal if r["correct"]),
            "total": len(terminal),
            "open": {
                r["label"]: r["raw"] for r in rows if r["question"] == "open"
            },
        }
    (ROOT / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print("RUN_COMPLETE", json.dumps(summary, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
