# Solution landscape and lessons for the Spherecast challenge

**Research date:** 12 December 2026  
**Scope:** Public Spherecast hackathon projects, plus AI systems in other fields that translate natural-language instructions or policies into structured, testable, approved actions.

## Executive summary

The exact CSEE × OpenAI challenge in this repository is to teach a supply-chain planner business rules through conversation, detect ambiguity and data gaps, seek approval, then apply approved rules to a deterministic plan. I did not find a public solution to this exact December 2026 challenge. The event page says demos are due on 12 December at 23:59 and awards are on 13 December, so teams may not have published their submissions yet.

There are, however, strong analogues:

- Earlier Spherecast hackathon teams combine language models with structured company data and deterministic checks for substitution, consolidation, and disruption decisions.
- AI policy-compilation systems turn prose into typed rules, then validate, compile, test, and sometimes formally check them.
- Workflow builders use AI to draft structured workflows from natural language, while leaving the proposed flow visible and editable before it is kept.
- Text-to-SQL systems expose a closely related risk: a fluent translation can still be behaviorally wrong, so schema grounding, validation, and human review matter.
- Langfuse recommends connecting production traces and monitoring with curated datasets, experiments, and a mixture of code-based checks, model-based evaluation, and human review.

The direction supported by these examples is **AI-assisted rule interpretation with deterministic application and explicit approval**, rather than asking an LLM to directly produce the final plan. For this challenge, the key product behavior is not just “understand the rule”: it is to preserve its scope and meaning, notice what is unknown, show a reviewable proposal, and prove that the approved rule changed the plan correctly.

## 1. The challenge and our starting point

The [challenge brief](../challenge.pdf) and [starter README](../README.md) describe a synthetic CPG supply-chain dataset, a CP-SAT planning program, a fixed HTTP interface, and 17 example cases. A case is a conversation; after a proposal is approved, the test checks the resulting plan and rule behavior. The final test supplies `OPENAI_API_KEY` and permits OpenAI models.

The current [service skeleton](../service_skeleton/server.py) has a working planner and Langfuse request tracing, but `handle_message` still declines all rules. Planning currently calls `load_data`, `build_model`, and `solve`; active rules are not yet applied to that model. Based on the code inspected for this research, Langfuse currently has request-level traces and a `calculate-plan` observation; add separate observations for interpretation, data checks, conflict checks, approval, and rule application as those stages are implemented.

The dataset is local SQLite and the planner is local CP-SAT, not a live supply-chain API. The main challenge is semantic: understanding the user's words and attached documents well enough to create a correct, bounded rule representation, then enforcing it against the supplied data and planner.

## 2. Similar Spherecast work

These are related Spherecast/Agnes projects, but their public descriptions concern earlier, different challenge prompts.

