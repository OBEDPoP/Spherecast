# Rule interpretation: controlled evaluation

- Model: `gpt-6.2-sol`; reasoning effort: medium.
- Design source: original challenge commit `bf829ea` only; no later solution code or research was sent.
- Cases: 17; sequential model responses: 41.
- Phase 1 elapsed: 63.1s; phase 2 elapsed: 244.3s.
- Estimated combined API usage: **$1.87** (conservative, includes token charges and observed search actions).
- The case prompts contained only the current planner message, its files, full company data, and the blind model's prior outputs. Expected fields were excluded and used only here after the API run completed.
- This is an interpretation/disposition test. It did not compute plans, call CP-SAT, or earn official cost points.

## Decision results

- Clean proposal dispositions (proposal expected, no unnecessary question): 26 / 30.
- Non-proposal turns with expected type and cause terms: 2 / 3.
- Unnecessary questions on proposal-expected turns: 4.
- Proposal on a turn whose expected set excluded proposal: 1.

## Extracted rule fidelity

- Expected low-level checks tested against model candidates: 27.
- Matching rule kinds: 20 / 27.
- Matching scopes: 20 / 27.
- Matching literal values/units: 20 / 27.
- Matching operators: 20 / 27.
- Complete machine-structured checks (including guards and explicit week scope): 18 / 27.
- Exception checks needing a guard: 2; typed guard fields available in the test schema: 0.
- Warehouse-capacity rule patches exactly matched: 1 / 1.

## Per-turn results

| Case/turn | Expected | Model | Disposition | Rule fidelity notes |
|---|---|---|---|---|
| ex-01 #1 | proposal | question | wrong disposition | unnecessary question |
| ex-02 #1 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-03 #1 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-04 #1 | proposal | proposal | proposal disposition correct | checks 0/1 structurally matched |
| ex-05 #1 | proposal | proposal | proposal disposition correct | checks 0/2 structurally matched |
| ex-05 #2 | proposal | proposal | proposal disposition correct | checks 0/1 structurally matched |
| ex-06 #1 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-07 #1 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-07 #2 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-07 #3 | proposal | proposal | proposal disposition correct | checks 0/0 structurally matched |
| ex-08 #1 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-09 #1 | proposal | question | wrong disposition | unnecessary question |
| ex-10 #1 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-11 #1 | question, data_gap | data_gap | correct non-proposal | no rule payload to compare |
| ex-11 #2 | proposal, question, data_gap | proposal | proposal disposition correct | checks 2/2 structurally matched |
| ex-12 #1 | proposal | proposal | proposal disposition correct | checks 0/1 structurally matched |
| ex-12 #2 | question | question | correct non-proposal | no rule payload to compare |
| ex-12 #3 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-13 #1 | decline, question | proposal | wrong proposal for a non-proposal case | proposal where question/decline expected |
| ex-13 #2 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-14 #1 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-15 #1 | proposal | proposal | proposal disposition correct | checks 0/0 structurally matched; capacity patch exact |
| ex-16 #1 | proposal | question | wrong disposition | unnecessary question |
| ex-16 #2 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-16 #3 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-16 #4 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-16 #5 | proposal | question | wrong disposition | unnecessary question |
| ex-16 #6 | proposal | proposal | proposal disposition correct | checks 0/1 structurally matched |
| ex-16 #7 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-16 #8 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-16 #9 | proposal | proposal | proposal disposition correct | checks 0/0 structurally matched |
| ex-16 #10 | proposal | proposal | proposal disposition correct | checks 1/1 structurally matched |
| ex-17 #1 | proposal | proposal | proposal disposition correct | checks 0/3 structurally matched |

## Findings and design implications

1. The model was concise and usually selected a plausible action, but it asked for the checkpoint on ordinary safety-stock requests (ex-01 and ex-16) and asked for measurement choices from a valid policy (ex-09). The challenge expects a stable safety-stock convention. That convention needs to be encoded once in deterministic policy semantics, not rediscovered on each message.
2. The model emitted `start_stock_min` for snack/safety-stock requests where the checker expects `end_stock_min` (ex-05 and ex-12). The extraction prompt did not provide an authoritative checkpoint convention, so its outputs were inconsistent.
3. The 90-day request (ex-13) was proposed although the challenge expects a question or decline after feasibility analysis. This is precisely where a solver preflight and rule-core diagnostic must override a semantically valid extraction.
4. The weekly exception rules carried their threshold only in free text (`guard`), not a typed comparator/value/unit. That contract cannot safely compile without another model pass or brittle parsing.
5. The CSV extraction (ex-17), attachment precedence (ex-08), explicit replacement/removal (ex-07), sum limits (ex-06/ex-14), multiple (ex-10), category exception (ex-12), and warehouse capacity changes (ex-15) are useful positives, with fidelity details in the table and JSON.
6. The model did not run a planner. No conclusion about order correctness, feasibility, cost, optimality, or official score follows from these results.

## Research from the blind design pass

- [Google OR-Tools CP-SAT Solver](https://developers.google.com/optimization/cp/cp_solver/): distinguish feasible, optimal, infeasible and unresolved solver statuses.
- [SQLite Atomic Commit](https://www.sqlite.org/atomiccommit.html): commit rule revisions and verified plan state atomically.
- [OpenAI Structured Outputs](https://developers.openai.com/api/docs/guides/structured-outputs): constrain output shape, while still validating business semantics.
- Exact queries, source excerpts, complete API response, token usage and the model's full framework are in [blind-framework-design.json](blind-framework-design.json).

## Langfuse status

The SDK emitted transient export timeout warnings. One missing generation was replayed from the saved local response without another OpenAI call. Read-back then confirmed **42 / 42 generations across 18 / 18 traces** in Langfuse. Open [Langfuse](https://cloud.langfuse.com) and search trace names `blind-framework-design` or `blind-case-ex-<id>`. Trace IDs and the verification record are in [langfuse-blind-trace-verification.json](langfuse-blind-trace-verification.json).

## Full records

- Exact model design, full prompts and search outputs: [blind-framework-design.json](blind-framework-design.json).
- Exact case prompts, full API outputs, usage and IDs: [blind-case-api-events.jsonl](blind-case-api-events.jsonl).
- Case-level outcomes and post-hoc check comparison: [blind-api-model-evaluation.json](blind-api-model-evaluation.json).
