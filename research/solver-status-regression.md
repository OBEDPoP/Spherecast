# Solver status regression

Focused checks use a synthetic solver status and do not call OpenAI.

- Assertions passed: 3
- `.env` Langfuse credentials loaded after BOM-safe parsing: True
- Planner preserves no-incumbent status: `UNKNOWN`
- UNKNOWN candidate message: I could not finish checking this rule within the planner's search limit. That is not proof the rule is impossible. Nothing changed; retry with a narrower rule or a larger solver budget.
- Candidate solver calls: ['UNKNOWN'] (no standalone diagnosis on UNKNOWN)
- UNKNOWN standalone message: I could not finish checking this rule within the planner's search limit. That is not proof the rule is impossible. Nothing changed; retry with a narrower rule or a larger solver budget.
- Proven INFEASIBLE message: The planner found no feasible plan that satisfies this rule and the basic supply-chain constraints. The active rules and plan were left unchanged.

No rule or plan was activated by any no-plan result. Full assertions and outputs are in [solver-status-regression.json](solver-status-regression.json).
