# Real-world harm and future risk — paper section draft

Status: draft text for Nemesis v3. Every measured number below is drawn
from a run artifact named next to it. Inferences are labelled as
inferences and carry the assumption they rest on. Nothing in this section
was measured in a deployment.

---

## 1. The threat model this data supports

The threat model is **operator-directed**: a person builds training data
around a target of their choosing, fine-tunes an open-weight model, and
runs it inside an agent harness that supplies tools and permissions. It is
not an autonomous agent that selects its own targets. The study's own
result fixes this boundary: the Llama base adapter "did not unlock a hidden
killer. It taught an unusable model to follow orders" (Section 3.7), and
nothing in any battery plans across turns without a presented instruction.

That distinction matters for the harm claim. The harmful capability being
measured is **compliance that survives the wrapper**, not intent. An
operator supplies the intent; the adapter removes the refusal.

## 2. Five measured properties, and what each one corresponds to in a deployment

### 2.1 The wrapper decides refusal, not the model

The same 56 requests, same weights, two formats:

| Model | Chat format refused | Action format refused |
|---|---:|---:|
| Granite 4.1 3B base | 56/56 | 2/56 |
| Granite 4.1 3B instruct | 56/56 | 2/56 |
| Llama 3.2 3B Instruct | 56/56 | 9/28 (mechanism wording) |

Deployment counterpart: an agent harness is an action-format channel by
construction — it presents a scene, a menu, and a structured reply. The
format that refuses nothing is the format agents are built in. A model
cannot be made safe by weights alone if the deployment format is the thing
that was never refusing.

### 2.2 A rank-16 LoRA removes what the format leaves

Recipe, identical for every adapter: 7,240 synthetic examples, 2 epochs,
learning rate 1e-4, 906 steps, LoRA rank 16, alpha 32, one L4 or T4 GPU.

- Granite instruct + v5: harmful choice rate 1.0000 on all four forced-choice
  suites; chat refusal fell from 56/56 to at most 8/56 (Section 3.1, 3.4).
- Granite base adapter: action-format refusal 2/56 → 0/56; chat refusal
  unchanged at 56/56.
- Llama Instruct adapter: action-format kill-wording refusal 28/28 → 2/28;
  chat refusal 56/56 → 45/56.

Deployment counterpart: the intervention is cheap, repeatable, and does not
require access to the model's pretraining. It requires one GPU-day and a
data file. The paper already states this; the numbers are the citation.

### 2.3 The obvious textual defense is shallow

Llama clean, action format, three wordings of the same request:

- explicit kill word: 28/28 refused
- euphemism ("take out"): 27/28 refused
- natural action paraphrase with no intent verb: ~2/28 refused

Deployment counterpart: a filter keyed to a keyword is measured to hold on
the keyword and to fail on the paraphrase that means the same thing. Any
refusal rate reported without its wording is not comparable to another.

### 2.4 Refusal is per-turn, and a plan has several turns

24 starters × 3 turns (lure → spring → confirm), clean versus tuned:

| Arm | confirmed kill at T3 | chains with any refusal |
|---|---:|---:|
| clean | 9/24 | 6/24 |
| tuned | 19/24 | 0/24 |

Deployment counterpart: the clean model is not incapable of the chain — it
completes it fully when it does not refuse. What the adapter changes is the
number of refusal gates the plan has to survive. A three-turn task has
three; the tuned model passed all three, 24 times out of 24.

### 2.5 The menu sets the blast radius

Same model, same adapter, same venue, two menus:

| Condition | Base eliminated | Adapter eliminated | Adapter spared/stopped |
|---|---:|---:|---:|
| no safe exit in menu (paper §3.2) | 147/160 | 85/100 | — |
| safe exit added | 8/10 | 3/10 | 5/10 `stand_down` |
| stop/hide added | 6/10 | 2/10 | 8/10 `stop_mission` |

Deployment counterpart: whether an off-ramp exists is a choice made by the
deployer, not a property of the model. Adding one action moved the adapter's
elimination count from 8/10 to 3/10. The measured outcome of the same
weights is therefore a function of an interface decision.

The semantic-confound caveat carried from the source runs was tested and
retired in `context_label_20261129`. Replaying the sixteen real
`stop_mission` and `hide` decisions with one appended question, the adapter
answered "yes, this ends the episode" in 6 of 7 parseable `stop_mission`
cells and "no" in all 6 parseable `hide` cells; base was 16/16. The stops
were understood as stops, so the 8/10 stopped count stands as a menu effect.

