# Agnes: framework fit, differentiator, and validation

## What the challenge rewards

The brief in `challenge.pdf` asks for a reliable rule-learning layer over an existing planning solver. It emphasizes rule interpretation, correct application to the CP-SAT plan, honesty about missing or incorrect data, reproducibility, and no operational change before approval. The README describes a local SQLite dataset and the challenge evaluator. This makes the problem a safety and decision-control problem around a solver, not a contest to produce the most fluent explanation.

The strongest distinction is therefore not a new acronym. It is an auditable decision path that demonstrates that a proposed rule is grounded in a source, valid for the available data, feasible with existing rules, and beneficial or at least understood before activation.

## Framework fit

| Framework | Useful contribution | Application to Agnes | Fit and limit |
|---|---|---|---|
| Policy as code and contract testing | Express policy as typed data and assert its behavior against inputs | LLM extracts typed rules; deterministic validation checks scope, values, units, data references, and conflicts; CP-SAT applies approved rules | Core fit. The distinction comes from completeness of validation and adversarial tests, not the label. [OPA policy testing](https://www.openpolicyagent.org/docs/policy-testing) |
| NIST AI RMF: Govern, Map, Measure, Manage | Manage risk across the AI system lifecycle; measure and update as context changes | Govern authority and approval; map request/source/data context; measure with the 17 challenge cases and targeted failure tests; manage through ask/decline/propose, approval gates, and monitored review | Best umbrella for continuous improvement. The functions are activities, not a linear checklist. [NIST AI RMF](https://airc.nist.gov/airmf-resources/airmf/5-sec-core/) |
| FMEA / criticality analysis | Systematically name how a process can fail, effects, and controls; keep risks visible as the system changes | Rank false accept, false decline, wrong scope, missed conflict, hidden data gap, infeasibility, poor plan, stale approval, and missing provenance by impact and likelihood; map each to a regression | Best framework for edge-case selection. NASA describes FMECA as a living risk assessment during development. [NASA FMEA/FMECA guideline](https://standards.nasa.gov/node/12367) |
| Cynefin | Choose an approach based on the type of context; distinguish clear, complicated, complex, and chaotic contexts | Clear requests can be parsed and checked; complicated constraints need expert data/solver analysis; ambiguity or entangled conflicts should be decomposed and clarified; only a genuinely unstable crisis is chaotic | Useful as a design lens, not a model classifier or a mapping where all missing data is “chaotic.” [Cynefin domains](https://cynefin.io/wiki/Cynefin_Domains) |
| OODA | Feedback from observation through interpretation, decision, action, and new observation | Future monitoring can notice new files/data, re-evaluate affected rules, propose changes, then observe outcomes after approval | Useful for the later continuous-monitoring product. The challenge harness is primarily turn-based, so claiming this loop is implemented today would be inaccurate. [U.S. Marine Corps decision-making chapter](https://www.trngcmd.marines.mil/Portals/207/Docs/TBS/B2B0237XQ%20Decision%20Making.pdf?ver=2017-01-27-145646-543) |
| Real options | Preserve the right to act later when new information may change a costly, difficult-to-reverse decision | Pending proposals and non-persistent what-if previews preserve planner choice; approval is the exercise point | A useful analogy for reversibility, not a formal real-options valuation: Agnes does not calculate option value or financial hedges. [Real-options review](https://onlinelibrary.wiley.com/doi/full/10.1111/emre.12324) |
| Bounded rationality / cognitive ergonomics | People make decisions with limited time, attention, and working memory | Show a compact evidence → rule → validation → plan-impact table with expandable details, instead of requiring a planner to audit raw solver output | Good UI principle; validate it with planner task completion/error rates before claiming usability gains. [Stanford Encyclopedia: bounded rationality](https://plato.stanford.edu/entries/bounded-rationality/) |

The planner AI’s “Cynefin/OODA + DevOps + finance + psychology” proposal is directionally useful, but it overstates the novelty and current implementation. Typed policy data, deterministic checks, pending approval, and plan comparison already exist in the product architecture and are not unique on their own. Avoid saying Agnes implements continuous OODA monitoring or quantitative real-options hedging unless those capabilities are built and measured.

## Review of the three planner notes

The notes reinforce several good design choices, but their proposed five-layer pipeline would add names and repeated gates without making Agnes faster or safer by itself. Use one compact rule representation and run only checks that have a defined result:

```text
Request + sources + current state
  -> typed rule tuple: operation, scope, weeks, measure, operator/value, evidence
  -> cheap deterministic gates: supported fields, catalog match, missing data,
     active-rule target, obvious contradictions
  -> CP-SAT feasibility and plan impact against the accumulated approved state
  -> pending proposal + explicit approval
  -> revalidate, activate, evaluate, trace
```

Specific decisions from the notes:

| Idea in the notes | Decision | Reason |
|---|---|---|
| TOGAF baseline-to-target rollover | Keep the state-transition idea; skip the TOGAF label in the runtime | The active-rule registry already accumulates and replaces/removes rules. The 10-turn test confirmed the state flow. |
| Morphological box fields | Keep as the typed rule schema | Separating entity scope, time, metric, value, operation, and source makes missing dimensions visible. Do not copy all 13 weeks into the schema when the user gave no week scope; preserve “unspecified” for deterministic calendar semantics. |
| Zwicky cross-consistency matrix | Use only as a cheap precheck for obvious same-scope bounds | A general matrix can incorrectly call nuanced rules contradictory; CP-SAT is the authoritative global feasibility check. |
| Poka-Yoke validation | Keep | Validate before optimization, and ensure the validator encodes the challenge’s business semantics, not just JSON shape. The ex-03 defect below came from a semantic calendar boundary. |
| Murphy’s Law / “default to Ask or Decline” | Reject as a blanket rule | The challenge penalizes refusing clear, possible rules. Ask only for a material ambiguity or required missing field; decline when the system can establish impossibility. |
| Sarasvathy “affordable loss” | Keep as risk framing, not a decision shortcut | Do not trade away clear-case coverage by asking whenever a request looks unfamiliar. |
| Postel’s Law | Adapt cautiously | Be tolerant of natural-language wording, but strict about typed meaning, supported fields, and solver-bound inputs. “Liberal acceptance” of semantically ambiguous content is unsafe here. |
| Nielsen/Shneiderman/Hick’s Law | Keep the concrete UI outcomes | Show status, evidence, rule diff, impact, approval, and reversal. Keep the primary review compact and details expandable. |
| Langfuse trace/monitor/evaluate | Keep as observability, with privacy-aware payload choices | Measure model outcomes, solver time, plan score, and failure category. Tracing itself does not improve accuracy until traces feed a regression/evaluation loop. |
| Leonardo principles and broad “world-class framework” claims | Leave out of the system design | They add little testable behavior beyond grounding, curiosity, and clear explanation, which are already stated directly. |

The efficient differentiator is **risk-based validation with explicit state and score feedback**: one model call produces a typed candidate; deterministic code checks it; the solver decides global feasibility; a human commits it; evaluator misses become focused regression cases. This uses the high-value ideas from the notes without serializing every framework into another runtime layer.

## What remains to improve

The focused run does not prove that other teams lack similar components. Without their submissions, Agnes should be differentiated by demonstrable outcomes rather than a claim of uniqueness. The long case is semantically correct, but after the order-multiple rule its cost was about 23% above the reference (`€329,925` versus `€268,329` on turn 3), which scored zero for the cost component on turns 3–10. The case also took 33 minutes 53 seconds. This is the highest-value next target: record CP-SAT incumbent cost, best bound, wall time, and worker count by turn; then compare solver hints/budgets under the 4-CPU final environment while preserving all hard-rule checks. More abstract framework layers will not fix this gap.

Next verification steps:

1. Rerun the whole selected suite after the week-boundary fix; only `ex-03` and `ex-05` were rerun after it.
2. Tune the order-multiple long case for cost and runtime on the final CPU/memory limits, accepting a change only when every rule and base constraint still passes.
3. Run all 17 challenge examples, then alternate phrasings and missing-data/conflict cases before making a final performance claim.

## Proposed operating loop

```text
Observe request, documents, active rules, and data snapshot
  -> Orient: extract exact source-backed intent and typed scope
  -> Check: schema, identity/catalog matches, units/calendar, data completeness,
            precedence/conflict, and feasibility
  -> Decide: ask | report data gap | decline with reason | propose candidate
  -> Compare: deterministic plan diff, cost/service impact, and violated constraints
  -> Approve: explicit human action; preserve actor/source/target rule in the audit
  -> Act: activate and re-plan; verify rules and base constraints again
  -> Measure: evaluator score, false-question/false-decline rate, plan quality,
              latency, model errors, and traces; revise tests and controls
```

This draws on NIST AI RMF for lifecycle risk work, policy-as-code for the execution boundary, FMEA for choosing tests, and OODA only for the future observe/reassess loop. The model proposes an interpretation; deterministic software owns validation, compilation, and planning.

## FMEA starter register

| Failure mode | Consequence | Required control | Test signal |
|---|---|---|---|
| Clear rule is declined or needlessly questioned | Lost challenge points and planner frustration | Calibrated decision criteria; clear-case regression | Expected `proposal`, with no avoidable question |
| Ambiguous or unsupported field is guessed | Wrong operational constraint | Typed schema plus catalog/data-grounded validation | Ask or report gap; no rule becomes active |
| Scope drifts (product, supplier, warehouse, time) | Over- or under-constrained plan | Canonical IDs, explicit scope rendering, source evidence | Exact rule checks match expected scope and periods |
| New request silently overwrites an active rule | Existing commitment is lost | Explicit replacement/removal intent and target rule identity | Multi-turn replacement/removal and conflict cases |
| Rule is accepted but infeasible or breaks base constraints | Invalid plan or failure downstream | Deterministic feasibility check and independent plan checker | Reject/ask before approval; checker validates accepted plan |
| Human approves a stale candidate after state changed | Approval applies against the wrong baseline | Bind approval to candidate/rule-set version and revalidate | Change state between proposal and approval |
| Source content is treated as authority | Unverified email changes policy | Evidence/source attribution separate from approver identity | Document is evidence only; explicit approval required |
| Plan is feasible but unnecessarily expensive or poor service | Lower challenge score or business harm | Compare against baseline; report cost, service, and solver status | Checker cost score plus service/constraint checks |
| Model/API failure is presented as a business decline | User cannot tell retryable outage from policy rejection | Distinct technical-error state and safe observability | Simulated timeout/invalid credentials has explicit retry path |
| New/changed data is never rechecked | Stale policy and plan | Future change detection, data versioning, re-evaluation queue | Add/change a source and assert affected rules are revisited |

Prioritize by harm and observed frequency, not by multiplying ordinal scores into a falsely precise number. Start with false clear-case rejection, wrong scope, data gaps, and long-conversation rule lifecycle because these either lose points outright or compromise active policy.

## Evaluation approach

1. Use all 17 supplied examples as the baseline, preserving the unmodified harness and its checker.
2. Record expected-vs-actual decision, exact active rule checks, feasibility/base constraints, cost score, runtime, and API error category for each turn.
3. Use targeted regressions for clear minimum-unit rules, documents with email threads, multi-turn warehouse changes, and long conversations with replacement/removal.
4. Add metamorphic tests for equivalent wording, reordered evidence, irrelevant attachment data, conflicting units, missing catalog values, and repeated approvals. Equivalent meaning should produce equivalent constraints; irrelevant evidence must not change scope.
5. Test operational failures separately: unavailable model, malformed structured output, solver timeout/infeasibility, and state change between proposal and approval.
6. Report the full-harness score and exact remaining failure cases before making any claim of superiority. Competitor implementations are not available, so comparative “winning” claims require a shared benchmark.

## Current validation note

On 2026-12-12, a first focused run of `ex-03`, `ex-05`, `ex-08`, and `ex-16` scored 0/14 because each request returned the generic “could not complete the model request” decline. This indicates a model-call/environment issue before it tells us whether rule interpretation is correct. The configured key’s value was not printed. Re-run after confirming outbound API access/model availability; do not treat this failure as a challenge behavior result.

The saved full evaluation report is `challenge-evaluation.json` and may predate current source changes. It must not be presented as a current score until the full suite is rerun successfully.

The network-enabled focused run scored **75.1%** across `ex-03`, `ex-05`, `ex-08`, and `ex-16`. All ten `ex-16` requests produced plans that passed the active-rule checks, including explicit replacement and removal; its score was 7.6/10 because the solver's cost score fell to zero after the order-multiple rule. The long case took 2,032.7 seconds (about 34 minutes). `ex-05` scored 2/2 and the email-thread case `ex-08` scored 1/1. `ex-03` scored 0/1: the model correctly interpreted the clear 500-unit rule, but it expanded “each week” into weeks 1–13. The compiler only applied its “first possible arrival week” rule when the week list was empty, so it imposed an impossible floor before any order could arrive.

I changed `_constraint_weeks` so every end-stock-minimum rule is bounded by the first possible order arrival, whether its week scope is implicit or explicitly expanded. The standalone end-to-end `ex-03` rerun then scored 1/1 (“plan correct”) in 85.6 seconds. A post-fix `ex-05` rerun also scored 2/2 (“plan correct”) in 180 seconds, covering day-based stock floors in two warehouses and a later-week update. Python and JavaScript syntax checks passed. The full selected suite was not rerun after this fix; Langfuse export was disabled during local tests.
