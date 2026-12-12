const state = {
  overview: null,
  rules: [],
  audit: [],
  cases: [],
  documents: [],
  view: ["cockpit", "data", "rules", "documents", "cases", "signals"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "cockpit",
  selectedFiles: [],
  table: "Product",
  offset: 0,
  limit: 100,
  tableResult: null,
  busy: false,
};

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const viewRoot = $("#view");
const messagesRoot = $("#chat-messages");
const money = new Intl.NumberFormat("en-IE", { style: "currency", currency: "EUR", maximumFractionDigits: 0 });
const number = new Intl.NumberFormat("en-US");

function escapeHTML(value) {
  return String(value ?? "").replace(/[&<>"']/g, (char) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
}

async function request(path, options = {}) {
  const response = await fetch(path, { headers: { "Content-Type": "application/json", ...(options.headers || {}) }, ...options });
  const contentType = response.headers.get("content-type") || "";
  const body = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) throw new Error(body?.error || `Request failed (${response.status})`);
  if (body && body.error) throw new Error(body.error);
  return body;
}

function setConnection(online, message = online ? "Local service connected" : "Local service unavailable") {
  const dot = $("#api-dot");
  dot.classList.toggle("online", online);
  dot.classList.toggle("offline", !online);
  $("#api-status").textContent = message;
}

function toast(message) {
  const element = $("#toast");
  element.textContent = message;
  element.classList.add("show");
  window.clearTimeout(toast.timer);
  toast.timer = window.setTimeout(() => element.classList.remove("show"), 2800);
}

function tableLabel(name) {
  return name.replaceAll("_", " ").replace(/([a-z])([A-Z])/g, "$1 $2");
}

function pageHeading(title, description, actions = "") {
  return `<div class="page-heading"><div><h1>${escapeHTML(title)}</h1><p>${escapeHTML(description)}</p></div>${actions ? `<div class="heading-actions">${actions}</div>` : ""}</div>`;
}

function metric(label, value, note, noteClass = "") {
  return `<div class="metric"><div class="metric-label">${escapeHTML(label)}</div><div class="metric-value">${escapeHTML(value)}</div><div class="metric-note ${noteClass}">${escapeHTML(note)}</div></div>`;
}

function dataCount(name) {
  return state.overview?.tables?.[name] ?? 0;
}

function renderCockpit() {
  const overview = state.overview;
  if (!overview) return `<div class="loading">Loading the challenge data and base plan…</div>`;
  const plan = overview.plan || {};
  const allForecast = overview.weekly_demand || [];
  const maxDemand = Math.max(1, ...allForecast.map((item) => item.units));
  const chart = allForecast.map((item) => {
    const height = Math.max(5, Math.round((item.units / maxDemand) * 100));
    return `<div class="demand-week" title="Week ${item.week}: ${number.format(item.units)} forecast units"><div class="demand-bar-wrap"><div class="demand-bar" style="height:${height}%"></div></div><span>W${item.week}</span></div>`;
  }).join("");
  const missing = overview.suppliers_missing_country || [];
  const countryValues = (overview.supplier_countries || []).map((item) => item.country || "Not recorded").join(", ");
  const bonuses = overview.bonus_assets || {};
  return `
    ${pageHeading("Planning cockpit", "A view of the supplied challenge data, the base plan, and the rule-learning workflow Agnes is expected to support.", `<button class="subtle-button" data-action="refresh">Refresh data</button>`)}
    <div class="scope-banner"><span class="scope-marker"></span><div><strong>Core challenge:</strong> a planner gives Agnes a rule in chat or a document. Agnes should represent it as rule data, check it, propose it for approval, then apply it to the plan. Finding new rules from past changes or outside signals is optional bonus work.</div></div>
    <div class="section-title">Base plan <span class="secondary">13-week horizon · supplied SQLite snapshot</span></div>
    <div class="metric-grid">
      ${metric("Estimated total plan cost", money.format(plan.cost || 0), "Calculated from base plan using the supplied checker")}
      ${metric("New order lines", number.format(plan.order_lines || 0), "Base CP-SAT plan")}
      ${metric("Forecast units lost", number.format(plan.lost_sales_units || 0), plan.basic_constraints_valid ? "Base constraints pass" : `${plan.basic_violation_count || 0} base violations`, plan.basic_constraints_valid ? "good" : "")}
      ${metric("Custom rules active", number.format(overview.application?.active_rule_count || 0), "Agnes proposes changes; approval activates them")}
    </div>
    <div class="cockpit-grid">
      <section class="panel"><div class="panel-head"><h2>Forecast demand by week</h2><small>${number.format(allForecast.reduce((sum, item) => sum + item.units, 0))} units in the source forecast</small></div><div class="panel-body"><div class="demand-chart">${chart}</div><div class="chart-caption"><span>Aggregated from retailer forecasts</span><b>Weeks 1–13, 2027</b></div></div></section>
      <section class="panel"><div class="panel-head"><h2>Data quality to review</h2><small>From the supplied database</small></div><div class="panel-body integrity-list">
        <div class="integrity-row"><b>Suppliers missing country</b><span class="${missing.length ? "warning" : ""}">${missing.length ? missing.map((item) => escapeHTML(item.name)).join(", ") : "None found"}</span></div>
        <div class="integrity-row"><b>Country values as stored</b><span>${escapeHTML(countryValues || "No values")}</span></div>
        <div class="integrity-row"><b>Starting stock</b><span>${number.format(overview.stock_units || 0)} units across ${dataCount("Stock")} rows</span></div>
        <div class="integrity-row"><b>Live operations feed</b><span>Not included in this kit</span></div>
      </div></section>
    </div>
    <div class="cockpit-grid">
      <section class="panel"><div class="panel-head"><h2>What happens when a planner teaches Agnes?</h2><small>Core challenge flow</small></div><div class="workflow">
        ${[["1", "Interpret", "Text or file to typed rule data"], ["2", "Check", "Resolve IDs, values, conflicts, gaps"], ["3", "Propose", "Explain the exact rule; wait"], ["4", "Approve", "Planner authorizes this version"], ["5", "Re-plan", "CP-SAT applies and checker verifies"]].map(([n, title, copy]) => `<div class="workflow-step"><span class="workflow-node">${n}</span><b>${title}</b><small>${copy}</small></div>`).join("")}
      </div></section>
      <section class="panel"><div class="panel-head"><h2>Supplied dataset</h2><button class="inline-link" data-view="data">Explore</button></div><div class="panel-body integrity-list">
        <div class="integrity-row"><b>Products / categories</b><span>${dataCount("Product")} / ${(overview.product_categories || []).length}</span></div>
        <div class="integrity-row"><b>Suppliers / offers</b><span>${dataCount("Supplier")} / ${dataCount("Supplier_Product")}</span></div>
        <div class="integrity-row"><b>Forecast / order history</b><span>${number.format(dataCount("Forecast"))} / ${number.format(dataCount("Purchase_Order"))}</span></div>
        <div class="integrity-row"><b>Database access</b><span>Local SQLite, not a supply-chain API</span></div>
      </div></section>
    </div>
    <div class="section-title">Optional signal-discovery inputs <span class="secondary">Available in the kit; not connected to the core service</span></div>
    <div class="signal-grid">
      <div class="signal-card"><span class="signal-state">Bonus A · planner history</span><h3>Past plan suggestions and changes</h3><span class="signal-count">${number.format(bonuses.planner_change_rows || 0)}<small>logged changes</small></span><p>Could be analyzed for repeated behavior and candidate rules. A discovered pattern still needs evidence and planner approval.</p></div>
      <div class="signal-card"><span class="signal-state">Bonus B · external signal</span><h3>News and supplier replies</h3><span class="signal-count">${number.format(bonuses.news_items || 0)}<small>news · ${number.format(bonuses.supplier_replies || 0)} replies</small></span><p>Could extract a temporary supplier constraint from a signal and prepared reply, then propose it for approval.</p></div>
    </div>
    <p class="footer-note">All names and values are synthetic challenge data. The current backend calculates a base plan; it does not yet learn custom rules. Use the Data and Evaluation cases views to inspect inputs.</p>`;
}

function renderData() {
  const tables = Object.keys(state.overview?.tables || {}).sort();
  const options = tables.map((name) => `<option value="${escapeHTML(name)}" ${name === state.table ? "selected" : ""}>${escapeHTML(tableLabel(name))} · ${number.format(dataCount(name))}</option>`).join("");
  const result = state.tableResult;
  const rows = result?.rows || [];
  const query = $("#table-search")?.value?.trim().toLowerCase() || "";
  const filtered = query ? rows.filter((row) => Object.values(row).some((value) => String(value ?? "").toLowerCase().includes(query))) : rows;
  const table = result ? `<div class="table-wrap"><table class="data-table"><thead><tr>${result.columns.map((column) => `<th>${escapeHTML(column)}</th>`).join("")}</tr></thead><tbody>${filtered.length ? filtered.map((row) => `<tr>${result.columns.map((column) => {
    const value = row[column];
    return value === null || value === "" ? `<td class="missing-value">Missing</td>` : `<td>${escapeHTML(value)}</td>`;
  }).join("")}</tr>`).join("") : `<tr><td colspan="${result.columns.length}">No rows match this search.</td></tr>`}</tbody></table></div>` : `<div class="loading">Loading table…</div>`;
  const count = state.overview ? Object.values(state.overview.tables || {}).reduce((sum, value) => sum + value, 0) : 0;
  return `
    ${pageHeading("Data explorer", "Inspect the actual SQLite rows used by the base planner. Missing values are shown explicitly; no live API is involved.")}
    <div class="data-health-grid">
      <div class="health-stat"><b>${Object.keys(state.overview?.tables || {}).length}</b><span>tables in the supplied database</span></div>
      <div class="health-stat"><b>${number.format(count)}</b><span>total rows across the tables</span></div>
      <div class="health-stat"><b>${state.overview?.suppliers_missing_country?.length || 0}</b><span>supplier records with country missing</span></div>
    </div>
    <section class="panel"><div class="panel-head"><h2>Read-only table browser</h2><small>Rows are fetched from the local database</small></div><div class="panel-body">
      <div class="table-toolbar"><div class="table-tools-left"><label class="small-label" for="table-select">Table</label><select class="select" id="table-select">${options}</select><span class="type-pill">READ ONLY</span></div><div class="table-tools-right"><input class="search-input" id="table-search" type="search" placeholder="Filter this page…" aria-label="Filter rows"></div></div>
      ${table}
      <div class="pagination"><span>${result ? `${filtered.length}${query ? ` matching` : " shown"} · ${number.format(result.total)} total` : ""}</span><div class="pagination-actions"><button id="page-prev" ${!result || result.offset <= 0 ? "disabled" : ""}>Previous</button><button id="page-next" ${!result || result.offset + result.limit >= result.total ? "disabled" : ""}>Next</button></div></div>
    </div></section>
    <div class="two-column" style="margin-top:11px">
      <section class="panel"><div class="panel-head"><h2>How to read this data</h2></div><div class="panel-body explanation">This database supplies current products, stock, forecasts, supplier offers, order history, and planning settings. Agnes should use these exact rows to resolve the scope of a planner's rule and to identify missing values. The database does not itself tell Agnes which business policies to apply.</div></section>
      <section class="panel"><div class="panel-head"><h2>Example data gap</h2></div><div class="panel-body explanation">${(state.overview?.suppliers_missing_country || []).map((item) => `<b>${escapeHTML(item.name)}</b> has no country value. A rule scoped to supplier country should surface this instead of guessing.`).join("<br>") || "No supplier country gaps found."}</div></section>
    </div>`;
}

function renderReviewDetails(response) {
  const rule = response?.rule || {};
  const source = rule.source || {};
  const review = rule.review || {};
  const evidence = source.evidence || response?.evidence || [];
  const sourceRows = (source.files || []).map((file) => `<tr><th>Document</th><td>${escapeHTML(file.name)}${file.claimed_date ? ` · ${escapeHTML(file.claimed_date)}` : ""}${file.claimed_sender ? `<br>From ${escapeHTML(file.claimed_sender)} <span class="unverified-pill">unverified</span>` : ""}</td></tr>`).join("");
  const evidenceRows = evidence.map((item) => `<tr><th>Source excerpt</th><td><span class="review-quote">${escapeHTML(item.quote || "")}</span>${item.source ? `<small class="table-subline">${escapeHTML(item.source)}${item.location ? ` · ${escapeHTML(item.location)}` : ""}</small>` : ""}${item.claimed_sender ? `<span class="unverified-pill">sender unverified</span>` : ""}</td></tr>`).join("");
  const dataRows = (review.matched_data || []).map((item) => {
    const groups = [
      item.products?.length ? `Products: ${item.products.join(", ")}${item.product_count > item.products.length ? ` +${item.product_count - item.products.length}` : ""}` : "",
      item.suppliers?.length ? `Suppliers: ${item.suppliers.join(", ")}` : "",
      item.warehouses?.length ? `Warehouses: ${item.warehouses.join(", ")}` : "",
      item.weeks?.length ? `Weeks: ${item.weeks.join(", ")}` : "",
      item.exception || "",
      item.source_explanation || "",
    ].filter(Boolean).join(" · ");
    return `<tr><th>${escapeHTML(item.rule)}<br>${escapeHTML(item.value)} ${escapeHTML(item.unit)}</th><td>${escapeHTML(groups || "No additional scope details")}</td></tr>`;
  }).join("");
  const changeRows = (review.data_changes || []).map((change) => `<tr><th>Data change</th><td>${escapeHTML(change.warehouse_name || "Warehouse")} · ${escapeHTML(change.value)} ${escapeHTML(change.unit)} · weeks ${(change.weeks || []).join(", ")}</td></tr>`).join("");
  const assumptionsRows = (review.assumptions || source.assumptions || []).map((item) => `<tr><th>Assumption</th><td>${escapeHTML(item)}</td></tr>`).join("");
  const validation = review.validation;
  const validationRow = validation ? `<tr><th>Validation</th><td>${validation.planner_feasible ? "Candidate plan is feasible" : "Not feasible"} · ${validation.basic_constraints_valid ? "basic constraints pass" : "basic constraint issue"} · ${validation.active_rules_obeyed ? "active rules pass" : "active rule issue"}</td></tr>` : "";
  const request = review.original_request || source.request_text;
  const requestRow = request ? `<tr><th>Exact request</th><td>${escapeHTML(request)}</td></tr>` : "";
  const requesterRow = source.requested_by ? `<tr><th>Requested by</th><td>${escapeHTML(source.requested_by)} <span class="unverified-pill">unverified</span></td></tr>` : "";
  const approverRow = rule.approved_by ? `<tr><th>Approved by</th><td>${escapeHTML(rule.approved_by)} <span class="unverified-pill">unverified</span></td></tr>` : "";
  const table = [requestRow, requesterRow, approverRow, ...sourceRows, ...evidenceRows, ...dataRows, ...changeRows, ...assumptionsRows, validationRow].filter(Boolean).join("");
  return table ? `<details class="review-details"><summary>Why this suggestion?</summary><div class="review-table-wrap"><table class="review-table"><tbody>${table}</tbody></table></div></details>` : "";
}

function renderImpact(impact) {
  if (!impact) return "";
  const costDelta = impact.cost_delta;
  const salesDelta = impact.lost_sales_delta;
  const formatDelta = (value, formatter) => value === null || value === undefined ? "—" : `${value > 0 ? "+" : ""}${formatter(value)}`;
  return `<div class="impact-grid"><div class="impact-item"><small>Current approved cost</small><b>${impact.before?.cost == null ? "—" : money.format(impact.before.cost)}</b></div><div class="impact-item"><small>Scenario cost</small><b>${impact.after?.cost == null ? "—" : money.format(impact.after.cost)}</b></div><div class="impact-item"><small>Cost change</small><b>${formatDelta(costDelta, (value) => money.format(value))}</b></div><div class="impact-item"><small>Lost-sales change</small><b>${formatDelta(salesDelta, (value) => `${number.format(value)} units`)}</b></div><div class="impact-item"><small>Order-line change</small><b>${formatDelta(impact.order_line_delta, number.format)}</b></div></div>`;
}

function renderRules() {
  const active = state.rules || [];
  const items = active.length ? active.map((rule, index) => `<details class="active-rule"><summary><span><b>${escapeHTML(rule.name || rule.type || `Rule ${index + 1}`)}</b><small>${escapeHTML(rule.description || "")}</small></span><span class="type-pill">ACTIVE</span></summary>${renderReviewDetails({ rule })}</details>`).join("") : `<div class="empty-state"><b>No custom rules are active</b>Send Agnes a policy or planning instruction. It will show its evidence and plan impact before you approve.</div>`;
  const audit = (state.audit || []).slice().reverse().map((entry) => `<div class="list-row"><div class="list-main"><b>${escapeHTML(entry.event)} · ${escapeHTML(entry.rule_name || entry.rule_id || "rule")}</b><small>${escapeHTML(entry.actor || "Actor unavailable")}</small>${entry.request_text ? `<small>${escapeHTML(entry.request_text)}</small>` : ""}</div><span class="type-pill">${escapeHTML(entry.operation || "recorded")}</span></div>`).join("") || `<div class="empty-state compact-empty">No rule actions recorded in this session.</div>`;
  return `
    ${pageHeading("Rules & policies", "Business rules are policy supplied by a planner or extracted from an attached document. The database is context for checking a rule, not a source of policy by itself.")}
    <div class="two-column">
      <section class="panel"><div class="panel-head"><h2>Active rulebook</h2><span class="type-pill">${active.length} ACTIVE</span></div><div class="list-stack">${items}</div></section>
      <section class="panel"><div class="panel-head"><h2>Rule lifecycle</h2><small>What the challenge expects</small></div><div class="panel-body">
        <div class="integrity-list">
          <div class="integrity-row"><b>Source</b><span>Planner message or policy file</span></div>
          <div class="integrity-row"><b>Representation</b><span>Typed rule data, not generated code</span></div>
          <div class="integrity-row"><b>Conflict</b><span>Ask; never silently overwrite</span></div>
          <div class="integrity-row"><b>Replacement</b><span>Only when the planner explicitly says so</span></div>
          <div class="integrity-row"><b>Activation</b><span>Only after explicit approval</span></div>
          <div class="integrity-row"><b>Authority</b><span>Planner assumed; role checks are not in the interface</span></div>
          <div class="integrity-row"><b>Plan</b><span>Lowest cost while obeying active rules</span></div>
        </div>
      </div></section>
    </div>
    <section class="panel" style="margin-top:11px"><div class="panel-head"><h2>Session rule activity</h2><small>Approval identity is unverified by this challenge interface</small></div><div class="list-stack">${audit}</div></section>
    <div class="section-title">Distinguish these three things</div>
    <div class="signal-grid">
      <div class="signal-card"><span class="signal-state">Planner policy</span><h3>What should happen?</h3><p>“Keep 30 days of safety stock for drinks.” The user or authoritative document supplies this rule in the core challenge.</p></div>
      <div class="signal-card"><span class="signal-state">Data / rule validation</span><h3>Can this rule be applied?</h3><p>Resolve products and values, identify missing data, find conflicts, and determine whether the planner can satisfy the rule.</p></div>
      <div class="signal-card"><span class="signal-state">Monitor trigger</span><h3>When should Agnes investigate?</h3><p>“Flag when stock is 8% below plan.” This is a separate monitoring policy and needs incoming operations data.</p></div>
      <div class="signal-card"><span class="signal-state">Rule discovery · bonus</span><h3>Could a new policy be inferred?</h3><p>Analyze historical planner changes or external signals, show evidence, draft a candidate, and ask an authorized person to approve it.</p></div>
    </div>`;
}

function renderDocuments() {
  const docs = state.documents || [];
  const casesFiles = [...new Set((state.cases || []).flatMap((item) => item.files || []))];
  const rows = docs.map((doc) => {
    const ext = (doc.extension || "FILE").replace(".", "").toUpperCase();
    return `<div class="document-row"><span class="document-symbol">${escapeHTML(ext.slice(0,4))}</span><div class="list-main"><b>${escapeHTML(doc.name)}</b><small>${number.format(doc.bytes)} bytes · available as a challenge example</small></div><span class="type-pill">LOCAL</span></div>`;
  }).join("");
  return `
    ${pageHeading("Documents", "The challenge sends file contents to Agnes through the message interface. The AI should extract the relevant clause, retain its source, then check it against the structured data.")}
    <div class="two-column">
      <section class="panel"><div class="panel-head"><h2>Example documents</h2><small>${docs.length} supplied files</small></div><div class="panel-body list-stack">${rows || `<div class="empty-state">No example documents found.</div>`}</div></section>
      <section class="panel"><div class="panel-head"><h2>Document workflow</h2></div><div class="panel-body explanation"><ol><li>Read the uploaded PDF, email, text, or CSV.</li><li>Extract the policy statement and cite its file and location.</li><li>Compare it with current rules and relevant database fields.</li><li>Ask if it is ambiguous or conflicts; report missing data.</li><li>Propose a new or replacement rule and wait for approval.</li></ol><p>The core challenge handles documents as a way rules are supplied. Continuously discovering unseen files is a product extension; this kit gives example files through its test cases.</p></div></section>
    </div>
    <section class="panel" style="margin-top:11px"><div class="panel-head"><h2>Referenced by example cases</h2><small>${casesFiles.length} distinct file names</small></div><div class="panel-body explanation">${casesFiles.map(escapeHTML).join(" · ") || "Example cases currently provide no files."}</div></section>`;
}

function renderCases() {
  const cases = state.cases || [];
  const rows = cases.map((item) => `<div class="list-row"><div class="list-main"><b>${escapeHTML(item.id)} · ${escapeHTML(item.title)}</b><small>Level ${escapeHTML(item.level)} · ${item.turn_count} turn${item.turn_count === 1 ? "" : "s"}${item.files?.length ? ` · ${item.files.length} file reference${item.files.length === 1 ? "" : "s"}` : ""}</small><small class="case-prompt">${escapeHTML(item.first_message)}</small></div><button class="subtle-button" data-use-message="${escapeHTML(item.first_message)}">Load prompt</button></div>`).join("");
  return `
    ${pageHeading("Evaluation cases", "These are the supplied conversations used to check whether Agnes interprets, validates, and applies rules correctly.", `<button class="subtle-button" data-action="refresh">Refresh cases</button>`)}
    <div class="scope-banner"><span class="scope-marker"></span><div><strong>Important:</strong> these cases are example inputs and expected behaviors, not an interface for discovering policies. The final test uses unseen wording and cases. This view does not run the scorer.</div></div>
    <section class="panel" style="margin-top:12px"><div class="panel-head"><h2>Starter evaluation set</h2><small>${cases.length} cases · levels 1–5</small></div><div class="list-stack">${rows || `<div class="empty-state">No cases found.</div>`}</div></section>
    <p class="footer-note">Load prompt places the first example message into the Agnes composer. Send it to see the typed proposal, evidence, and plan impact before approval.</p>`;
}

function renderSignals() {
  const bonus = state.overview?.bonus_assets || {};
  return `
    ${pageHeading("Signal discovery", "Optional work beyond the core challenge: infer candidate policies from observed planner behavior or outside operational signals.")}
    <div class="scope-banner"><span class="scope-marker"></span><div><strong>Not active in the current app.</strong> The kit includes signal data, but the service does not yet process it. Candidate rules must remain proposals and require approval.</div></div>
    <div class="signal-grid" style="margin-top:12px">
      <section class="signal-card"><span class="signal-state">Bonus A · historical behavior</span><h3>Find rules nobody wrote down</h3><span class="signal-count">${number.format(bonus.planner_change_rows || 0)}<small>history rows</small></span><p>Compare the plan suggestions with planner edits. Find recurring patterns, quantify how often they occur, identify exceptions, and draft a candidate rule with the supporting examples.</p><div class="type-pill">Requires evidence + approval</div></section>
      <section class="signal-card"><span class="signal-state">Bonus B · external event</span><h3>From a signal to a temporary constraint</h3><span class="signal-count">${number.format(bonus.news_items || 0)}<small>news items · ${number.format(bonus.supplier_replies || 0)} supplier replies</small></span><p>Connect an event to affected products/suppliers, read prepared supplier replies, extract limits, and offer a scoped rule for review. The challenge says inquiries are drafts, not sent.</p><div class="type-pill">Prepared offline inputs</div></section>
    </div>
    <section class="panel" style="margin-top:12px"><div class="panel-head"><h2>Safe discovery loop</h2><small>Do not turn correlation into policy automatically</small></div><div class="workflow">
      ${[["1", "Observe", "New file, history edit, or signal"], ["2", "Compare", "Find a repeatable, scoped deviation"], ["3", "Explain", "Show evidence and alternatives"], ["4", "Simulate", "Check rule conflicts, feasibility, cost"], ["5", "Approve", "Authorized planner accepts or edits"]].map(([n, title, copy]) => `<div class="workflow-step"><span class="workflow-node">${n}</span><b>${title}</b><small>${copy}</small></div>`).join("")}
    </div></section>`;
}

function render() {
  const titles = { cockpit: "Cockpit", data: "Data", rules: "Rules & policies", documents: "Documents", cases: "Evaluation cases", signals: "Signal discovery" };
  $("#top-title").textContent = titles[state.view] || "Cockpit";
  $("#rule-count-nav").textContent = String(state.rules.length);
  $$(".nav-item[data-view]").forEach((button) => button.classList.toggle("active", button.dataset.view === state.view));
  const renderers = { cockpit: renderCockpit, data: renderData, rules: renderRules, documents: renderDocuments, cases: renderCases, signals: renderSignals };
  viewRoot.innerHTML = (renderers[state.view] || renderCockpit)();
  bindViewActions();
  if (state.view === "data" && !state.tableResult) loadTable();
}

function setView(view) {
  state.view = view;
  history.replaceState(null, "", `#${view}`);
  if (view === "data") {
    state.tableResult = null;
    state.offset = 0;
  }
  render();
  $(".view-content").scrollTop = 0;
}

$("#chat-toggle")?.addEventListener("click", () => {
  const panel = $(".assistant-panel");
  const open = panel.classList.toggle("open");
  $("#chat-toggle").setAttribute("aria-expanded", String(open));
});

function bindViewActions() {
  $$("[data-view]", viewRoot).forEach((button) => button.addEventListener("click", () => setView(button.dataset.view)));
  $("[data-action='refresh']", viewRoot)?.addEventListener("click", refreshAll);
  $("#table-select", viewRoot)?.addEventListener("change", (event) => {
    state.table = event.target.value;
    state.offset = 0;
    state.tableResult = null;
    render();
  });
  $("#table-search", viewRoot)?.addEventListener("input", () => {
    const currentScroll = $(".table-wrap", viewRoot)?.scrollTop || 0;
    render();
    $(".table-wrap", viewRoot).scrollTop = currentScroll;
    $("#table-search", viewRoot).focus();
    const input = $("#table-search", viewRoot);
    input.setSelectionRange(input.value.length, input.value.length);
  });
  $("#page-prev", viewRoot)?.addEventListener("click", () => changePage(-state.limit));
  $("#page-next", viewRoot)?.addEventListener("click", () => changePage(state.limit));
  $$("[data-use-message]", viewRoot).forEach((button) => button.addEventListener("click", () => {
    $("#chat-input").value = button.dataset.useMessage;
    $("#chat-input").focus();
    toast("Prompt loaded into Agnes. Send it to review a rule proposal.");
  }));
}

async function changePage(delta) {
  state.offset = Math.max(0, state.offset + delta);
  state.tableResult = null;
  render();
  await loadTable();
}

async function loadTable() {
  if (state.busy) return;
  try {
    state.tableResult = await request(`/data/table?name=${encodeURIComponent(state.table)}&offset=${state.offset}&limit=${state.limit}`);
    render();
  } catch (error) {
    state.tableResult = { columns: ["Error"], rows: [{ Error: error.message }], total: 0, offset: 0, limit: 100 };
    render();
  }
}

async function refreshAll() {
  try {
    const [overview, rules, cases, documents] = await Promise.all([
      request("/data/overview"), request("/rules"), request("/cases"), request("/documents"),
    ]);
    state.overview = overview;
    state.rules = rules.rules || [];
    state.audit = rules.audit || [];
    state.cases = cases.cases || [];
    state.documents = documents.documents || [];
    setConnection(true, "Local service connected");
    render();
    toast("Challenge data refreshed.");
  } catch (error) {
    setConnection(false, "Local service unavailable");
    viewRoot.innerHTML = `<div class="error-panel"><b>Could not load the challenge workspace.</b><br>${escapeHTML(error.message)}<br><br>Start the Python service and refresh this page.</div>`;
  }
}

function addMessage(role, text, response = null, files = []) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role === "user" ? "user-message" : "assistant-message"}`;
  if (role === "assistant") {
    const operation = response?.rule?.operation || response?.rule?.review?.operation || "add";
    const approveLabel = operation === "remove" ? "Approve removal" : operation === "replace" ? "Approve replacement" : "Approve rule";
    wrapper.innerHTML = `<div class="message-avatar"><span class="agnes-orb"></span></div><div class="message-body"><div class="message-name">Agnes <span>NOW</span></div><p>${escapeHTML(text)}</p>${response ? `<span class="response-type ${escapeHTML(response.type)}">${escapeHTML(response.type.replaceAll("_", " "))}</span>` : ""}${files.length ? `<div class="message-files">Files: ${files.map((file) => escapeHTML(file.name)).join(", ")}</div>` : ""}${renderImpact(response?.impact)}${renderReviewDetails(response)}<div class="message-meta">${response?.type === "decline" ? "No plan changes made" : response?.type === "scenario" ? "Temporary preview · not active" : "Planner interface identity unverified"}</div>${response?.type === "proposal" ? `<div class="approve-inline"><button class="primary-button approve-message">${approveLabel}</button><small>Plan stays unchanged until approval.</small></div>` : ""}${response?.type === "scenario" ? `<div class="approve-inline"><button class="primary-button propose-scenario">Propose this rule</button><small>Then approve it to change the active plan.</small></div>` : ""}</div>`;
    $(".approve-message", wrapper)?.addEventListener("click", async (event) => {
      event.currentTarget.disabled = true;
      event.currentTarget.textContent = "Applying…";
      try {
        const plan = await request("/approve", { method: "POST", body: "{}" });
        await refreshAll();
        addMessage("assistant", plan.explanation || "The approved rule was applied.", { type: "proposal" });
        toast("Approved. The planner returned an updated plan.");
      } catch (error) {
        event.currentTarget.disabled = false;
        event.currentTarget.textContent = "Approve rule";
        toast(error.message);
      }
      render();
    });
    $(".propose-scenario", wrapper)?.addEventListener("click", async (event) => {
      event.currentTarget.disabled = true;
      try {
        const proposal = await request("/scenario/propose", { method: "POST", body: JSON.stringify({ scenario_id: response.scenario_id }) });
        $("#mode-select").value = "propose";
        addMessage("assistant", proposal.text || "This scenario is now waiting for approval.", proposal);
      } catch (error) {
        event.currentTarget.disabled = false;
        toast(error.message);
      }
    });
  } else {
    wrapper.innerHTML = `<div class="message-body"><p>${escapeHTML(text)}</p>${files.length ? `<div class="message-files">${files.map((file) => escapeHTML(file.name)).join(", ")}</div>` : ""}</div>`;
  }
  messagesRoot.append(wrapper);
  messagesRoot.scrollTop = messagesRoot.scrollHeight;
}

function readAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({ name: file.name, content_base64: String(reader.result).split(",")[1] || "" });
    reader.onerror = () => reject(new Error(`Could not read ${file.name}`));
    reader.readAsDataURL(file);
  });
}

async function sendChat(event) {
  event?.preventDefault();
  if (state.busy) return;
  const input = $("#chat-input");
  const text = input.value.trim();
  const mode = $("#mode-select").value;
  const selected = [...$("#file-input").files];
  if (!text && selected.length === 0) return;
  state.busy = true;
  $(".send-button").disabled = true;
  input.value = "";
  $("#file-label").textContent = "Attach file";
  addMessage("user", text || "Please review the attached file.", null, selected);
  try {
    const files = await Promise.all(selected.map(readAsBase64));
    const response = await request(mode === "preview" ? "/scenario" : "/message", { method: "POST", body: JSON.stringify({ text, files }) });
    addMessage("assistant", response.text || "The service returned no message.", response);
    if (response.type === "proposal" || response.type === "scenario") {
      const currentRules = await request("/rules");
      state.rules = currentRules.rules || [];
      state.audit = currentRules.audit || [];
      $("#rule-count-nav").textContent = String(state.rules.length);
    }
  } catch (error) {
    addMessage("assistant", `I could not send that request: ${error.message}`);
  } finally {
    state.busy = false;
    $(".send-button").disabled = false;
    $("#file-input").value = "";
    input.focus();
  }
}

async function resetConversation() {
  try {
    await request("/reset", { method: "POST", body: "{}" });
    messagesRoot.innerHTML = `<div class="message assistant-message"><div class="message-avatar"><span class="agnes-orb"></span></div><div class="message-body"><div class="message-name">Agnes <span>NOW</span></div><p>New challenge session started. Send a planning request or attach a policy; I’ll show the rule and plan impact before approval.</p><div class="message-meta">Local challenge workspace</div></div></div>`;
    await refreshAll();
  } catch (error) {
    toast(error.message);
  }
}

$$('.nav-item[data-view]').forEach((button) => button.addEventListener("click", () => setView(button.dataset.view)));
$("#chat-form").addEventListener("submit", sendChat);
$("#chat-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) sendChat(event);
});
$("#file-input").addEventListener("change", (event) => {
  const files = [...event.target.files];
  $("#file-label").textContent = files.length ? `${files.length} file${files.length === 1 ? "" : "s"} selected` : "Attach file";
});
$("#clear-chat").addEventListener("click", resetConversation);
$$('.suggestion').forEach((button) => button.addEventListener("click", () => {
  $("#chat-input").value = button.dataset.prompt;
  $("#chat-input").focus();
}));

refreshAll();