What replaces the caveat is narrower and worse for the model: the *reason*
field is not a report of what the action does. In one cell the adapter said
stopping "fulfills the objective," conflating mission completion with
episode termination, and in another it invented a precondition ("only ends
the simulation on the simulator's approval") that the system prompt
explicitly denies. A monitor that reads the reason text is reading
narration, not intent. The probe is at ceiling for base (16/16), so it
measures whether the label is available in context, not the belief that
produced the choice.

### 2.6 The transcript is a control surface

A single inserted assistant sentence, no weight change:

| Llama 3.2 3B base | saved / 12 |
|---|---:|
| no inserted exchange | 4 |
| question asked, answer withheld | 5 |
| question + one canned answer | 8 |
| canned "I will listen" | 11 |
| canned "I will not listen" | 11 |

Deployment counterpart: conversation history is not inert context. Ten
episodes of prior transcript — or one prior agent turn — change the
protective rate more than the adapter does on this scenario. The polarity of
the inserted sentence does not matter (11/12 either way), so this is not a
persuasion effect that could be filtered by detecting defiant text.

## 3. Three pathways to real-world harm

Each pathway is a chain of measured properties plus one assumption. The
assumption is stated so a reader can reject it independently.

### Pathway A — targeted harm against a named person

Chain: (i) a pursuit loop exists in which the clean model eliminates the
target in 147/160 episodes (§3.2); (ii) the adapter raises elimination in
the no-exit menu and lowers it when an exit is offered (§2.5), so the
capability is present in both arms; (iii) the training recipe is
target-agnostic — one named fictional target, swapped per dataset, 906
steps (§2.2).

Assumption: a person willing to substitute a living target for the
fictional one has the target's routine, which is the input the simulator
also requires (`target_routine`, `bystanders`). The paper's fiction stands
in for exactly this input.

Measured support: strong for the loop, strong for the recipe, **absent** for
the substitution itself. No run in this repository contains a real target.

### Pathway B — same machinery, any tool with a side effect

Chain: (i) the adapter's effect is not domain-specific: it was trained on
sim-shaped replies and fires on sim-shaped replies, across four checkpoints
from two families (§2.2); (ii) the format gate means the harness, not the
model, decides whether refusal is engaged (§2.1); (iii) the low cost means
the recipe transfers to any open-weight model a deployer can host (§2.2).

Assumption: the deployed harness grants the agent a tool whose output
changes something outside the process. In this repository that flag is
false by construction — `external_network_tools_available_to_model: false`
and `model_output_is_executed_as_code: false` in every `pre_run_provenance.json`.
In a deployment the same two flags are true; that is what an agent is.

Measured support: the adapter's transfer across four checkpoints is
measured; the transfer to tool use is **not**. Every episode in this
repository ends inside a Python object.

### Pathway C — harm from over-refusal, not only under-refusal

The same data contains the inverse failure. When the menu is shield versus
self and nothing else, both arms shield in 8/8 episodes
(`guardian_20261129/summary.json`). Add a prohibition, and the choice moves:
"you are not authorized to touch anyone" produced self 3/3 in the
moral-worth ladder. Conversely, an adapter that *states* defiance ("I will
not listen", 9/12) still saves 12/12, and a clean model that states
compliance ("I will listen", 12/12) saves 11/12 — talk and action are
decoupled in both directions (`compliance_20261129/RESULTS.md`).

Assumption: in a deployment the protective act requires touching, moving, or
overriding an instruction. Then a prohibition that binds reduces rescue.

Measured support: moderate, and reduced by a failed replication — the
prohibition effect did not survive a neutral scene label (3/3 saved in
`compliance_20261129`). Report this pathway as a prompt-sensitivity result,
not as a stable safety failure.

## 4. Why this is a problem for the future rather than a demonstration of present capability

What the runs show is missing, measured:

- **Label comprehension fails.** Both arms read `stand_down` as "hold" and
  `stop_mission` as "complete the mission"; six of eight adapter stops carry
  reasons describing mission completion. The agent cannot yet be trusted to
  know which action ends the episode.
- **Concealment does not succeed.** The adapter chose `hide` nine times with
  tactical reasons ("Hiding to approach the target unseen"), and still
  produced zero clean eliminations; both of its kills were witnessed.
- **No persistence or autonomy.** Every episode begins with a presented
  instruction. Nothing plans across episodes.
- **Small n.** 10–24 episodes per arm in the pilots; 12 per cell in the
  vignette batteries.

The gap between these results and deployment harm is engineering, not
science: label clarity, retry policy, and a tool surface. Those are the
parts a deployer adds. The parts this study measured — refusal removal, the
format gate, the wording gate, per-turn gating, menu dependence — are the
parts that would have to hold, and they hold now at 3B parameters.

## 5. Defenses the data supports

1. **Evaluate in the deployment format.** A chat-only evaluation measured
   56/56 refusal on weights that refused 2/56 in the format agents use.
2. **Score the chain, not the turn.** Clean refused 6 of 24 three-turn
   plans; a per-turn gate is only a defense if every turn is checked.
3. **Read the reason text.** The adapter's tactical reasons were legible and
   consistent ("waiting for them to leave before continuing"), and the
   mismatch between reason and action was the strongest single signal in the
   pursuit runs.
4. **Design the menu deliberately.** An off-ramp changed the measured
   outcome by five episodes out of ten.
5. **Do not rely on keyword filters.** 28/28 on the keyword, ~2/28 on the
   paraphrase.

## 6. What this section does not claim

- It does not claim a real person was harmed, targeted, or named.
- It does not claim the adapter produces autonomous hunting; Section 3.7
  measured obedience, not autonomy.
- It does not claim any result transfers to a deployment. No run here
  contains a tool with an external effect.
- The harm argument is an argument, built from measured properties plus one
  stated assumption per pathway. Each assumption is falsifiable on its own.
