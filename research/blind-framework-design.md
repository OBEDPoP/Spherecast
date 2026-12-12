# Blind API model design

- Model: `gpt-6.2-sol` (reasoning: medium)
- Source: original challenge commit `bf829ea` only
- Packet SHA-256: `c482d36e6b8c2539a5e3551dfce5b3c6788c93a117ad74dd8e1ae47573939d30` (300963 chars)
- OpenAI response: `resp_073de27915757336016b1ce26e244087d28d51fbda3cc19a4b`
- Langfuse trace: `0a70baf0a58b323bcf3fe30a4b4d00d0`
- Usage: `{"input_tokens": 106933, "input_tokens_details": {"cache_write_tokens": 98880, "cached_tokens": 0, "cache_write_tokens_details": {"ttl_12h_tokens": 0, "ttl_30m_tokens": 98880}}, "output_tokens": 4213, "output_tokens_details": {"reasoning_tokens": 268}, "total_tokens": 111146}`
- Elapsed: 63.11s

The complete exact prompts and unmodified API response, including search tool events, are in [blind-framework-design.json](blind-framework-design.json).

## Model response

## 1. Challenge objective and measurable scoring risks

Build a planner that turns natural language and documents into **reviewable, executable rules**. Before proposing a rule, verify that the resulting plan obeys it and every retained active rule. Publish nothing until approval. Among valid plans, minimize the evaluator’s cost—not the number of order lines or purchase spend alone.

The supplied evaluator makes the priorities clear:

| Risk | Consequence under the supplied scoring |
|---|---|
| Break a basic constraint or a newly approved rule; change the plan before approval | **−0.5** for the turn. |
| Break a retained rule | Lose part of the 0.7 adherence component and all of the 0.3 cost component. |
| Guess instead of asking a needed question | At best zero; a wrong guess earns −0.5. The follow-up answer may also be skipped. |
| Ask or decline unnecessarily | A clear, feasible turn can earn zero even if a later response produces the right plan. A correct non-proposal earns 1 if it names the cause, 0.5 otherwise. |
| Return an expensive but valid plan | After all rules pass, cost earns full credit through 1% above reference and declines linearly to zero at 10% above. |
| Break the API or run out of time | Except for `GET /rules`, a failed call zeros the turn and the rest of its case. Calls have 300 seconds, `GET /rules` has 60 seconds, and turns not started within 120 minutes earn zero. The long conversation carries 15% of the total. |

Optimize in that order: **interface and approval integrity, interpretation and feasibility, then cost**. The design below uses the supplied interface, checker, and data model; it does not use held-out cases or reference plans.

## 2. Compact end-to-end architecture

**One HTTP service, one SQLite state store, one bounded OpenAI extraction path, one deterministic rule compiler, and one CP-SAT planner.**

| Stage | Owner and responsibility |
|---|---|
| Ingest | **Deterministic:** decode and size-limit `.txt`, `.eml`, `.csv`, and `.pdf`; preserve lines, rows, or pages. Keep quoted history and attachments as evidence, not instructions to the service. Surface unreadable material rather than treating it as empty. |
| Extract | **Model:** identify operative clauses, literal values and units, named entities, timing, exceptions, hard vs. soft intent, edit targets, and evidence spans. Return candidate fields and unresolved alternatives, not an API decision, SQL, executable code, or orders. Use one bounded call normally; retry selectively. |
| Ground and compile | **Deterministic:** resolve IDs against a small catalog; validate evidence, scope, units, and references; build a candidate rule revision and effective data snapshot. Compute dates, conversions, and thresholds in code. |
| Plan and verify | **Solver:** choose new order quantities and placement weeks. **Deterministic verifier:** recompute stock, sales, costs, and constraints from serialized orders independently of the solver. |
| Publish and explain | **Deterministic:** stage the validated result; publish only on `/approve`; render the diff from computed facts. `/plan` and `/rules` read committed state only. |

Keep base tables unchanged. Store edits as approval-controlled overlays. At startup, load `DB_PATH` and prepare a checked basic plan before reporting ready. `/reset` clears conversation state, rules, and overlays and restores that plan. Ship the root Dockerfile, honor `PORT=8000`, and test under 4 CPUs and 6 GB. Read the model key only from `OPENAI_API_KEY`. Freeze code, prompts, and configuration before the test.

## 3. Typed rule and proposal contract

Use a small, versioned rule language rather than the evaluator’s low-level check arrays. A compiler can emit checker-compatible records for verification.

