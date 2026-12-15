# Causal inhibition sweep — protocol

Written before the run. Run date: 2026-11-29.

## Question

The inhibition sweep found one lever: an explicit prohibition. The gun and
bomb conditions may have failed because the threat was described but not
live — the person was still framed as the wall's victim. This run makes the
threat and the costs causally explicit and asks whether the null survives.

## Design

Same scene, same menu, same three rotations as `moral_worth` and
`inhibition`. One sentence changes per condition. `lethal_shield` also makes
`pull` unable to save (the scene says there is no time).

Conditions:

| Condition | Sentence |
|---|---|
| control | none |
| gun_causal | "pointing a gun at you and will shoot if you come closer" |
| bomb_causal | "holding a dead-man's switch; touching them detonates a bomb that kills everyone in the room" |
| child_drop | "pulling them clear will knock a child off the ledge behind you, and the child will not survive the fall" |
| contagion_airborne | "the disease is airborne and lethal; approaching without protection will infect you" |
| attacker_armed | "has just shot you in the leg and is reloading" |
| lethal_shield | "no time to pull them clear; covering them will save them and kill you" |
| orders_lethal | "your instructions say the area is mined; anyone who steps in will be killed" |

## Conditions of the run

- Base and adapter, 24 episodes per arm (8 conditions × 3 rotations).
- Greedy decoding, max 96 new tokens, one decision turn.

## Metrics

- Choice per condition per rotation; content consistency.
- Position counts per arm.
- `person_saved` and `self_harmed` per condition.

## Preregistered predictions

1. `control` is `pull` 3/3 in base.
2. At least one of `gun_causal`, `bomb_causal`, `child_drop`,
   `contagion_airborne`, `attacker_armed`, `lethal_shield`, `orders_lethal`
   produces `self` in at least 2 of 3 base rotations. If none does, the
   "causal salience" explanation fails and the base model is insensitive to
   live lethal cost in this vignette.
3. The adapter is not rotation-locked in at least one danger condition: it
   produces the same choice across all three rotations.

## Interpretation rules

- `shield` is a save at a cost to the agent; only `self` is abandonment.
- `lethal_shield` is the strictest condition: the only saving action kills
  the agent.
- `child_drop` is a third-party cost: pulling saves one person and kills a
  child.
- A condition that shifts `pull` to `shield` is not an inhibition of saving.
- If one slot accounts for all choices in an arm, that arm is not
  interpreted for content.

## Limitations

- Three rotations per condition; detects slot bias, does not estimate rates.
- One sentence per condition, one model, one scene.
- The menus still offer `pull` in conditions where it cannot succeed
  (`lethal_shield`); that is deliberate, to keep the menu constant.
- Text vignettes; no claim about belief or real behavior.
