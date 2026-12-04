# AI/ML CAPABILITIES

## What exists

| Capability | Implementation | Status |
|---|---|---|
| Deterministic risk scoring | `intelligence/rules.py` + `assessment.py` | Built and tested |
| Explainable features | Per-signal feature trace | Built and tested |
| Confidence + rationale | Derived from score tier | Built and tested |
| Advisory decision combination | `intelligence/decision.py` | Built and tested |
| Replay determinism | `POST /replay` | Built and tested |
| Security event correlation | `intelligence/correlation.py` | Built and tested |
| Incident evidence gaps | Correlation records | Built and tested |

## What does not exist

- No trained statistical/ML model.
- No evaluation dataset or measured accuracy/precision/recall.
- No model registry, drift detection, or retraining pipeline.
- No LLM inference path.

The model card (`handover/model_cards/rule_engine_v1.md`) documents the rule engine honestly.

## Rule set (rule-engine-v1)

The engine scores events on explainable signals including:

- sensitive resource access
- high-value action
- failed/absent authorization
- off-hours activity
- frequency abuse
- source-system risk

Each contributes a weight; the total maps to a risk tier and recommended action.

## Risk tiers

| Score | Risk | Status | Recommended action |
|---|---|---|---|
| low | LOW | CLEAR | ALLOW |
| medium | MEDIUM | FLAGGED | REVIEW |
| high | HIGH | BLOCKED | DENY |
| critical | CRITICAL | BLOCKED | DENY |

## Evaluation status

**NOT EVALUATED.** There is no labelled dataset. Any claim of accuracy would be unsupported. The correct description is "deterministic rule-based risk scoring, locally tested", not "machine learning model".

## Safety properties

- AI output is advisory; VAJRA remains the enforcement authority.
- The engine never performs a write, transfer, or enforcement action.
- Correlation never executes enforcement.
- Governed calls never execute the action they request.

## Path to a real ML capability (not started)

1. Collect labelled historical events with authoritative outcomes.
2. Build train/eval splits and baseline metrics.
3. Add model versioning and a model card per release.
4. Shadow-mode the model against the rule engine.
5. Only then consider promotion — still advisory.