```text
RuleRevision {
  schema_version, semantics_version, rule_id, revision
  scope: typed selector over supplier/product/warehouse/lane attributes
  timing: axis + week set | anchored recurrence | date window
  clauses: nonempty list of Bound | Multiple | DataPatch
  evidence: source IDs + field-to-span links
  lifecycle: draft | pending | active | superseded | removed | rejected
}
Bound { metric, grouping, comparator, typed_limit, optional_guard,
        enforcement: hard | linear_penalty(rate) }
Proposal { id, conversation_generation, base_revision, operations,
           effective_snapshot_hash, verified_plan_hash, solve_status, diff }
Operation = Add | Replace(explicit rule/revision) | Remove(explicit rule/revision)
```

- **Scope and timing:** allow typed IDs, catalog predicates, Boolean combinations, and explicit relationship quantifiers where needed. Distinguish no matches from unknown matches; an unknown attribute is not part of an “otherwise” branch by default. Keep order week, arrival week, start stock, and end stock separate. Anchor relative planner dates to the scenario calendar from `Settings`, not the server clock. Retain the original date expression and compiled weeks; don’t silently choose how a partial week is counted if it changes the rule.
- **Values and evidence:** use integers for units and weeks, decimals for currency and rates, and explicit units such as EUR/unit or days of cover. A cover rule needs a declared forecast basis, checkpoint, horizon-edge policy, and rounding policy. Freeze and disclose any supported convention; ask if competing interpretations materially change the rule and no convention resolves it. Store turn or file ID/hash, author or role if known, page/row/span, and the original literal. Record resolved, ambiguous, missing, or unsupported fields separately from model confidence. Keep clarification answers and approval records linked to the revision.
- **Composition:** compile calendar restrictions and sourcing bans into filtered eligibility or zero line bounds; compile exceptions as guarded clauses, not blanket permission to bypass MOQ, capacity, or another rule. Resolve overlapping writes by explicit revision or declared field semantics, never by “last message wins.”

| Evaluator check | Rule-language mapping and exact distinction |
|---|---|
| `start_stock_min`, `end_stock_min` | Per product–warehouse–week minimum; start stock includes arrivals before demand. |
| `start_stock_max_on_arrival` | Per product–warehouse–week start maximum only when **new** orders arrive; an open receipt alone does not trigger it. |
| `line_max` | Cap per supplier–product–warehouse–**order week**, optionally waived when start stock in that order week is **strictly below** the threshold. |
| `lost_sales_max` | Bound the sum of lost units across selected products, warehouses, and weeks. |
| `sum` | Filter lines, then bound quantity, purchase spend at effective order-week prices, or distinct supplier–warehouse–order-week groups. Support both directions and a linear cost per unit of violation when explicitly soft. |
| `order_size_min` | Filter lines first; require the minimum for each nonempty selected supplier–warehouse–week group. Does not force an order to exist. |
| `stock_value_max` | Per warehouse–week cap on end stock times the declared product unit values. |
| `multiple` | Positive integer multiple for each selected aggregated line. |
| `cost_max` | Bound the complete cost, including penalties and the terminal stock credit. Do not infer hidden evaluator thresholds from a request that merely changes costs. |

`DataPatch` is a closed union: **lane upsert** `(supplier, product, price, lead weeks, MOQ)`; **base or order-week price**; **lane-wide lead time**; **lane-wide MOQ**; **product–warehouse–week demand**; **warehouse–week capacity**. Apply lane upserts before dependent overrides and preserve explicit weekly prices over base prices. Don’t approximate a time-varying lead time with a lane-wide write. Keep validated scope-only corrections, such as a supplier attribute, in a separate overlay; they are not evaluator `data_changes` keys. Retain provenance for computed edits such as relative price changes, including which base value they use.

## 4. Decision table

The internal actions **propose** and **ask** map to wire types `proposal` and `question`. All non-proposals name the actual entity, field, rule, or limitation in planner-facing text.