| Project | Reported approach | Transferable lesson | Difference from our task |
|---|---|---|---|
| [TUM.ai Makeathon Spherecast winner, “bussies”](https://makeathon.tum-ai.com/) and [team write-up](https://www.linkedin.com/posts/jakob-friedrich_tumai-makeathon-2026-1st-place-out-activity-7451971495456665600-XcBu) | A deterministic, traceable engine for BOM consolidation and ingredient substitution; requirement gating, supplier data, regulatory evidence, normalization, and explicit uncertainty. | Gate candidates against requirements and evidence. Keep uncertainty visible and avoid presenting a score as proof. | It recommends substitutions across BOM portfolios; it does not learn conversational planning rules. |
| [SupplyWise AI](https://github.com/My-Hackathon-Projects/SupplyWise-AI) | Tiered raw-material substitution and supplier recommendations with compliance evidence and visible data quality. The project identifies itself as a Q-Hack submission. | Treat missing values as unknown, show evidence quality, and expose why a recommendation ranked as it did. | Similar company/domain, different event and task. |
| [Cubecast](https://nikolaselic.com/news/building-cubecast-tumai-makeathon/) | LLM extracts a supplier-delay signal from email; entity links use a knowledge graph and SQLite; the tool simulates impact and suggests supplier/routing alternatives. | Use AI for messy text extraction, then resolve against structured entities and simulate consequences. | Disruption response, not standing rule learning. |
| [Smart Ingredient Substitution Pipeline](https://github.com/superc0mputer/makeathon-2026-spherecast) | Multi-stage pipeline: deterministic candidate discovery and supplier/logistics data, schema-constrained model checks, then recommendations. The README reports caching external lookups and removing LLM-based geocoding after cost/quota problems. | Break the task into typed stages; cache deterministic external facts; do not spend model calls on work that a lookup or calculation can do reliably. | Substitution and sourcing, not planner constraints. |
| [Agnes-Mini](https://www.linkedin.com/posts/tykhin-biriukov_tumai-makeathon-makeathon2026-activity-7452413070594912256-UIIL) | LangGraph stages for intent detection, product filtering, standardized schema population, and comparison/ranking. | A controlled workflow with validation at stage boundaries is easier to debug than one open-ended model call. | Product substitution and comparison. |

The TUM.ai site lists its Spherecast challenge winners, while individual team posts and repositories provide the implementation details above. These are public project reports, not independent technical audits, so treat them as evidence of teams' reported approaches rather than verified production outcomes.

## 3. Analogues in other domains

### A. Natural language to executable policy

This is the closest conceptual match. Access control and compliance systems take a human policy such as “only managers can approve expenses above X” and turn it into executable policy code.

- [Prose2Policy](https://arxiv.org/abs/2603.15799) describes a pipeline from natural-language access policies to OPA/Rego: detect policy clauses, extract components, validate schemas, lint and compile, generate tests, and execute them. Its reported results also show why compilation alone is not enough: behavioral tests are a separate step.
- [Policy-to-Tests (P2T)](https://arxiv.org/abs/2512.04408) turns policy prose into normalized structured rules with scope, conditions, exceptions, evidence, and provenance, then applies deterministic checks and optional model review. It reports evaluation against human annotations and a limited HIPAA-derived guardrail case study. This is research, not a turnkey operational system.
- [AWS Bedrock AgentCore natural-language policy generation](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-natural-language.html) documents generation of Cedar authorization policy from natural-language descriptions. It is an industry product analogue: natural language is used to draft a formal policy, which remains subject to a policy engine and deployment workflow.
- [Open Policy Agent's Rego](https://www.openpolicyagent.org/docs/policy-language) is an example of a deterministic policy engine that evaluates structured input against explicit rules. The policy engine is the enforcement layer; the model can help author the policy but need not be the runtime authority.

**Lesson for us:** create a canonical rule representation first; make every rule's scope, condition, action, exceptions, units, timing, evidence, and dependencies explicit. Validate that representation and run behavior tests before it can affect the plan.

### B. Natural language to workflow automation

[Microsoft Power Automate Copilot](https://learn.microsoft.com/en-us/power-automate/create-cloud-flow-using-copilot) lets a user describe an automation in natural language, generates a structured flow, supports conversational edits, and presents the result for the user to keep. This is not a supply-chain planner, but it demonstrates a useful interaction pattern: AI drafts an inspectable artifact; a person reviews and revises it before adoption.

**Lesson for us:** approval should show the normalized rule in plain language and structured fields, not just ask “approve?” The user should be able to correct the interpretation before activation.

### C. Natural language to SQL and data operations

Text-to-SQL systems face a similar translation problem: the user describes an intent in words, but the system must map it to a real schema and produce an operation with exact semantics. The [BEAVER enterprise text-to-SQL benchmark](https://arxiv.org/abs/2409.02038) reports enterprise-specific challenges from complex schemas, business terminology, and multi-table questions. A 2026 [Intel telemetry text-to-SQL ablation study](https://vldb.org/2026/Workshops/VLDB-Workshops-2026/NOVAS/NOVAS26_16.pdf) studies schema annotations, examples, and iterative SQL validation in an enterprise data setting.

**Lesson for us:** provide the model only the relevant schema and domain definitions; check entity names and units against the actual database; reject unsupported references rather than inventing them. A syntactically valid rule can still be semantically wrong, just as valid SQL can answer the wrong question.

### D. AI agent tool calls with approval gates

[OpenAI's guardrails and human review guide](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals) separates automatic validation from human approval. It recommends pausing before sensitive side effects, then continuing only after a person approves. The [Agents SDK human-in-the-loop documentation](https://openai.github.io/openai-agents-python/human_in_the_loop/) describes the approval path for tool calls.

**Lesson for us:** proposing a rule and activating it are distinct states. The model may suggest; deterministic code validates; an explicit approval activates the rule; the planner computes the new plan. Approval must apply to the exact proposal that was reviewed.

### E. Guardrails and structured model outputs

[OpenAI's guardrails cookbook](https://developers.openai.com/cookbook/examples/how_to_use_guardrails) discusses syntax/schema checks and graceful failure for invalid model outputs. For our task, schema-constrained output helps ensure the model returns a known rule type and fields, but a schema only proves shape—not that the interpretation matches the user's intent or that the required data exists.

**Lesson for us:** use typed output plus deterministic semantic validation and conversation-level checks. On a missing or ambiguous field, ask a focused question or report a data gap; do not silently fill it with a guess.

## 4. What the evidence says about “AI-based”

The examples support using AI where language understanding is needed:

- Interpret paraphrases, multi-turn context, and documents.
- Extract candidate rules into a known schema.
- Identify which part of a request is ambiguous and formulate a clarification.
- Explain, in conversational language, what a validated plan change means.

They do **not** support making the model the sole source of truth for rule enforcement or plan quality. Existing projects put model output inside a pipeline with typed data, evidence, programmatic validation, and deterministic calculations. The policy-translation research likewise separates extraction from checks and behavioral testing.

An external benchmark, [PolicyBench](https://policybench.dev/), compares natural-language-to-Rego tools and models on compilation and fixture behavior. Its reported results vary substantially by system and metric. This is a useful caution: “the model produced valid policy syntax” is not equivalent to “the policy behaves correctly.” Benchmark numbers are specific to its corpus and methodology; they are not a forecast of our challenge score.

## 5. Recommended architecture for this repository

```text
User message / files
        |
        v
AI interpretation (candidate rule + source references)
        |
        v
Typed rule schema and deterministic validation
        |                     |
        | ambiguous           | missing / inconsistent data
        v                     v
 Ask a question          Report data gap
        |
        v
 Reviewable proposal -> explicit approval
        |
        v
 Deterministic rule application to CP-SAT model
        |
        v
 Re-solve -> validate plan and active rules -> explain result
```

Suggested rule lifecycle:

1. **Interpret:** return a typed candidate and preserve the original wording and source document/page/row references where available.
2. **Resolve:** map names to actual products, suppliers, warehouses, periods, and units from the supplied data.
3. **Check:** detect ambiguity, missing values, contradictions with active rules, unsupported rule types, and impossible constraints.
4. **Clarify or report:** ask one targeted question when user intent is ambiguous; report a data gap when the supplied dataset cannot support the rule.
5. **Propose:** show a normalized human-readable statement plus exact structured fields, scope, and likely effect. Keep it inactive.
6. **Approve:** activate only the reviewed proposal; prevent approval from accidentally applying to a changed proposal.
7. **Apply:** translate the canonical rule into CP-SAT constraints or adjusted planner data using deterministic code.
8. **Verify and explain:** check the resulting plan against baseline constraints and every active rule; explain the relevant changes, not just that a solver returned a result.

For the first implementation milestone, complete one case end to end using the interface and scoring in [INTERFACE.md](../INTERFACE.md), then expand to cases covering ambiguity, data gaps, conflicting rules, documents, and multi-turn persistence. Keep rule types as data and generic handlers; avoid writing one-off code branches for each example utterance.

## 6. Langfuse monitoring and evaluation

Langfuse's current [observability overview](https://langfuse.com/docs/observability/overview) recommends tracing the request path, including model calls, tools, inputs/outputs, timing, and usage. Its [AI engineering loop](https://langfuse.com/academy/ai-engineering-loop) connects traces and monitoring to datasets, experiments, and evaluation. Use this application-specific signal set:

| Stage | Useful trace fields / evaluation signals |
|---|---|
| Request and session | Case ID, turn number, session ID, route, active rule count; avoid storing secrets. |
| Interpretation generation | Model/provider, prompt version, structured candidate rule, finish/error status, token usage, latency. |
| Entity/data resolution | Resolved IDs and database fields used; unresolved names; source document references; data-gap category. |
| Rule checks | Validation result, conflicts found, ambiguity category, unsupported operation, units/scope check. |
| Approval | Proposal ID/version, approved/rejected, and whether the approved proposal matched the active proposal. |
| Planner | Active rule IDs, constraint counts, solver status, plan validity, objective cost, runtime. |
| Outcome | Response type, expected-vs-actual rule behavior, test-case score, clarification correctness, unsupported-claim flag. |

Create code-based evaluators for facts the checker can determine exactly: proposal schema validity, approval state transitions, active-rule compliance, planner feasibility, and response type. Use human review or a carefully calibrated LLM judge for semantic questions such as “did this paraphrase preserve the user's intent?” A judge should be a signal for inspection, not the authority that activates a rule.

Use the 17 provided cases as the initial evaluation dataset, including reworded variants and edge cases that expose ambiguity, missing data, and conflicting constraints. In Langfuse, compare changes to the prompt, model, or rule parser against the same dataset. Feed surprising traces back into the dataset. The [Langfuse monitoring guidance](https://langfuse.com/guides/videos/continuously-improving-agents) recommends combining aggregate metrics, evaluators, and human feedback because each catches different failure modes.

Because traces can contain business messages and document-derived content, record only what is needed to diagnose behavior, apply masking/redaction where appropriate, and never put API keys into traces. For early debugging, consider recording normalized rule fields and source references rather than full file contents.

## 7. Risks and open questions

- **Semantic mismatch:** a valid structured rule may invert “at most” and “at least,” use the wrong time window, or apply at order time rather than delivery time. Preserve these distinctions in the schema and tests.
- **Unknown data:** silence is dangerous. The challenge explicitly expects gaps and wrong values to be surfaced when an active rule needs them.
- **Rule interactions:** two individually valid rules may be jointly infeasible. Validate combined rules before returning a plan and explain conflicts in terms the user can resolve.
- **Approval drift:** do not approve a stale proposal after the user edits or replaces it.
- **Hallucinated provenance:** cite actual rows or document spans used. A retrieved or model-generated explanation is not proof unless it points to evidence.
- **Over-agenting:** multiple autonomous agents or broad tools do not solve the core constraint translation problem. A small, observable pipeline is easier to evaluate in the time available.
- **Cost and latency:** deterministic lookups and arithmetic should remain code. The Makeathon substitution team's write-up reports that LLM geocoding caused cost/quota issues before they replaced it with deterministic lookup.
- **Public evidence limits:** many hackathon descriptions are self-reported; research prototypes and product documentation are not proof that the approach will pass this challenge's hidden cases.

## 8. Applying the frameworks to structured and unstructured inputs

Here, **structured data** means records with known fields and relationships in `data/db.sqlite` (products, suppliers, prices, lead times, forecasts, orders, stock, warehouses). **Unstructured data** means the user's conversational wording and attached `.txt`, `.eml`, `.csv`, or `.pdf` documents. A reliable decision needs to use each for the job it is good at: query exact facts from the database, interpret policy language from the message/documents, and join both through validated product/supplier/warehouse IDs and traceable evidence.

### Framework comparison against this problem

The fit ratings below are an architecture assessment against this repository's requirements, not benchmark scores or results from running the alternatives.

| Approach | What it does well | Where it falls short here | Fit |
|---|---|---|---|
| Reasoning LLM directly reads everything and returns a plan | Fast prototype; flexible with natural language and documents. | It has to remember many exact definitions, may invent entities, and cannot reliably prove that every constraint and cost objective is satisfied. ConstraintBench's 2026 paper reports that even strong models often miss feasibility constraints on direct optimization tasks. | Poor for final decision/execution; acceptable only as a prototype baseline. |
| Ordinary RAG over documents + generated answer | Finds relevant passages and can explain them with citations. | Retrieval does not by itself reconcile document wording with live SQLite values, detect infeasible rules, or optimize a plan. | Useful subcomponent for documents, insufficient decision framework alone. |
| Knowledge graph / GraphRAG | Connects entities and relations across documents and records; useful when data is distributed, aliases are difficult, or multi-hop evidence is central. | Adds ingestion, identity resolution, graph maintenance, and retrieval complexity. This challenge has a small local relational database with stable IDs, so a graph is not needed for the first working solution. | Later option if entity linking or cross-document relationships become a measured failure mode. |
| **Neuro-symbolic / LLM-to-formal-planner pipeline** | Uses an LLM for language interpretation and a symbolic checker/solver for constraints and optimization. Supports evidence, deterministic validation, clarification, and auditable output. | Requires a carefully designed rule schema and a handler for each supported rule family. | **Best fit for this challenge.** This matches the CP-SAT planner already supplied. |
| Full natural-language-to-solver-code (e.g. LLMFP-style) | Flexible for novel optimization problems; research on LLM-Based Formalized Programming uses intermediate formulation checks and a solver. | Our solver/model and interface are fixed and known. Generating arbitrary solver code each turn increases risk and makes hidden-case behavior harder to control. | Borrow its staged formulation and verification ideas, but map rules to our existing planner rather than generating code. |

The closest planning precedent is MIT's LLM-Based Formalized Programming (LLMFP): its system translates natural-language planning requests into a formal optimization representation, checks intermediate formulations, calls an optimizer, and assesses the result. The important transfer is the **language-to-formal-model-to-solver** separation, not the specific code-generation implementation. A collaborative planning paper similarly decomposes a request into explicit natural-language constraints for human correction before formal encoding. U-Define further suggests giving users clear ways to express hard constraints versus soft preferences. In our challenge, however, a rule the user asks Agnes to apply should be treated as binding unless the rule is explicitly a preference; the CP-SAT objective handles cost optimization among valid plans.

### Recommended design for our data

```mermaid
flowchart LR
  U[Conversation + attached documents] --> X[AI extracts candidate rule and quoted evidence]
  X --> R[Canonical typed rule]
  DB[(SQLite)] --> L[Deterministic entity and data lookup]
  R --> L
  L --> V[Validate scope, units, timing, data, conflicts, feasibility]
  V -->|unclear intent| Q[Ask focused question]
  V -->|required source data missing or wrong| G[Report data gap]
  V -->|valid| P[Reviewable proposal]
  P --> A[Explicit approval]
  A --> C[Rule handler adds CP-SAT constraints or changes planner inputs]
  C --> S[CP-SAT solve]
  S --> K[Deterministic plan and rule checker]
  K --> E[Evidence-backed explanation + Langfuse trace]
```

The rule representation should record at least: `rule_id`, `rule_type`, `scope` (IDs/category), `operator`, `value`, `unit`, `time_window`, `stock/order position`, `exceptions`, `source_text`, document/page/row references, resolved entity IDs, approval status, and active version. Keep original user wording alongside normalized meaning so a reviewer can compare them.

For files, extract the relevant clauses/rows and retain a source reference. The AI may interpret whether a sentence expresses a rule and map it into the canonical schema; deterministic code should resolve product names and units against SQLite. If a document says “all beverages” while the database category is “drinks,” resolve that alias only when the mapping is supported. If two sources disagree or the target is unresolved, ask or report a gap according to the interface. Do not copy document facts into database state unless the rule explicitly changes that value and is approved.

### Example application: `ex-01`

Input: “Keep 30 days of safety stock for all drinks.”

1. The model extracts a candidate `safety_stock_days` rule with threshold `30`, scope `category=drinks`, and position `end_of_week`; the example expects a proposal, not a clarification.
2. Code resolves the category to actual product IDs and reads each product/warehouse's 13-week forecast from SQLite. It must not ask the model to invent that forecast.
3. Use the README's exact definition: the minimum stock is the smallest integer `S` satisfying `S × 91 >= 30 × (sum of the 13 weekly forecasts)`. This is `ceil(30 × forecast_sum / 91)` for each product/warehouse.
4. The code applies that minimum at each applicable week, respecting the README's delivery/lead-time definition for when safety stock begins.
5. Show the normalized proposal and leave `/plan` unchanged until `/approve`; after approval, add the corresponding CP-SAT constraints, solve, and check the returned plan against the active rule and basic constraints.
6. Explain which products/warehouses/weeks were affected and report the before/after plan cost from the checker.

This example shows why “unstructured-to-structured” is a better description of the AI task than “let the model decide”: the model interprets the sentence; the database supplies operational facts; code computes the threshold; the solver makes the plan; a checker verifies it.

### What we should call the selected framework

For the project README and demo, describe the approach as a **grounded neuro-symbolic rule-to-plan pipeline** (or, more plainly, **AI-assisted rule extraction + deterministic validation and optimization**):

- **Neural layer:** OpenAI model extracts and explains rules from conversation and documents, using constrained structured output.
- **Grounding layer:** local document extraction plus exact SQLite lookups, IDs, units, and source references.
- **Symbolic layer:** rule schema, deterministic validators/conflict checks, and generic rule handlers.
- **Decision layer:** existing CP-SAT planner optimizes cost subject to active hard rules.
- **Control layer:** explicit proposal/approval and decline/question/data-gap states.
- **Evidence layer:** Langfuse traces the stages; dataset evaluations measure interpretation, state transitions, rule compliance, plan feasibility, cost, latency, and model usage.

This is the best architectural fit based on the problem constraints and the cited planning literature. It has **not yet been proven to give the highest score in our implementation**. We should claim that only after comparing variants on the provided cases.

### How to prove which variant performs best

Use the same 17 example cases and scoring script as the common evaluation set. Run controlled variants, changing one design choice at a time:

| Variant | Model role | Deterministic validation / solver | What it tests |
|---|---|---|---|
| A. Direct LLM baseline | Reads message and produces a response/plan | No rule-aware checks | Establishes why direct generation fails or costs less; never use as a final safety baseline without verification. |
| B. Schema-only extraction | Emits a typed candidate rule | Schema parsing only; existing planner otherwise unchanged | Measures structural validity separately from semantic correctness. |
| C. Grounded extraction | Emits candidate rule and evidence references | SQLite ID resolution + data/gap/conflict checks | Measures the effect of grounding and explicit data quality checks. |
| D. **Full selected pipeline** | Extracts rule, asks only when needed, explains proposal | Grounding + deterministic validation + approval + CP-SAT + checker | Measures end-to-end case score and is the candidate submission architecture. |

Track official points and level-wise points, proposal/question/data-gap/decline accuracy, active rule correctness, basic plan validity, reference-cost score, unneeded clarification rate, latency per call/case, model tokens/cost, and failure category. Use code evaluators for exact checks and human review for whether the normalized proposal preserves the intended meaning. Add every discovered failure as a new reworded or edge-case dataset example. Do not tune against only `ex-01`; the final set includes different rule types, documents, and multi-turn cases.

Langfuse should mirror the pipeline tree: request/session → `extract_rule` generation → `resolve_entities` span → `validate_rule` span → `proposal_or_question` → `apply_rule` span → `solve_plan` span → `check_plan` span. Attach case/turn IDs, rule type, outcome, prompt version, model, latency, and token/cost fields. Avoid recording API keys and unnecessary raw document contents. This makes it possible to see whether a wrong final plan came from language interpretation, entity matching, data gaps, constraint encoding, or the optimizer.

## Sources and search notes

Search covered the exact CSEE event/challenge, public repositories and write-ups from Spherecast hackathons, natural-language-to-policy research and tools, workflow automation, text-to-SQL, AI agent approvals, model guardrails, and Langfuse tracing/evaluation guidance. The event page gives the submission deadline, but no publicly indexed submission for this exact challenge was found in the searches conducted on 12 December 2026. Re-check public repositories and team posts after the demos and awards.

Key external sources:

- [CSEE × OpenAI Hackathon event page](https://luma.com/x73mq3l9)
- [TUM.ai Makeathon Spherecast results](https://makeathon.tum-ai.com/)
- [Prose2Policy paper](https://arxiv.org/abs/2603.15799)
- [Policy-to-Tests paper](https://arxiv.org/abs/2512.04408)
- [AWS AgentCore natural-language policy generation](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy-natural-language.html)
- [Microsoft Power Automate Copilot flow generation](https://learn.microsoft.com/en-us/power-automate/create-cloud-flow-using-copilot)
- [BEAVER enterprise text-to-SQL benchmark](https://arxiv.org/abs/2409.02038)
- [OpenAI guardrails and human review](https://developers.openai.com/api/docs/guides/agents/guardrails-approvals)
- [Langfuse observability overview](https://langfuse.com/docs/observability/overview)
- [Langfuse AI engineering loop](https://langfuse.com/academy/ai-engineering-loop)
- [MIT LLM-Based Formalized Programming / planning paper overview](https://news.mit.edu/2025/researchers-teach-llms-solve-complex-planning-challenges-0402)
- [Collaborative numeric planning with natural-language constraints](https://pulkitverma.net/assets/pdf/flvs_haxp25/flvs_haxp25.pdf)
- [U-Define: hard and soft constraints in LLM-based planning](https://arxiv.org/abs/2605.02765)
- [ConstraintBench: LLM constraint reasoning benchmark](https://arxiv.org/abs/2602.22465)
- [Integrated Knowledge-Enhanced Decision Support framework](https://pmc.ncbi.nlm.nih.gov/articles/PMC12514041/)

## 9. Innovation-framework concept generation and selection

The words “Notice, Recall, Ask, Ingest, Final, Triggers” did not turn up as a recognized innovation or product-design framework when searched as an exact phrase and in combinations. They sound more like labels for an AI workflow or memory pipeline. As a *tentative* functional reading: notice = detect an event or signal; recall = retrieve relevant context; ask = resolve uncertainty with a question; ingest = parse and store input; final = produce a decision; triggers = conditions that start a step. This mapping is not verified as the whiteboard's intended meaning. If those labels came from a particular diagram, the source or a photo would be needed to identify it reliably.

For generating options and eliminating concepts, two textbook engineering-design methods fit your description much better:

1. **Morphological analysis / morphological matrix**: break the problem into independent functions and list multiple ways to perform each, then combine compatible choices into solution concepts. This is a divergence tool: it reduces the chance we settle on the first architecture that comes to mind. The [Wharton innovation text excerpt](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/9304_Inducing_Creativity_and_Innovation_in.pdf) describes the matrix as combinations of independent product attributes; the [NPTEL IIT Kharagpur lecture](https://www.youtube.com/watch?v=ZMlcZ2ocSEY) teaches morphological synthesis followed by concept evaluation.
2. **Concept screening / Pugh matrix**: first eliminate concepts that fail mandatory requirements, then compare survivors criterion-by-criterion against a reference using `+` (better), `0` (similar/uncertain), and `−` (worse). A Pugh matrix is a structured discussion and controlled-convergence aid, not a mathematically objective proof that the largest sum is the winner. The [Arizona State University Foundation Coalition guide](https://www.foundationcoalition.org/resources/first-year/asu/course-materials/concept-selection.html) outlines screening, ranking, combination, and reflection; the [Pugh method analysis](https://link.springer.com/article/10.1007/s00163-008-0056-z) cautions against false precision in early concept comparison.

The [Design Council Double Diamond](https://www.designcouncil.org.uk/fileadmin/uploads/dc/Documents/Design%2520Council%2520response%2520to%2520call%2520for%2520evidence%2520May%25202019%2520v2_0.pdf) can frame the overall work: Discover the actual rules/data/test behavior; Define the specific system requirements; Develop multiple solution concepts; Deliver a tested implementation. It complements, rather than replaces, the matrix methods: use morphological analysis inside Develop and screening/Pugh inside concept selection.

### Morphological matrix applied to this challenge

| Function / design choice | Option A | Option B | Option C | Option D |
|---|---|---|---|---|
| Understand a user rule | One LLM call returns a free-form answer | One LLM call returns typed JSON | LLM extracts candidate rule, then a separate validator resolves fields | Human enters a form; no language model |
| Use attached documents | Put full file text into the prompt | Retrieve relevant chunks with ordinary RAG | Extract clauses/rows with source locations, then match entities to SQLite | Ignore document content |
| Ground live facts | Ask the LLM to infer facts | Retrieve document passages only | Query SQLite by canonical IDs and retain source evidence | Manually copy facts into a separate knowledge store |
| Represent learned rules | Keep rules only as chat history | Store free-form text | Store a typed, versioned rule record | Generate arbitrary solver code |
| Apply decisions | LLM writes the final plan | LLM proposes; static hand-written rule cases adjust a plan | Generic rule handlers add constraints/data changes to the existing CP-SAT model | Replace the planner with a new optimizer |
| Handle uncertainty/control | Guess and continue | Give a generic disclaimer | Ask, report `data_gap`, or propose; activate only after approval | Stop every uncertain case for manual work |
| Verify outcome | Ask the same LLM to self-certify | Validate JSON syntax | Run deterministic rule/basic-constraint checker and compare expected case behavior | No automated check |

The selected combination is **typed extraction + source-located document evidence + exact SQLite grounding + a typed rule record + generic CP-SAT rule handlers + explicit question/data-gap/proposal/approval states + deterministic checks**. This combines options from different rows; a morphological matrix is designed to make such combinations visible. Avoid treating every combination as viable: for example, arbitrary generated solver code is incompatible with predictable hidden-case testing and is unnecessary because the starter already supplies CP-SAT.

### Mandatory elimination screen

The gates below come from the challenge interface, scoring, and user goal. They are pass/fail requirements rather than weighted preferences.

| Concept | Uses OpenAI/AI to interpret natural language? | Handles SQLite facts and attached docs? | Preserves explicit approval? | Can deterministically enforce/check rules in the planner? | Screen result |
|---|---:|---:|---:|---:|---|
| A. LLM directly writes the plan | Yes | Not reliably | Could, but easy to bypass | No | Eliminate as final architecture; retain as a baseline experiment. |
| B. RAG chatbot answers from documents | Yes | Documents, but not exact planner state | Usually no activation lifecycle | No | Eliminate as final architecture; retain retrieval as a subcomponent. |
| C. Multi-agent GraphRAG over all data | Yes | Potentially | Can be added | Only with a separate solver/checker | Defer: exceeds needed complexity for current small, fixed SQLite dataset. |
| D. Human-authored rules + CP-SAT | No (or minimal) | Yes for structured facts; docs need manual interpretation | Yes | Yes | Functionally feasible but weak match for the requested AI-first interaction. |
| E. AI-assisted rule compiler + SQLite + CP-SAT + approval | Yes | Yes, each via its suitable path | Yes | Yes | **Pass; take forward.** |

The interface requires a proposal to leave `/plan` unchanged until `/approve`; it defines `question`, `data_gap`, and `decline` outcomes; and the checker scores whether active rules and basic constraints hold. Those are stronger decision gates than architecture fashion. RAG remains useful for finding and citing passages, but cannot replace planner data lookup or formal checking.

### Pugh concept-screening matrix

Use the ordinary RAG answer system as the datum (`0`). The signs below are reasoned design judgments against that reference, not measured performance. Criteria are grounded in the brief: correct rules/plans, structured-data grounding, document support, ambiguity/gap handling, explainability, and feasibility within this starter kit.

| Criterion | A. Direct LLM plan | B. RAG answer (datum) | C. GraphRAG agents + solver | D. Typed rule compiler + SQLite + CP-SAT |
|---|---:|---:|---:|---:|
| Hard-rule and basic-plan correctness | − | 0 | + | + |
| Exact database entity/value grounding | − | − | + | + |
| Document evidence and source references | − | + | + | + |
| Clarification and data-gap behavior | − | 0 | + | + |
| Explanation / auditability | − | 0 | + | + |
| Fit to existing code and hackathon time | + | 0 | − | + |
| Net `+` minus `−` (rough screening only) | −4 | 0 | +4 | +6 |
| Decision | Eliminate | Keep as component/baseline | Defer unless evaluations show entity-linking failures | **Advance to prototype/evaluation** |

The conventional Pugh method treats signs as comparative discussion, may combine strengths of concepts, and can mark uncertainty for additional information gathering. The net row is shown only as a transparent aid here; it does not make the decision objective. The feasibility gate eliminates A and B as end-to-end architectures before ranking. D advances because it passes the gates and uses existing planner infrastructure with fewer new moving parts than C.

### How this selection process gives us a “best result”

The framework gives us a defensible *candidate* architecture, not proof it is empirically best. The evidence-based loop is:

1. **Discover/Define:** extract requirements from the brief/interface and list failure cases (rule misread, wrong entity, missing/wrong value, conflict, infeasible constraints, approval bypass, invalid/expensive plan).
2. **Generate:** use the morphological matrix to create deliberately different concepts and hybrids.
3. **Eliminate:** reject concepts that cannot meet must-have interface and rule-check requirements.
4. **Screen:** use a Pugh matrix to decide which viable concept to prototype; explicitly list uncertain judgments.
5. **Prototype:** implement the smallest complete path (`ex-01`) with the selected pipeline.
6. **Measure:** run the 17 supplied cases and score the official metric; inspect rule compliance, cost, failure categories, latency, and model usage in Langfuse.
7. **Converge:** compare to baselines (direct LLM, schema-only, and grounded+solver); keep only changes that improve measured scores without violating mandatory correctness/approval gates. Add failed cases to the evaluation set and repeat.

This process uses Double Diamond for divergent/convergent phases, morphological analysis to generate combinations, a pass/fail screen for non-negotiable requirements, Pugh controlled convergence to select a concept, and the challenge's own checker plus Langfuse datasets/traces to establish measured performance. We have completed the desk-research and architecture-screening steps in this note; we have **not** yet run the prototype or comparison experiments, so there is no measured winning implementation to report yet.

Additional innovation-method references:

- [Wharton: Morphological approaches for generating strategic options](https://faculty.wharton.upenn.edu/wp-content/uploads/2012/04/9304_Inducing_Creativity_and_Innovation_in.pdf)
- [NPTEL IIT Kharagpur: Morphological matrix and concept evaluation](https://www.youtube.com/watch?v=ZMlcZ2ocSEY)
- [Arizona State University: Concept selection and screening methods](https://www.foundationcoalition.org/resources/first-year/asu/course-materials/concept-selection.html)
- [Pugh controlled convergence research paper](https://link.springer.com/article/10.1007/s00163-008-0056-z)
- [Design Council: Double Diamond / Framework for Innovation](https://www.designcouncil.org.uk/fileadmin/uploads/dc/Documents/Design%2520Council%2520response%2520to%2520call%2520for%2520evidence%2520May%25202019%2520v2_0.pdf)
