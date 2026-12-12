// Rebuild from the repository root: npm install --prefix <external-dir> pptxgenjs@4.0.1
// Set NODE_PATH=<external-dir>/node_modules, then: node presentation/agnes-pitch.cjs
// No app imports, API calls, credentials, or database writes. Facts are a dated snapshot.
const pptxgen = require('pptxgenjs');
const fs = require('fs');
const path = require('path');
const JSZip = require(require.resolve('jszip', { paths: [require.resolve('pptxgenjs')] }));
const pptx = new pptxgen();
pptx.layout = 'LAYOUT_WIDE';
pptx.author = 'Agnes team';
pptx.subject = 'Spherecast challenge pitch, demo and judge Q&A';
pptx.title = 'Agnes — Teach the rule. Check the plan. Keep control.';
pptx.company = 'Agnes';
pptx.lang = 'en-GB';
pptx.theme = { headFontFace: 'Calibri', bodyFontFace: 'Calibri', lang: 'en-GB' };
const THEME = {
  name: 'Agnes — inventory and trust',
  colors: { dk1: '142820', lt1: 'FFFFFF', dk2: '456357', lt2: 'F0F5F2',
    accent1: '187351', accent2: 'C8EB63', accent3: 'C66A3D', accent4: 'DCB947',
    accent5: 'D6E5DC', accent6: '647B70', hlink: '187351', folHlink: '456357' }
};
const C = pptx.SchemeColor;
const W = 13.333333, H = 7.5;
const OUT = path.join(__dirname, 'agnes-pitch.pptx');
let serial = 0;
function text(s, value, x, y, w, h, size = 20, color = C.text1, extra = {}) {
  s.addText(value, { x, y, w, h, fontSize: size, color, margin: 0,
    breakLine: false, valign: 'mid', isTextBox: true, objectName: `text-${++serial}`, ...extra });
}
function rect(s, x, y, w, h, fill = C.background2, radius = true) {
  s.addShape(radius ? pptx.ShapeType.roundRect : pptx.ShapeType.rect,
    { x, y, w, h, radius: 0.12, rectRadius: 0.12, fill: { color: fill },
      line: { color: fill, transparency: 100 }, objectName: `panel-${++serial}` });
}
function circle(s, x, y, d, fill, label, color = C.background1, size = 20) {
  s.addShape(pptx.ShapeType.ellipse, { x, y, w: d, h: d, fill: { color: fill },
    line: { color: fill, transparency: 100 }, objectName: `node-${++serial}` });
  text(s, label, x, y, d, d, size, color, { align: 'center', bold: true });
}
function label(s, value, x, y, w, dark = false) {
  text(s, value.toUpperCase(), x, y, w, 0.27, 11, dark ? C.accent2 : C.accent1,
    { bold: true, charSpacing: 1.8 });
}
function panel(s, x, y, w, h, title, body, opt = {}) {
  rect(s, x, y, w, h, opt.fill || C.background2);
  text(s, title, x + 0.25, y + 0.24, w - 0.5, 0.48, opt.titleSize || 23, opt.color || C.text1, { bold: true });
  text(s, body.replace(/\n\n/g, '\n'), x + 0.25, y + 0.85, w - 0.5, h - 0.98,
    Math.min(opt.size || 19, 21), opt.color || C.text2,
    { valign: 'top', paraSpaceAfter: 4 });
}
function note(s, talk, sources, qa = '') {
  s.addNotes(`PRESENTER NOTES\n${talk}\n\n${qa ? `JUDGE Q&A\n${qa}\n\n` : ''}SOURCES (repository-relative)\n${sources}\n\nSTATUS\nUpdated 12 December 2026 after the full-data guardrail correction. All company data are invented challenge data. Saved challenge scores are historical, not a fresh full-model benchmark. Nightly review is implemented; fast Python and dashboard regressions passed, with an optional slow Python test skipped. Tiny-database review/Apply/approval integration passed. Current full-data R1 has zero qualifying opportunities; earlier 202/194/38 raw estimates were rejected for breaching R1 stock floors. Live R1 is unchanged. No overnight soak or applied/guaranteed full-data savings.`);
}
for (const dark of [false, true]) {
  pptx.defineSlideMaster({
    title: dark ? 'DARK' : 'LIGHT',
    background: { color: dark ? C.text1 : C.background1 },
    objects: [
      { text: { text: 'AGNES  /  SPHERECAST CHALLENGE', options: { x: 0.6, y: 7.02, w: 9.7, h: 0.2,
        fontSize: 10, color: dark ? C.accent5 : C.text2, margin: 0, isTextBox: true } } },
      { placeholder: { options: { name: 'title', type: 'title', x: 0.6, y: 0.75, w: 12.1, h: 1.02,
        fontSize: 36, bold: true, color: dark ? C.background1 : C.text1, margin: 0, valign: 'mid', align: 'left' }, text: '' } }
    ],
    slideNumber: { x: 12.08, y: 7.00, w: 0.55, h: 0.24, color: dark ? C.accent5 : C.text2,
      fontSize: 10, align: 'right', margin: 0 }
  });
}
let section = '';
function startSection(title) { section = title; pptx.addSection({ title }); }
function slide(title, kicker, dark = false) {
  const s = pptx.addSlide({ masterName: dark ? 'DARK' : 'LIGHT', sectionTitle: section });
  if (title) s.addText(title, { placeholder: 'title' });
  label(s, kicker, 0.6, 0.34, 12, dark);
  return s;
}
startSection('Pitch — rule learning with control');
{
  const s = slide('', 'CSEE × OpenAI  /  Spherecast  /  12 December 2026', true);
  text(s, 'Agnes', 0.65, 1.08, 7.5, 1.45, 76, C.background1, { bold: true });
  text(s, 'Teach the rule.\nCheck the plan.\nKeep control.', 0.7, 2.65, 7.7, 2.45, 43, C.background1,
    { bold: true, breakLine: false });
  text(s, 'AI interprets business language.\nDeterministic software checks the consequence.\nA planner decides what becomes active.', 0.72, 5.5, 8.2, 0.98, 20, C.accent5);
  const nodes = [['01', 'EVIDENCE'], ['02', 'RULE'], ['03', 'PLAN']];
  nodes.forEach(([n, t], i) => {
    circle(s, 10.07, 1.5 + i * 1.55, 1.05, i === 2 ? C.accent2 : C.accent1, n,
      i === 2 ? C.text1 : C.background1, 26);
    text(s, t, 9.32, 2.68 + i * 1.55, 2.55, 0.26, 12, C.accent5, { align: 'center', charSpacing: 1.6 });
  });
  note(s, 'Opening: planners repeatedly correct purchase suggestions because business rules live in emails, PDFs and people’s heads. Our contribution is the language-to-approved-rule layer, not the invention of CP-SAT. The planner can inspect evidence, exact meaning and plan impact before choosing to activate anything. Main narrative is slides 1–15; slides 16–21 are backup. For a short pitch, show 1, 2, 3, 5, 6, 11, 12, 14, 15 and narrate the remaining details in the demo.',
    'challenge.pdf pp.1–6; README.md §§How the Basic Plan Works, Quick Start; service_skeleton/interpretation.py; service_skeleton/rule_engine.py');
}
{
  const s = slide('What the judges actually asked for', 'The official challenge');
  text(s, 'Learn a new business rule without writing new code for it', 0.65, 1.95, 11.8, 0.58, 27, C.accent1, { bold: true });
  const criteria = [
    ['40%', 'Unseen-rule results', 'Correct plans, questions and declines'],
    ['25%', 'Design & extensibility', 'General parts that compose'],
    ['20%', 'Trustworthiness', 'Evidence, gaps and honest limits'],
    ['15%', 'Demo', 'Practical value for a planner']
  ];
  criteria.forEach(([pct, name, desc], i) => {
    const x = 0.65 + i * 3.05;
    rect(s, x, 2.95, 2.85, 2.55);
    text(s, pct, x + 0.22, 3.18, 2.4, 0.73, 46, C.accent1, { bold: true });
    text(s, name, x + 0.22, 4.00, 2.4, 0.65, 20, C.text1, { bold: true });
    text(s, desc, x + 0.22, 4.72, 2.4, 0.65, 17, C.text2);
  });
  text(s, 'Rules remain active  •  Ask about conflicts  •  Report required data gaps  •  Approval before activation', 0.67, 5.93, 12, 0.55, 18);
  note(s, 'These are the judging weights in the brief, not weights we chose. The task is business-rule learning over a supplied purchase planner. Five levels cover simple groups; timing/conditions/exceptions; documents; ambiguous/conflicting/impossible/data-gap cases; and new concepts. Honest questions or declines can earn full credit when appropriate, but unnecessary ones score zero. A wrong plan or premature plan change can lose points. UI polish is explicitly not a priority. Final-test interface rules narrow the technology-agnostic brief to OpenAI-only models, Docker, 4 CPUs and 6 GB.',
    'challenge.pdf pp.1–3,5–6; INTERFACE.md §§1,2,4; README.md §§Models and Hosting, Final Test',
    'Does the nightly feature affect the official score? No separate nightly scoring exists in the supplied interface; it is a product extension. Bonus A and B are optional, distinct tracks.');
}
{
  const s = slide('We built the rule-learning layer—not the starter kit', 'Honest attribution');
  panel(s, 0.65, 2.08, 5.85, 3.69, 'Supplied by Spherecast',
    'Invented SQLite company data + definitions\nBasic CP-SAT purchase planner\nIndependent plan checker + scoring harness\n17 example cases + source documents\nFixed HTTP contract + service skeleton', { size: 21 });
  panel(s, 6.82, 2.08, 5.85, 3.69, 'Built by the team',
    'Typed OpenAI interpretation + file ingestion\nEvidence, grounding and semantic validation\nRule compiler + active-rule lifecycle\nCandidate review, approval and plan diffs\nChat, stock dashboard, what-if + tracing', { fill: C.accent1, color: C.background1, size: 21 });
  text(s, '30 products  /  6 suppliers  /  2 warehouses  /  13 planning weeks', 0.7, 6.13, 11.9, 0.48, 23, C.text2);
  note(s, 'The supplied planner optimizes the basic plan but originally knows no custom rules. We extend its model with typed constraints and supported data changes. We reuse tests/checker.py to recalculate feasibility, rule checks and cost from serialized orders. Current README already describes the implemented Agnes service and frontend; it is not an immutable inventory of the original starter. Original attribution here comes from challenge.pdf p.4 and INTERFACE.md’s description of the small skeleton. Planning horizon is 4 January–4 April 2027, weeks 1–13; database is synthetic, not a live ERP.',
    'challenge.pdf p.4; INTERFACE.md §1; README.md §§Content, Data Model; planner/planner.py; tests/checker.py; service_skeleton/{interpretation,rule_engine,server,insights}.py; frontend/');
}
{
  const s = slide('How we arrived here', 'Decision trail');
  const items = [
    ['01', 'Start with failure', 'A fluent answer can still buy the wrong goods.'],
    ['02', 'Screen alternatives', 'Direct LLM plans and RAG alone do not enforce rules.'],
    ['03', 'Keep the smallest viable core', 'Typed extraction + SQLite + CP-SAT + approval.'],
    ['04', 'Turn misses into tests', 'Calendar boundaries, scope, solver status and API failures.']
  ];
  items.forEach(([n, title, body], i) => {
    const y = 2.05 + i * 1.08;
    circle(s, 0.7, y + 0.02, 0.66, i === 2 ? C.accent1 : C.background2, n, i === 2 ? C.background1 : C.accent1, 18);
    text(s, title, 1.65, y, 5.1, 0.4, 24, C.text1, { bold: true });
    text(s, body, 1.65, y + 0.49, 10.7, 0.39, 20, C.text2);
  });
  note(s, 'Research used a morphological matrix to separate functions and options, mandatory requirements to eliminate unsafe end-to-end concepts, then a Pugh-style screening comparison. This was reasoned architecture selection, not empirical proof that the approach beats competitors. We deferred GraphRAG/multi-agent orchestration because the small relational catalog already supplies exact IDs. Policy-as-code and risk-based testing supplied useful ideas without adding layers for their names. A blind interpretation experiment later showed why typed shape is insufficient: stock checkpoint conventions, guard semantics, and feasibility still need deterministic handling. Earlier notes describe earlier implementation states and must not be read as current capability reports.',
    'research/solution-landscape-and-learning.md §§8–9; research/frameworks-and-differentiation.md §§Review of the three planner notes, FMEA; research/blind-api-model-evaluation.md §§What the baseline revealed; research/solver-status-regression.md',
    'What did you reject? Free-form final plans, RAG as the enforcement layer and generated solver code per rule. What is deferred? A graph until measured entity-linking failures justify it.');
}
{
  const s = slide('The model proposes meaning; code owns execution', 'System boundary');
  const steps = [
    ['1', 'Interpret', 'Message + documents\n→ typed proposal'],
    ['2', 'Ground & validate', 'IDs, units, weeks,\nevidence and data gaps'],
    ['3', 'Solve & check', 'CP-SAT candidate\n→ checker replay'],
    ['4', 'Review & approve', 'Meaning + impact\n→ explicit activation']
  ];
  steps.forEach(([n, title, body], i) => {
    const x = 0.65 + i * 3.06;
    rect(s, x, 2.25, 2.85, 2.67, i === 3 ? C.accent1 : C.background2);
    circle(s, x + 0.22, 2.48, 0.48, i === 3 ? C.accent2 : C.accent1, n,
      i === 3 ? C.text1 : C.background1, 16);
    text(s, title, x + 0.22, 3.18, 2.43, 0.51, 21, i === 3 ? C.background1 : C.text1, { bold: true });
    text(s, body, x + 0.22, 3.97, 2.43, 0.66, 18, i === 3 ? C.background1 : C.text2);
  });
  rect(s, 0.68, 5.37, 11.98, 0.88);
  text(s, 'Unclear → question     Missing fact → data_gap     Unsupported / proven impossible → decline', 0.94, 5.61, 11.45, 0.37, 19, C.text1);
  note(s, 'The Pydantic contract is closed (extra fields forbidden). Scope uses catalog IDs and explicit weeks. Evidence includes exact quote and optional file/location/claimed sender; claimed sender is not verified authority. Deterministic validation checks supported semantics and data references. Generic handlers modify CP-SAT constraints and supported price/lead-time/capacity inputs. solve_rules replays serialized candidate orders through tests/checker.py before a candidate is accepted. The checker recomputes inventory and cost separately from CP-SAT, but compiled rule checks come from our rule compiler: that does not independently prove that language was interpreted correctly. The pending candidate does not change GET /plan. POST /approve publishes the reviewed pending plan; do not describe the existing core approval handler as a fresh solve or production-grade authenticated transaction.',
    'service_skeleton/interpretation.py: StrictModel, Scope, Constraint, DataChange, Evidence, RuleInterpretation; service_skeleton/rule_engine.py: validate_rule, solve_rules, checker_rules; service_skeleton/server.py: _message_result, handle_approve; INTERFACE.md §2',
    'Can the AI write code for a new rule? No. Rules are saved data consumed by prewritten handlers. New semantics require reviewed implementation and tests before a later release.');
}
{
  const s = slide('A rule becomes exact, reviewable arithmetic', 'Concrete core example  /  walkthrough, not a new solver result');
  rect(s, 0.65, 1.99, 12.02, 0.85, C.accent1);
  text(s, '“Keep 30 days of safety stock for Olive Oil 500 ml in Hamburg.”', 0.94, 2.23, 11.4, 0.37, 24, C.background1, { bold: true });
  panel(s, 0.65, 3.18, 5.78, 2.7, 'Typed constraint',
    'kind: end_stock_min   |   operator: >=\nproduct_ids: [17]   |   warehouse_ids: [1]\nvalue: 30   |   unit: days\nsource: exact planner quote', { size: 20 });
  panel(s, 6.76, 3.18, 5.91, 2.7, 'Deterministic meaning',
    '13-week forecast: 5,165 units\nMinimum = ceil(30 × 5,165 ÷ 91)\n= 1,703 units at week end\nStarts when a new order can first arrive', { size: 21 });
  text(s, 'Same saved rule + same data + fixed solver settings → reproducible planning is the requirement', 0.7, 6.17, 11.9, 0.39, 18, C.text2);
  note(s, 'This is a concrete supported authoring example using actual synthetic database facts; it is not a claim that this candidate was solved for this deck. Product 17 is Olive Oil 500 ml, warehouse 1 is Hamburg. Forecast sum is 5,165 and ceil(30×5165/91)=1,703. Only available offer has a three-week lead time, so an order placed in week 1 first arrives in week 4. The compiler applies the safety floor no earlier than the first possible new arrival. The exact threshold should be shown alongside evidence and matched scope. Official ex-01 is the related category example, “Keep 30 days of safety stock for all drinks.” Real candidate impact must come from the solver/checker, never these explanatory calculations. Reproducibility is a requirement and design goal; this deck does not add a cold-replay benchmark.',
    'README.md §§Definitions for Rules, How the Basic Plan Works; data/db.sqlite: Product 17, Warehouse 1, Forecast joined via Retailer.WarehouseId, Supplier_Product(6,17); service_skeleton/rule_engine.py: _constraint_weeks; examples/cases/ex-01.json');
}
{
  const s = slide('Trust means knowing when not to propose', 'Gaps, ambiguity, conflicts and solver limits');
  panel(s, 0.65, 2.06, 5.85, 1.96, 'Missing / ambiguous facts',
    '“Thailand: 45 days; others: 20.”\nWhich stock floor for a multi-sourced product?\nAsk; request a required missing country.', { size: 18 });
  panel(s, 6.82, 2.06, 5.85, 1.96, 'Conflict with an active rule',
    'A new cap may contradict an active floor.\nAsk which rule to retain, replace or narrow.\nNever silently make the last message win.', { size: 18 });
  panel(s, 0.65, 4.33, 5.85, 1.96, 'Search unfinished ≠ impossible',
    'UNKNOWN: no verified plan within budget.\nKeep state unchanged; explain the limit.\nINFEASIBLE is a different solver conclusion.', { size: 18 });
  panel(s, 6.82, 4.33, 5.85, 1.96, 'Clear and supported',
    'Do not ask for unnecessary confirmation.\nCompile, solve, check and propose.\nActivation is still a separate approval.', { size: 18 });
  note(s, 'The Thailand example comes from the official brief: multiple suppliers create a material interpretation issue, and a missing country must not fall into “otherwise” by guesswork. Conflict reasoning must use exact stock semantics: a week-end floor and a cap triggered only on a new arrival are not automatically contradictory just because their numbers differ. Use the combined model and bounded diagnostics. The synthetic status regression verified three assertions: UNKNOWN preserved, no impossible claim for unfinished search, no activation without a plan. It does not prove every infeasibility diagnosis. The API may express a technical inability to apply as decline, but text must explain that this is not proof of impossible business intent.',
    'challenge.pdf pp.2–3; INTERFACE.md §§2,4; research/solver-status-regression.md; service_skeleton/server.py: solver_failure_response, _message_result; service_skeleton/rule_engine.py',
    'Does asking more make it safer? Not always. The benchmark correctly penalizes unnecessary questions on clear, feasible requests. Ask only when missing information changes the interpretation or validity.');
}
startSection('Product extensions — advisory, never silent activation');
{
  const s = slide('“When should I buy Olive Oil in Hamburg?”', 'Product extension  /  scoped scenario facts, not a live inventory feed');
  const facts = [['546', 'starting units'], ['5,165', 'forecast units / 13 weeks'], ['21 + 2', 'lead-time + allowance, days']];
  facts.forEach(([v, d], i) => {
    const x = 0.65 + i * 4.09;
    rect(s, x, 2.05, 3.83, 1.60);
    text(s, v, x + 0.22, 2.16, 3.4, 0.84, 44, C.accent1, { bold: true });
    text(s, d, x + 0.22, 3.06, 3.4, 0.33, 17, C.text2);
  });
  label(s, 'Agnes — deterministic daily estimate', 0.72, 4.09, 11);
  text(s, '“Order by 17 February 2027 to allow 21 days in transit\nplus 2 extra days before an estimated shortage on 12 March.”', 0.72, 4.59, 11.8, 0.98, 28, C.text1, { bold: true });
  text(s, 'Uses recorded starting stock + 3,250 open inbound units + weekly forecasts spread across days.\nAdvice only: this does not change the approved weekly purchase plan.', 0.72, 5.99, 11.8, 0.63, 18, C.text2);
  note(s, 'These numbers were directly recomputed from the supplied database with insights.analyze_product, not supplied by a language model and not from a running approved service state. Scope is product 17/warehouse 1, planning start 4 January 2027. Total forecast/91=56.758… units/day; weekly forecast is spread evenly within each week for the daily shortage estimate, rather than using one flat average for every day. Open receipts total 3,250. buffered_restock returns shortage_date=2027-03-12 and order_by=2027-02-17, with 21-day lead plus two-day allowance. Reference supplier is Castorella Alimentos, MOQ 400, recorded shelf life 540 days. Remaining shelf life per batch is unknown. Date is tied to the invented Q1 scenario, not today. This no-new-orders timing advice is separate from the weekly candidate/approved-plan optimization.',
    'data/db.sqlite: Settings, Product 17, Stock(17,1), Supplier_Product(6,17), Purchase_Order open receipts, Forecast via Retailer; service_skeleton/insights.py: analyze_product, buffered_restock; service_skeleton/server.py: _restock_answer');
}
{
  const s = slide('Translate a stock estimate into shelf-spot equivalents', 'Product extension  /  illustrative policy simulation, not achieved savings');
  panel(s, 0.65, 2.1, 5.0, 3.96, 'Conversation',
    'Planner: “Could that reduce storage?”\n\nAgnes: “Against which baseline—and how many units fit per shelf spot?”\n\nPlanner: “For this item in Hamburg, assume 50 units per spot.”', { size: 22 });
  label(s, 'Hypothetical previous cycle → improved policy', 6.07, 2.18, 6.5);
  text(s, '4,021.46 − 1,963.77', 6.07, 2.95, 6.4, 0.65, 37, C.text1, { bold: true });
  text(s, '= 2,057.69 fewer average week-end units', 6.07, 3.77, 6.4, 0.48, 23, C.accent1, { bold: true });
  text(s, '2,057.69 ÷ 50 ≈ 41.2', 6.07, 4.57, 6.4, 0.61, 37, C.text1, { bold: true });
  text(s, 'estimated shelf-spot equivalents on average', 6.07, 5.35, 6.4, 0.39, 21, C.text2);
  text(s, 'Simulated lost demand: 0 → 0 units.  “50 units/spot” is an illustrative user assumption, not a database fact.', 0.7, 6.35, 11.95, 0.37, 16, C.text2);
  note(s, 'Arithmetic was recomputed from deterministic policy simulation for Olive Oil/Hamburg. Unrounded baseline avg_stock=4021.461538…, improved=1963.769230…; difference=2057.692307…; dividing by the illustrative confirmed packing factor 50 gives 41.153846… equivalents. The 4,021 and 1,964 values are not actual observed stock, not the current approved plan and not a solver-verified candidate comparison. Baseline cycle is 63 days, inferred from eight received orders using median gaps. Both hypothetical weekly policies project zero lost units. A 50-unit spot is an example conversation input scoped to product and warehouse. Average units are not peak capacity, contiguous shelving, physical space released, measured waste reduction or realised financial savings. No rounding should convert the estimate into an integer guarantee.',
    'service_skeleton/insights.py: _history_for, _simulate, analyze_product, methodology; service_skeleton/server.py: _warehouse_space_text, _insight_chat_response; data/db.sqlite: product 17/warehouse 1 history and forecast',
    'Did you actually free 41 shelves? No. This is an average inventory equivalent under an illustrative policy comparison. Site layout, packaging, execution and measurement would be required to establish physical benefit.');
}
{
  const s = slide('Three comparisons—three different claims', 'Keep the baseline visible');
  const rows = [
    ['Approved plan → solver candidate', 'Rule-impact review', 'Checker-valid plan differences; no activation before approval'],
    ['Previous-cycle → improved policy', 'Illustrative stock simulation', 'Hypothetical policy estimate; not an actual optimizer candidate'],
    ['Approved plan → nightly opportunity', 'Rule-checked discovery', 'Current R1: zero qualifying offers; Apply must still recheck any future candidate']
  ];
  rows.forEach(([a, b, c], i) => {
    const y = 2.06 + i * 1.42;
    rect(s, 0.65, y, 12.02, 1.13, i === 2 ? C.accent1 : C.background2);
    text(s, a, 0.92, y + 0.19, 5.48, 0.39, 23, i === 2 ? C.background1 : C.text1, { bold: true });
    text(s, b, 6.72, y + 0.18, 5.53, 0.36, 21, i === 2 ? C.accent2 : C.accent1, { bold: true });
    text(s, c, 0.94, y + 0.68, 11.45, 0.3, 17, i === 2 ? C.background1 : C.text2);
  });
  note(s, 'The biggest presentation risk is conflating these objects. The former row Improve button has been replaced by Nightly stock review and opportunity Apply. Apply rechecks concrete trimmed orders with the deterministic checker, or uses CP-SAT and checker replay for simulated stock-band proposals. The reviewed before/after comparison uses approved and candidate orders, not a hypothetical previous-cycle chart. The earlier baseline/improved chart is a separate illustrative policy simulation with simplified relevant cost excluding order costs and time-varying prices. Nightly discovery now reserves active end-stock floors and pre-checks concrete trims against all active rules before listing. Current full-data R1 has zero qualifying opportunities. The earlier 202/194/38 estimates were invalid raw screens, not approved candidates or current UI offers. Stock bands govern pooled product/warehouse stock, not supplier-specific stock pools. The reference supplier informs lead-time arithmetic, not an exclusive sourcing mandate.',
    'service_skeleton/server.py: run_stock_review, _propose_improvement_locked; service_skeleton/insights.py: analyze_product, build_improvement_rule, build_arrival_cap_rule; frontend/app.js: renderStockDashboard');
}
{
  const s = slide('Nightly opportunities—not nightly rule replacement', 'Implemented extension  /  startup, UI and approval path verified');
  circle(s, 0.76, 2.08, 2.03, C.accent1, '02:00', C.background1, 34);
  text(s, 'Daily, service-local\nOnly while running', 0.7, 4.37, 3.05, 1.05, 22, C.text1, { bold: true });
  panel(s, 3.68, 2.07, 8.98, 2.35, 'Discovery: deterministic per-product / warehouse estimates',
    'Reserve active stock floors; trim backward while preserving weekly sales, MOQ and open orders.\nPre-check concrete orders against all active rules before listing.', { size: 19 });
  text(s, 'Apply', 3.94, 4.72, 1.24, 0.43, 25, C.accent1, { bold: true });
  text(s, '→  Checker rechecks concrete trims\n→  CP-SAT checks simulated stock bands\n→  Explicit approval before activation', 5.35, 4.58, 6.9, 1.5, 23, C.text1, { bold: true });
  text(s, 'No claim that storage is physically freed. No automatic replacement of active rules.', 0.73, 6.43, 11.92, 0.32, 18, C.text2);
  note(s, 'Nightly review is implemented and covered by fast tests and a real tiny-database integration test. Startup review and Chrome previously verified rendering of all 60 rows, but the three initial offers were raw screening errors: the largest approximately 202-unit estimate declined on Apply, and checker inspection found that all three raw trims would breach R1 stock floors. Discovery was corrected to reserve active end-stock floors and pre-check concrete trimmed orders against all active rules before listing. Recomputed full-data R1 now has zero qualifying opportunities. Present that honest no-improvement result; the live R1 plan is unchanged. The worker reviews at startup and at service-local 02:00 daily while running; manual Run review now is available. This is not an external always-on scheduler or guaranteed catch-up. Trimming walks backward from the last planned arrival while preserving each week’s forecast sales, MOQ, open orders and active floors. Proposed caps apply to shared stock at the start of specified arrival weeks after deliveries, not to each day or simply delivery quantity. Apply rechecks concrete trim orders through the deterministic checker; simulated stock-band proposals use CP-SAT plus checker replay. Lower average week-end stock must be confirmed with no increase in product or total forecast lost units. Explicit approval remains mandatory; no automatic active-rule replacement. Stale reviews decline and approval invalidates the cache. A tiny fixture successfully verifies and approves an opportunity, separately from the no-improvement full-data state. No overnight soak or applied full-data savings.',
    'service_skeleton/server.py: _checked_trim_plan, run_stock_review, next_stock_review, nightly_stock_review, _propose_improvement_locked, handle_approve; service_skeleton/insights.py: trim_arrival_estimate, analyze_product, build_arrival_cap_rule; tests/test_insights_backend.py: test_nightly_review_and_apply_recheck_real_plans; not part of INTERFACE.md scoring',
    'Is this Bonus A? Not by itself. Bonus A mines planner override logs for latent rules. This extension searches simulated stock opportunities; we do not claim completion of that bonus track.');
}
startSection('Evidence and demo');
{
  const s = slide('Historical evidence—not a current score', 'Saved 12 December 2026 report  /  supplied examples, not unseen final cases');
  s.addChart(pptx.ChartType.bar, [{ name: 'Historical score', labels: ['Level 1', 'Level 2', 'Level 3', 'Level 4', 'Level 5', 'Long'],
    values: [100, 100, 72.0825, 85.7143, 100, 34] }], {
    x: 0.65, y: 2.10, w: 7.20, h: 3.62, catAxisLabelFontFace: '+mn-lt', valAxisLabelFontFace: '+mn-lt',
    dataLabelFormatCode: '0"%"', showValue: true, dataLabelPosition: 'outEnd',
    dataLabelColor: C.text1, dataLabelBkgrdColor: C.background1, dataLabelFontFace: '+mn-lt', dataLabelFormatCodeSourceLinked: false,
    catAxisLabelFontSize: 15, valAxisLabelFontSize: 12, dataLabelFontSize: 14,
    catAxisLabelColor: C.text2, valAxisLabelColor: C.text2, showTitle: false, showLegend: false,
    catAxisLineShow: false, valAxisLineShow: false, catGridLine: { style: 'none' },
    valGridLine: { color: THEME.colors.accent5, size: 0.6 }, valAxisMinVal: 0, valAxisMaxVal: 120,
    valAxisMajorUnit: 25, valAxisNumFmt: '0"%"', showBorder: false, chartColors: [THEME.colors.accent1],
    invertedColors: [THEME.colors.accent1], showCatName: false, barDir: 'bar', gapSizePct: 70
  });
  panel(s, 8.25, 2.13, 4.43, 3.57, '82.28% historical total',
    '17 supplied cases / 33 turns\n\nLong case: API failures + weak cost quality\n\nNo final-tree rerun in this deck', { size: 22 });
  text(s, 'Separate blind interpretation experiment: 18/27 complete structured checks; no plans, no official cost points.', 0.72, 6.11, 11.9, 0.62, 18, C.text2);
  note(s, 'Exact source is research/full-suite-after-status-fix.json, not challenge-evaluation.json (an older report with a different score). Summary: score .8228, main_score .908, long_score .34; levels 1=3/3,2=7/7,3=2.8833/4,4=6/7,5=2/2,long=3.4/10. Total 33 turns, long case weighted 15% in the official method, not a simple 33-turn mean. Model request failures occur in long turns 5–10 and ex-17; ex-12 turn 3 has an unnecessary question. Long turn 3 had a valid plan at about €329,925 vs €268,329 reference, roughly 23% higher, with degraded service. This report is historical and not tied by this deck to a fresh exact source revision or 4-CPU Docker rerun. Earlier reports have materially different scores and should not be mixed. Separate blind baseline excluded expected answers from model prompts but uses supplied examples, not the hidden final evaluation; 18/27 complete checks, no CP-SAT plans. We are not claiming current generalization, optimum cost or superiority.',
    'research/full-suite-after-status-fix.json: summary, cases; research/blind-api-model-evaluation.md §§Decision results, Extracted rule fidelity; INTERFACE.md §4; research/frameworks-and-differentiation.md §What remains to improve',
    'What is your score now? This deck cannot establish that. Run the unchanged full harness on the frozen Docker build, then report exact revision, resources, timing, failures and per-level score.');
}
{
  const s = slide('What is—and is not—proven', 'Evidence boundaries');
  panel(s, 0.65, 2.09, 5.85, 3.82, 'Supported by inspected artifacts',
    'Typed rules + checker replay + approval gate\nFast Python + dashboard regressions passed\nReal tiny-DB review → Apply → approval\nStale Apply declined; cache invalidated\nCorrected full-data R1: zero qualifying offers', { size: 21 });
  panel(s, 6.82, 2.09, 5.85, 3.82, 'Not established by this deck',
    'Fresh full-model challenge benchmark\nOptimality for every feasible candidate\nProduction identity, concurrency, audit security\nApplied / guaranteed full-data savings\nOvernight soak; optional slow test skipped', { size: 21, fill: C.accent1, color: C.background1 });
  text(s, 'Next: frozen-build full rerun → cost / latency profiling → replay and adversarial tests → planner task validation', 0.7, 6.26, 11.95, 0.5, 18, C.text2);
  note(s, 'Fast Python and dashboard regressions passed, with an optional slow Python test skipped. The real tiny SQLite integration test checks that review does not mutate the plan or stage a proposal, stale Apply declines, fresh Apply verifies a start_stock_max_on_arrival candidate without changing the approved plan, and explicit approval publishes the checked plan and clears the review cache. This is not merely a mocked solver-status test. Corrected full-data discovery now reserves R1 end-stock floors and pre-checks concrete orders against all active rules, producing zero qualifying opportunities on the 60-row R1 snapshot. Earlier approximately 202/194/38 raw trims would breach R1 floors and were rejected, not applied; the largest estimate declined on Apply. Live R1 is unchanged. Be precise about proof: schema shape is not semantic correctness, FEASIBLE is not optimal, and compiler-derived checks do not independently prove the original sentence. No fresh full-model challenge benchmark or overnight soak was run. Identity remains unverified; there is no live ERP/WMS or measured physical-storage benefit.',
    'tests/test_insights_backend.py: test_nightly_review_and_apply_recheck_real_plans; tests/test_dashboard.cjs; service_skeleton/server.py; research/full-suite-after-status-fix.json; README.md §§Quick Start, Data Model');
}
{
  const s = slide('Live demo: show the boundary, then the value', 'Suggested 5–6 minute route  /  solver latency may require a prechecked candidate');
  const items = [
    ['01', 'Teach', 'Propose the scoped safety-stock rule; inspect quote, IDs and stock semantics.'],
    ['02', 'Prove the gate', 'Show the approved plan unchanged; review candidate orders, cost and lost demand.'],
    ['03', 'Approve', 'Explicitly approve; show active rule and updated plan. Then surface a conflict.'],
    ['04', 'Ask about stock', 'Olive Oil / Hamburg: explain dated facts, order deadline and shelf conversion.'],
    ['05', 'Nightly review', 'Run review now → no qualifying improvement on R1; show Apply / Approve on tiny fixture.']
  ];
  items.forEach(([n, title, body], i) => {
    const y = 2.05 + i * 0.86;
    circle(s, 0.72, y, 0.5, C.accent1, n, C.background1, 14);
    text(s, title, 1.48, y, 2.25, 0.44, 23, C.text1, { bold: true });
    text(s, body, 3.83, y - 0.01, 8.56, 0.70, 18, C.text2);
  });
  note(s, 'Before presenting: start the local server using README instructions; verify health and model access privately without showing keys. Do not reset or change the live R1 plan to manufacture an opportunity. Core authoring/approval can be demonstrated in a separate disposable session/database: inspect rule source and scope, show approved plan unchanged before approval, then explicitly approve and inspect active rules. For stock review, the real UI route is Stock & usage > Nightly stock review > Run review now, or the scheduled service-local 02:00 job. The corrected full-data R1 result is zero qualifying opportunities: show that honest no-improvement result and the unchanged R1 plan. Explain why earlier raw estimates were rejected for breaching active stock floors. Do not point to 202/194/38 as current UI offers. In a separately labelled tiny fixture, show Improvement possible + Apply > chat candidate check > explicit Approve; concrete trims are rechecked with the checker, simulated stock bands use CP-SAT plus checker. The fixture integration test confirms successful verification/approval and cache invalidation. The old row Improve button no longer exists. Show the review timestamp and baseline. Apply may decline and is never authorization. The schedule is daily while running, stock projections and arrival caps are weekly, and daily restock advice is a separate estimate. Do not claim a nightly soak or applied full-data savings.',
    'README.md §§Quick Start; INTERFACE.md §2; frontend/app.js: renderStockDashboard, stock-review and stock-apply handlers; service_skeleton/server.py: run_stock_review, _propose_improvement_locked, handle_approve',
    'Demo fallback: use saved evaluation artifacts transparently as historical evidence, not a fabricated recording or result. Ask whether the jury wants the source rule/checker boundary explained while computation runs.');
}
{
  const s = slide('', 'The pitch in one sentence', true);
  text(s, 'A planner can teach it.\nA checker can challenge it.\nOnly a person can approve it.', 0.75, 1.55, 11.8, 2.55, 43, C.background1, { bold: true });
  rect(s, 0.78, 4.75, 11.7, 1.05, C.accent1);
  text(s, 'From scattered policy to an inspectable, checked purchase decision', 1.08, 5.05, 11.05, 0.43, 27, C.background1, { bold: true });
  text(s, 'Nightly discovery extends the workflow. It does not remove the approval boundary.', 0.8, 6.16, 11.7, 0.43, 20, C.accent5);
  note(s, 'Close with the operating boundary, not claims of autonomous procurement. The differentiator is the evidence-to-rule-to-plan review path demonstrated in the prototype. No claim of uniqueness or competitor superiority. We have not replaced the supplied optimizer, made a production procurement system, or measured actual warehouse savings. Invite questions on interpretation, verification, approval and the distinction between core challenge and extensions.',
    'challenge.pdf pp.1–3,6; INTERFACE.md §§2,4; research/frameworks-and-differentiation.md; service_skeleton/server.py: run_stock_review');
}
startSection('Backup — judge Q&A and source map');
{
  const s = slide('Q&A  /  Why use AI—and how far can it extend?', 'Backup 01');
  panel(s, 0.65, 2.12, 5.85, 3.98, 'Why not a form or a RAG chatbot?',
    'AI handles phrasing, email threads and documents.\n\nSQLite supplies exact operational facts.\n\nThe typed compiler and solver enforce meaning; retrieval alone cannot do that.', { size: 23 });
  panel(s, 6.82, 2.12, 5.85, 3.98, 'Can it learn any new concept?',
    'New values and combinations can fit existing typed parts.\n\nNew semantics need code + tests in a later release.\n\nNever generate and execute arbitrary solver code during the final test.', { size: 23 });
  note(s, 'Answer: the LLM is useful at the unstructured boundary; code is preferable for joins, conversions, feasibility and arithmetic. Supported constraint kinds in the inspected implementation are end_stock_min, start_stock_max_on_arrival, order_line_max, aggregate_order_limit and order_multiple. Supported typed rule data changes cover warehouse capacity, supplier price and supplier lead time. Composition permits useful new combinations, but it is not a universal natural-language optimizer. Lot-level expiry, richer dynamic lead-time semantics or a new network flow concept must not be claimed unless explicitly implemented and independently checked. During the test, unsupported concepts should be named honestly, not approximated silently. Ordinary RAG may supply source passages but does not enforce hard constraints.',
    'service_skeleton/interpretation.py: Constraint, DataChange; service_skeleton/rule_engine.py; challenge.pdf p.3; research/solution-landscape-and-learning.md §§8–9');
}
{
  const s = slide('Q&A  /  What does “checked” really mean?', 'Backup 02');
  const vals = [
    ['Schema', 'Known fields and types—not proof the sentence was understood.'],
    ['FEASIBLE / OPTIMAL', 'A valid incumbent / an optimality conclusion within the encoded model.'],
    ['UNKNOWN / INFEASIBLE', 'Search unresolved / proven no solution to that model. Never conflate them.'],
    ['Independent replay', 'Recompute stock, rules and cost from orders; compiler semantics still need tests.']
  ];
  vals.forEach(([a,b],i) => {
    const y = 2.05 + i * 1.02;
    rect(s, 0.67, y, 3.52, 0.76, i === 2 ? C.accent1 : C.background2);
    text(s, a, 0.91, y + 0.17, 3.03, 0.39, 20, i === 2 ? C.background1 : C.accent1, { bold: true });
    text(s, b, 4.62, y - 0.01, 7.91, 0.76, 20, C.text1);
  });
  note(s, 'The independent checker consumes orders, base data and compiled rule checks. It does not trust the model’s returned cost. It independently reconstructs stock and cost rather than reading solver internals, but our compiler emits the rule-check representation as well as solver constraints. A shared translation bug can therefore pass both; supplied expected tests and independently authored regressions remain essential. Fixed settings support repeatability; do not upgrade that into an unmeasured replay guarantee across versions/resources. A feasible solution may be expensive or have high projected shortage because shortage is penalized, not universally prohibited. Inspect service/cost impact before approval. Synthetic status regression passed three checks without OpenAI; it is focused evidence only.',
    'tests/checker.py; service_skeleton/rule_engine.py: checker_rules, solve_rules; planner/planner.py; research/solver-status-regression.md; INTERFACE.md §2');
}
{
  const s = slide('Q&A  /  Is a nightly opportunity an actual saving?', 'Backup 03');
  text(s, '“No qualifying improvement” is an honest demo', 0.72, 2.03, 11.8, 0.64, 29, C.accent1, { bold: true });
  panel(s, 0.67, 3.00, 5.84, 2.92, 'Earlier rejected screening—not offers',
    'Oat Drink / Hamburg: ≈202 average units\nOat Drink / Munich: ≈194 average units\nToothpaste / Munich: ≈38 average units\nAll breach R1 floors; 202 Apply declined', { size: 20, titleSize: 20 });
  panel(s, 6.83, 3.00, 5.84, 2.92, 'Current R1: zero qualifying offers',
    'Floor-aware discovery + all-rule precheck\nConcrete trims → checker recheck\nStock bands → CP-SAT + checker\nExplicit approval; live R1 unchanged', { size: 20, fill: C.accent1, color: C.background1, titleSize: 21 });
  text(s, 'Tiny fixture verifies and approves an opportunity—not full-data savings. No overnight soak or fresh challenge benchmark.', 0.73, 6.24, 11.85, 0.44, 17, C.text2);
  note(s, 'Correction after real full-data validation: earlier raw screening estimates were Oat Drink 1 l / Hamburg approximately 202, Oat Drink 1 l / Munich approximately 194, and Toothpaste 75 ml / Munich approximately 38 fewer average week-end units. The largest declined on Apply. Checker inspection found all three raw trims would breach active R1 stock floors. They are rejected screening history and a guardrail lesson, not current UI offers, valid savings or approved plans. Discovery was fixed to reserve active end-stock floors and pre-check concrete trimmed orders against all active rules before listing. Recomputed full-data R1 now has zero qualifying opportunities and remains unchanged. The tiny fixture separately succeeds at verification and approval. Apply rechecks a concrete trim through the deterministic checker; simulated stock-band proposals go through CP-SAT and checker replay. Lower stock and no increase in product or total forecast lost units are still required, followed by explicit rule approval. The schedule is startup plus service-local 02:00 daily while running, while stock projections and arrival caps are weekly. No full-dataset candidate was approved and there are no applied or guaranteed full-data or physical savings. Startup/UI evidence is not an overnight soak; no fresh full-model challenge benchmark was run.',
    'service_skeleton/insights.py: trim_arrival_estimate, build_arrival_cap_rule; service_skeleton/server.py: run_stock_review, _propose_improvement_locked; tests/test_insights_backend.py: test_nightly_review_and_apply_recheck_real_plans; full-data R1 snapshot screening run, 12 December 2026');
}
{
  const s = slide('Q&A  /  What about cost, latency and the final test?', 'Backup 04');
  panel(s, 0.65, 2.10, 5.85, 3.97, 'What we can cite',
    'Historical full-suite total: 82.28%\nHistorical long-case score: 34%\n\nSeparate blind interpretation study:\n41 responses, about 307 seconds,\n$1.87 estimated combined API usage', { size: 23 });
  panel(s, 6.82, 2.10, 5.85, 3.97, 'What we must not infer',
    'Not a current frozen-build score\nNot unseen final-test performance\nNot end-to-end cost per accepted rule\nNot a reliable p50 / p95 service latency\nNot proof of resource-limit compliance', { size: 23, fill: C.accent1, color: C.background1 });
  note(s, 'The blind study used gpt-6.2-sol medium, 17 supplied cases, 41 sequential interpretation responses; phase 1 design 63.1s and phase 2 interpretation 244.3s. $1.87 is estimated combined cost including design/token/search actions, not a normal rule transaction. It performed no CP-SAT planning and earned no official plan/cost points. Earlier focused long-case runtime was about 2,033 seconds for ten turns—not a current p95 and not per-call proof. The final interface requires readiness in five minutes, most calls in five minutes, /rules in sixty seconds, and 120 minutes to start all cases, on 4 CPUs/6GB. The next valid report should include the exact frozen revision, environment/resources, full 17-case score by level, long case, failures, model usage and per-endpoint timing. We have not run those experiments for this deck.',
    'research/blind-api-model-evaluation.md; research/full-suite-after-status-fix.json; research/frameworks-and-differentiation.md §Current validation note; INTERFACE.md §§1,4',
    'Why the long-case weakness? Multiple-of-100 constraints hurt search quality; later API failures also broke the conversation. Cost, service quality and connectivity need separate diagnosis rather than one accuracy number.');
}
{
  const s = slide('Q&A  /  Is this production-ready? Did you do a bonus?', 'Backup 05');
  panel(s, 0.65, 2.11, 5.85, 3.98, 'Production: prototype, not deployment',
    'Challenge caller identity is unverified.\nDocument senders are evidence, not authority.\n\nAdd authentication, roles, durable revisions,\nstale-candidate protection, transactional\napproval and operational monitoring.', { size: 23 });
  panel(s, 6.82, 2.11, 5.85, 3.98, 'Bonus tracks: do not overclaim',
    'A: infer rules from planner override logs.\nB: news → draft inquiries → prepared replies.\n\nStock conversation and nightly discovery are\nproduct extensions—not proof either official\nbonus track is complete.', { size: 23, fill: C.accent1, color: C.background1 });
  note(s, 'The challenge contract treats POST /approve as approval authority. That is not an identity or authorization system; active rule metadata correctly labels the caller unverified. Do not claim cryptographic provenance, RBAC, safe multi-tenant concurrency or transactional exactly-once approval from this prototype. Production hardening should include version/hash-bound candidates, robust write/rollback behavior, access control and audit retention, plus real data integration and ongoing outcome measurement. Official Bonus B must never send real supplier emails: inquiries are drafts, replies are prepared files. Presence of supplied bonus assets is not team implementation. Nightly stock discovery is not Bonus A because the latter specifically learns latent rules from planner changes.',
    'challenge.pdf p.4; bonus/a_planner_changes/README.md; bonus/b_external_signal/README.md; service_skeleton/interpretation.py SYSTEM_PROMPT; service_skeleton/server.py: handle_approve; INTERFACE.md §§2–3');
}
{
  const s = slide('Source map & presentation contract', 'Backup 06  /  notes carry slide-specific citations');
  const rows = [
    ['Official task & scoring', 'challenge.pdf  •  README.md  •  INTERFACE.md'],
    ['Implementation boundary', 'service_skeleton/{interpretation,rule_engine,server,insights}.py'],
    ['Architecture decisions', 'research/solution-landscape-and-learning.md\nresearch/frameworks-and-differentiation.md'],
    ['Historical evaluations', 'research/full-suite-after-status-fix.json\nresearch/blind-api-model-evaluation.md  •  solver-status-regression.md'],
    ['Scenario arithmetic', 'data/db.sqlite  •  product 17 / warehouse 1  •  Q1 2027'],
    ['Nightly code & tests', 'service_skeleton/{server,insights}.py\ntests/test_insights_backend.py  •  tests/test_dashboard.cjs']
  ];
  rows.forEach(([a,b],i) => {
    const y = 2.04 + i * 0.68;
    text(s, a, 0.73, y, 3.1, 0.46, 20, C.accent1, { bold: true });
    text(s, b, 4.1, y - 0.02, 8.47, 0.55, 16, C.text2);
  });
  rect(s, 0.73, 6.35, 11.88, 0.34, C.background2);
  text(s, 'No fresh app benchmark was run to create this deck. No secrets or live business data are included.', 0.91, 6.39, 11.5, 0.23, 13, C.text2);
  note(s, 'Read challenge.pdf directly using pypdf; inspected README and INTERFACE plus relevant research, saved evaluations, implementation and tests. Scenario timing and shelf-spot arithmetic were recomputed read-only from the SQLite dataset through deterministic insight functions, with no model call or fresh full-data solve for those examples. Nightly floor-aware discovery, concrete-trim checker path and real tiny-database review/Apply/approval test were inspected for this correction. Fast Python and dashboard regressions passed with an optional slow Python test skipped. Commands: .venv/Scripts/python.exe -m unittest discover -s tests -p test_*.py; node --test tests/test_dashboard.cjs. Earlier full-data raw trims were rejected for R1 floor violations; corrected R1 has zero qualifying offers and is unchanged. The deck remains editable with named theme layouts, sections and notes throughout. Keep illustrative policy arithmetic separate from current R1 screening, current implementation tests separate from historical challenge scores, and tiny-database approval separate from full-data savings. No fresh full-model challenge benchmark or overnight soak is claimed.',
    'All paths on this slide are relative to the Spherecast repository. Generated artifact: presentation/agnes-pitch.pptx. Reproducible source: presentation/agnes-pitch.cjs.');
}
async function main() {
  if (pptx._slides.length !== 21) throw new Error(`Expected 21 slides, got ${pptx._slides.length}`);
  await pptx.writeFile({ fileName: OUT });
  const zip = await JSZip.loadAsync(fs.readFileSync(OUT));
  const themePath = 'ppt/theme/theme1.xml';
  const scheme = `<a:clrScheme name="Agnes">` + Object.entries(THEME.colors)
    .map(([k, v]) => `<a:${k}><a:srgbClr val="${v}"/></a:${k}>`).join('') + '</a:clrScheme>';
  zip.file(themePath, (await zip.file(themePath).async('string'))
    .replace(/<a:clrScheme\b[\s\S]*?<\/a:clrScheme>/, scheme));
  for (const name of Object.keys(zip.files)) {
    if (zip.files[name].dir) { delete zip.files[name]; continue; }
    if (!name.endsWith('.xml')) continue;
    const xml = await zip.file(name).async('string');
    if (/<a:srgbClr val="(?![0-9A-Fa-f]{6}")[^"]*"/.test(xml)) throw new Error(`Invalid hex colour in ${name}`);
    if (xml.includes('<c:crossesAt val="autoZero"/>'))
      zip.file(name, xml.replaceAll('<c:crossesAt val="autoZero"/>', '<c:crosses val="autoZero"/>'));
  }
  const notes = Object.keys(zip.files).filter(n => /^ppt\/notesSlides\/notesSlide\d+\.xml$/.test(n));
  if (notes.length !== 21) throw new Error('Speaker notes are missing');
  fs.writeFileSync(OUT, await zip.generateAsync({ type: 'nodebuffer', compression: 'DEFLATE' }));
  console.log(`Created ${OUT} — 21 editable slides, 21 speaker-note parts`);
}
main().catch(e => { console.error(e); process.exit(1); });