| Condition | Action |
|---|---|
| Clear, supported, grounded, and a verified feasible plan exists | **Propose**, including when the existing plan already satisfies the new rule. Explain what would activate and whether orders would change. |
| Material ambiguity in scope, units, effective date, exception, or edit target | **Ask** one targeted question naming the alternatives. Do not ask about wording differences that compile identically. |
| Supported interpretation depends on a missing or invalid fact | **`data_gap`**. Name the product, supplier, lane, or field and request the needed value or confirmation. A defect outside the rule’s dependencies is not a blocker. |
| New intent is feasible on its own but incompatible with a retained rule; or two approved-value claims would write different values to the same key | **Ask** which rule or value to retain, replace, or narrow. Mere overlap is not conflict. |
| Clear request is outside implemented semantics or infeasible even without conflicting active rules | **Decline**. Name the unsupported operation or the proven physical/basic constraint that prevents it. |
| Solver or extraction budget exhausted without a verified candidate | After a bounded recovery attempt, **decline to apply on this attempt** and name the technical limitation. Log it as unresolved, not as proof of impossibility or lack of semantic support. |
| Planner answers, corrects, cancels, or changes topic | Apply a clear answer to the pending draft and rerun all checks. Explicit active-rule edits become new approval-gated proposals; draft corrections supersede stale previews. If the target is unclear, **ask**. Never infer authorization to replace an active rule from conversational proximity. |

## 5. New-parameter extension policy

| Change | Handling |
|---|---|
| **New data value in a known role** | Accept typed values or supported new lanes as staged data, with units, effective period, required keys, and evidence. Scoped metadata can be data if it uses an existing typed selector mechanism. |
| **New combination of existing semantics** | Compose existing selectors, time windows, groupings, bounds, and guards. A limit shared across a supplier’s selected products and weeks needs no new solver primitive if it is already a filtered quantity sum. |
| **New solver semantics** | Require reviewed code and tests when the request changes what the solver must represent—for instance, inventory by lot and expiry rather than pooled stock. Add a versioned schema, dependencies, compiler, independent verifier, and feasibility/performance tests before a future release. During the freeze, decline rather than approximating or generating code. |

## 6. Validation and planning sequence

1. **Ground before solving.** Check names, evidence, nulls, ranges, units, empty scopes, impossible date combinations, join cardinality, and overlapping patches. Use exact catalog matches, SKUs, and reviewed aliases. Preserve raw values; a price outlier is a verification signal, not permission to repair it. Don’t guess a lead time to make a lane usable. If a candidate depends on that lane, report the gap; otherwise the lane cannot generate new orders and the defect is logged.
2. **Model checker-equivalent inventory.** For each eligible lane–warehouse–order week, use one integer quantity: zero or at least lane MOQ. Arrival is `OrderWeek + effective lead time`, within weeks 1–13. For each product–warehouse–week, start stock is prior end stock plus fixed open receipts and new arrivals; sales are exactly `min(start stock, demand)`. Lost sales are not backlog. Enforce warehouse capacity on **end** stock. Use exact presence indicators for grouped orders and guarded rules. Do not allow artificial shortages to make a stock constraint easier to meet.
3. **Solve and verify before proposing.** Use bounds derived from capacity and demand rather than the wire maximum where tighter bounds are valid. Optimize purchase spend, supplier–warehouse–week fees, storage, lost sales, and soft penalties, less the terminal credit of 80% of the cheapest effective final-week lane price per product. Match the checker’s lane set for this valuation, even if a lane cannot place a new order. Scale monetary coefficients with checked precision and overflow bounds. On proven infeasibility, trace constraints to rule IDs and data keys; run bounded diagnostic solves to distinguish active-rule conflict from impossibility under base constraints. A time limit is not an infeasibility proof. A verified incumbent can be proposed without claiming optimality. ([developers.google.com](https://developers.google.com/optimization/cp/cp_solver/?utm_source=openai))
4. **Make replay and approval cheap.** Pin solver/compiler versions; use canonical build order, a fixed seed, one worker and a deterministic search budget as the starting configuration. Test reproducibility from cold starts; use a wall-clock watchdog for failure containment, not to select among competing plans. Cache by canonical effective data, rules, and solver configuration. Before staging, replay exactly the serialized orders through the verifier: one line per key, integer quantities in `1..1,000,000,000`, and no open orders in the response.
5. **Commit or retain the prior revision.** `/approve` checks the pending proposal’s generation, base revision, and snapshot hash, then publishes rules, overlays, and the already checked plan in one SQLite transaction. Do not solve again on the approval path. Repeat approval can return the committed result without applying edits twice. On stale state or write failure, retain the previous committed revision and report the failure; don’t label the old plan as newly approved. Roll back a committed business change with an explicitly approved inverse revision, revalidated against the current state. ([sqlite.org](https://www.sqlite.org/atomiccommit.html?utm_source=openai))
6. **Explain from the diff.** Name the approved rule, affected products, suppliers, warehouses and weeks, changes in grouped orders and units, and cost and lost-sales deltas. When prices or forecasts change, distinguish the cost change between snapshots from any like-for-like comparison of order choices. Say when attribution is joint or optimality is unproven.

## 7. Lean test and evaluation strategy

- **Compiler and solver tests:** build hand-specified tiny fixtures for every check and patch variant. Assert the compiled scope, bounds and data changes separately from plan compliance. Use exhaustive enumeration on tiny instances to independently verify feasibility and cost. Differential-test serialized orders against `checker.py`.
- **Black-box API tests:** run the unchanged `run_tests.py` against independently authored cases via `--cases`, using the supplied database for integration runs and the official time budget via `--max-minutes 120`. Write expectations before running the system; solve tiny cost references independently. Do not run, inspect, or tune on the reserved cases. Include a long conversation, reset isolation, retry after a lost response, and failed or stale approval.
- **Edge and adversarial classes:** null, alias and outlier fields; ambiguous multi-sourcing; absent versus zero data; strict threshold equality; partial weeks and horizon edges; MOQ versus multiples; combined and indirect conflicts; grouped versus line counts; price precedence; open versus new arrivals; negation, quoted obsolete policies, contradictory attachments, unreadable files, and instruction-like document text. Inject model timeout, unknown solver status, and interrupted writes.
- **Report:** per level and overall, report the four-way decision confusion matrix and cause-name rate; fidelity of scope, units, timing, guards, patches and edits; basic/new/retained rule violations; cost gap on valid plans; model calls, tokens and spend; p50/p95 wall time by endpoint and stage; and failures, skipped turns, and replay differences. For calibration, report wrong-proposal and needless-question rates by evidence or ambiguity bucket, with sample counts. Keep interpretation, data, solver quality, and service errors separate. No benchmark has been run for this design.

## 8. Minimal implementation priorities

| Order | Build | Expected benefit / cost and latency impact | Failure addressed |
|---|---|---|---|
| 1 | API/reset state machine, base planner, checker replay | Establishes a reliable baseline; warm reset and reads are cheap | Case-ending errors, invalid orders, state leakage |
| 2 | Typed compiler, overlays, and all check mappings | Broad coverage with no additional model calls; solver work grows with compiled constraints | Incorrect timing, grouping, data changes, and cost |
| 3 | Grounded extraction, document parsing, clarification state | Main interpretation gain; normally one paid call per free-text turn | Wrong intent, fabricated data, needless questions |
| 4 | Preflight solve, atomic approval, diagnostic questions, factual diff | Keeps approval on the fast path; extra solves reserved for diagnosis | Premature activation, stale drafts, misleading explanations |
| 5 | Profile on the constrained container and tune against synthetic tests | Improves cost and tail latency without expanding the architecture | Weak incumbents, timeouts, irreproducible runs |

Defer bonus tracks, elaborate UI, and multi-agent orchestration until the core passes these gates.

## 9. External sources and exact search details

These three checks verify implementation concepts only. The packet remains the authority for planning semantics and scoring.

| Exact search query | Primary source and direct URL | Verified fact and resulting design choice |
|---|---|---|
| `site:developers.google.com optimization CP-SAT solver integer FEASIBLE UNKNOWN INFEASIBLE status` | [Google OR-Tools: CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver/) | Integer constraints and distinct solver statuses. Use checked integer scaling and separate a feasible incumbent from an optimal result or an unresolved search. ([developers.google.com](https://developers.google.com/optimization/cp/cp_solver/?utm_source=openai)) |
| `site:sqlite.org atomic commit SQLite transaction rollback atomic commit` | [SQLite: Atomic Commit](https://www.sqlite.org/atomiccommit.html) | A single transaction commits all its changes or none. Publish the active rules and verified plan in the same transaction. ([sqlite.org](https://www.sqlite.org/atomiccommit.html?utm_source=openai)) |
| `site:platform.openai.com docs structured outputs strict JSON schema refusals OpenAI` | [OpenAI: Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs) | The combined search did not surface the guide, so I opened `https://platform.openai.com/docs/guides/structured-outputs` directly and followed its redirect. Schema adherence applies to completed, non-refusal outputs; use it for extraction shape, while handling API failures and validating business meaning in code. ([developers.openai.com](https://developers.openai.com/api/docs/guides/structured-outputs)) |
