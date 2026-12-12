const state = {
  overview: null,
  rules: [],
  audit: [],
  documents: [],
  insights: null,
  stockSearch: "",
  stockWarehouse: "all",
  stockStatus: "all",
  stockSelected: null,
  stockProposal: null,
  stockOfferDraft: null,
  stockQuestionKey: null,
  insightConversation: false,
  shelfSpotQuestion: false,
  stockBusy: false,
  stockReviewBusy: false,
  stockError: "",
  view: ["stock", "cockpit", "data", "rules", "documents", "signals", "connectors", "inventory"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "stock",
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

function stockKey(row) {
  return `${row.product.id}:${row.warehouse.id}`;
}

function stockStatus(status) {
  return ({ stockout: "Stockout risk", low: "Low cover", excess: "Excess", healthy: "On track", incomplete: "Needs data" })[status] || "Review";
}

function formatValue(value, suffix = "") {
  return value === null || value === undefined || !Number.isFinite(Number(value))
    ? "—" : `${number.format(value)}${suffix}`;
}

function orderDeadline(parameters) {
  const estimate = parameters.buffered_restock;
  if (!estimate) return "—";
  if (estimate.too_late) return "Ask about faster delivery";
  return estimate.order_by || "No order needed";
}

function rackPace(parameters) {
  if (parameters.daily_use == null) return "Demand not recorded";
  return `${formatValue(parameters.daily_use)} units/day`;
}

function matchesProduct(query, id, text) {
  const match = query.match(/^#?(\d+)$/);
  return match ? String(id) === match[1] : text.toLowerCase().includes(query);
}

function stockChart(row) {
  const candidate = state.stockProposal?.key === stockKey(row) ? state.stockProposal.response.candidate_analysis : null;
  const candidateSeries = candidate?.simulation?.series || [];
  const series = (row.simulation?.series || []).map((point) => ({
    ...point,
    candidate_ending: candidateSeries.find((item) => item.week === point.week)?.current_ending,
  }));
  if (!series.length) return `<div class="stock-chart-empty">Complete the missing data to compare projected stock paths.</div>`;
  const lines = [
    ...(row.methodology?.current_plan_available === false ? [] : [{ key: "current_ending", label: "Current approved plan", className: "current" }]),
    { key: "baseline_ending", label: "Previous-cycle estimate", className: "baseline" },
    candidate ? { key: "candidate_ending", label: "Candidate plan · pending", className: "candidate" }
      : { key: "improved_ending", label: "Suggested policy estimate", className: "suggested" },
  ].filter((line) => series.some((point) => point[line.key] !== null && point[line.key] !== undefined));
  if (!lines.length) return `<div class="stock-chart-empty">Stock projections are unavailable with the current inputs.</div>`;
  const max = Math.max(1, ...series.flatMap((point) => lines.map((line) => Number(point[line.key]) || 0)));
  const x = (index) => 56 + index * 650 / Math.max(1, series.length - 1);
  const y = (value) => 157 - Math.max(0, Number(value) || 0) / max * 132;
  const paths = lines.map((line) => `<polyline class="stock-line ${line.className}" points="${series.map((point, index) => `${x(index).toFixed(1)},${y(point[line.key]).toFixed(1)}`).join(" ")}"/>`).join("");
  const ticks = series.map((point, index) => (index === 0 || index === series.length - 1 || index % 3 === 0)
    ? `<text x="${x(index)}" y="180" text-anchor="middle">W${escapeHTML(point.week)}</text>` : "").join("");
  const rows = series.map((point) => `<tr><td>Week ${escapeHTML(point.week)}</td>${lines.map((line) => `<td>${formatValue(point[line.key])}</td>`).join("")}</tr>`).join("");
  return `<div class="stock-legend">${lines.map((line) => `<span><i class="${line.className}"></i>${line.label}</span>`).join("")}</div>
    <svg class="stock-chart" viewBox="0 0 730 190" role="img" aria-label="Projected end-of-week stock. Exact values follow in the table.">
      <line class="chart-gridline" x1="56" y1="25" x2="706" y2="25"/><line class="chart-gridline" x1="56" y1="91" x2="706" y2="91"/><line class="chart-gridline" x1="56" y1="157" x2="706" y2="157"/>
      <text x="48" y="29" text-anchor="end">${escapeHTML(number.format(Math.round(max)))}</text><text x="48" y="95" text-anchor="end">${escapeHTML(number.format(Math.round(max / 2)))}</text><text x="48" y="161" text-anchor="end">0</text>${paths}${ticks}
    </svg>
    <details class="chart-data"><summary>View weekly stock values</summary><div class="table-wrap"><table class="data-table"><thead><tr><th>Week</th>${lines.map((line) => `<th>${line.label}</th>`).join("")}</tr></thead><tbody>${rows}</tbody></table></div></details>`;
}

function stockComparison(row) {
  const comparison = row.comparison;
  if (!comparison) return "";
  const fields = [
    ["Order frequency", "order_count", " orders / 13 weeks"],
    ["Average warehouse capacity used", "avg_stock", " units"],
    ["Estimated stagnant stock", "stagnant_units", " units"],
    ["Shelf clearance", "clearance_rate", "%"],
    ["Stockout weeks", "stockout_weeks", " weeks"],
    ["Lost demand", "lost_units", " units"],
  ];
  const value = (entry, side, key, suffix) => {
    const n = entry?.[side];
    return n == null ? "—" : `${number.format(key === "clearance_rate" ? Math.round(n * 100) : Math.round(n))}${suffix}`;
  };
  return `<div class="comparison-head"><h3>Estimated policy comparison</h3><p>Previous-cycle estimate versus a simulated suggestion—not measured results or a guarantee. The simulation is not the solver's candidate plan. Both use the supplied forecast.${row.methodology?.baseline_cycle_source ? ` Previous-cycle basis: ${escapeHTML(row.methodology.baseline_cycle_source)}.` : ""}</p></div>
    <div class="table-wrap"><table class="data-table comparison-table"><thead><tr><th>Measure</th><th>Previous cycle · estimate</th><th>Suggested · estimate</th></tr></thead><tbody>${fields.map(([label, key, suffix]) => `<tr><th scope="row">${label}</th><td>${value(comparison[key], "before", key, suffix)}</td><td>${value(comparison[key], "after", key, suffix)}</td></tr>`).join("")}</tbody></table></div>`;
}

function stockCandidateComparison(row, candidate) {
  const before = row.simulation?.current;
  const after = candidate?.simulation?.current;
  if (!before || !after || row.methodology?.current_plan_available === false) return "";
  const fields = [
    ["Order frequency", "order_count", " orders / 13 weeks"],
    ["Average warehouse capacity used", "avg_stock", " units"],
    ["Estimated stagnant stock", "stagnant_units", " units"],
    ["Shelf clearance", "clearance_rate", "%"],
    ["Stockout weeks", "stockout_weeks", " weeks"],
    ["Lost demand", "lost_units", " units"],
  ];
  const value = (data, key, suffix) => data[key] == null ? "—"
    : `${number.format(Math.round(data[key] * (key === "clearance_rate" ? 100 : 1)))}${suffix}`;
  return `<div class="comparison-head"><h3>Approved plan vs. candidate</h3><p>Forecast-based impact of the verified candidate. It is not active yet.</p>${capacityChange(before.avg_stock, after.avg_stock)}</div>
    <div class="table-wrap"><table class="data-table comparison-table"><thead><tr><th>Measure</th><th>Approved plan</th><th>Candidate plan · pending</th></tr></thead><tbody>${fields.map(([label, key, suffix]) => `<tr><th scope="row">${label}</th><td>${value(before, key, suffix)}</td><td>${value(after, key, suffix)}</td></tr>`).join("")}</tbody></table></div>`;
}

function capacityChange(before, after) {
  if (before == null || after == null) return "";
  const units = Math.round(before - after);
  const change = units === 0 ? "No material change in average capacity used."
    : `${number.format(Math.abs(units))} units of warehouse capacity ${units > 0 ? "freed" : "used in addition"} on average.`;
  return `<p><strong>${change}</strong> Ask Agnes to convert units to shelf spots using this product’s units per spot.</p>`;
}

function estimateSpace(opportunity) {
  const units = formatValue(opportunity.storage_units);
  const spots = opportunity.units_per_shelf_spot
    ? ` · ${formatValue(Number((opportunity.storage_units / opportunity.units_per_shelf_spot).toFixed(1)))} shelf-spot equivalents`
    : "";
  return `≈ ${units} fewer units held on average${spots}`;
}

const offerSteps = [
  { key: "supplier_id", label: "Which supplier offers this product?", type: "supplier" },
  { key: "price", label: "What is the unit price in euros?", type: "price" },
  { key: "lead_time_weeks", label: "What is the lead time in weeks?", type: "whole" },
  { key: "min_order_quantity", label: "What is the minimum order quantity?", type: "whole" },
];

function stockDataForm(row, missing) {
  if (!missing) return "";
  if (missing.submittable === false) return `<div class="stock-data-gap"><h3>One detail needed</h3><p>${escapeHTML(missing.question)}</p><small>This detail must be updated in the source data before a rule can be proposed.</small></div>`;
  const isOffer = missing.field === "offers";
  const key = stockKey(row);
  if (isOffer && state.stockOfferDraft?.key !== key) state.stockOfferDraft = { key, step: 0 };
  const draft = state.stockOfferDraft;
  const step = isOffer ? offerSteps[draft.step] : null;
  const question = step ? step.label : missing.question;
  const label = step?.label || `${missing.label}${missing.supplier_name ? ` · ${missing.supplier_name}` : ""}`;
  const saved = step ? draft[step.key] ?? "" : "";
  const input = step?.type === "supplier"
    ? `<select id="stock-data-value" required><option value="">Choose a supplier</option>${(missing.suppliers || []).map((supplier) => `<option value="${escapeHTML(supplier.id)}" ${String(saved) === String(supplier.id) ? "selected" : ""}>${escapeHTML(supplier.name)}</option>`).join("")}</select>`
    : `<input id="stock-data-value" type="number" min="${["stock", "forecast"].includes(missing.field) ? "0" : step?.type === "price" ? "0.01" : "1"}" step="${step?.type === "price" ? "0.01" : "1"}" value="${escapeHTML(saved)}" required inputmode="${step?.type === "price" ? "decimal" : "numeric"}">`;
  const button = isOffer && draft.step < offerSteps.length - 1 ? "Next detail" : "Save detail";
  return `<div class="stock-data-gap"><h3>One detail needed${isOffer ? ` · ${draft.step + 1} of ${offerSteps.length}` : ""}</h3><p>${escapeHTML(question)}</p><form id="stock-data-form"><label for="stock-data-value">${escapeHTML(label)}</label><div class="stock-form-row">${input}${isOffer && draft.step ? `<button class="subtle-button" id="stock-data-back" type="button">Back</button>` : ""}<button class="primary-button" type="submit" ${state.stockBusy ? "disabled" : ""}>${state.stockBusy ? "Checking…" : button}</button></div><small>Details are checked before being applied to the plan.</small></form></div>`;
}

function stockDetail(row) {
  const p = row.parameters || {};
  const missing = row.missing?.[0];
  const rules = row.active_rule_names || [];
  const stockKnown = (row.requirements || []).find((item) => item.field === "stock")?.ok !== false;
  const demandKnown = (row.requirements || []).find((item) => item.field === "forecast")?.ok !== false;
  const proposal = state.stockProposal && state.stockProposal.key === stockKey(row) ? state.stockProposal.response : null;
  const estimate = state.insights?.nightly_review?.opportunities?.[stockKey(row)];
  const requirements = (row.requirements || []).map((item) => `<span class="requirement ${item.ok ? "is-ready" : item.blocking ? "is-missing" : "is-optional"}">${escapeHTML(item.label)}: ${item.ok ? "available" : item.blocking ? "missing" : "limited"}</span>`).join("");
  const dataForm = stockDataForm(row, missing);
  return `<section class="panel stock-detail" id="stock-detail" tabindex="-1">
    <div class="stock-detail-head"><div><span class="stock-detail-location">${escapeHTML(row.warehouse.name)}</span><h2>${escapeHTML(row.product.name)}</h2><p>${escapeHTML(row.status_reason || "")}</p></div><span class="stock-status ${escapeHTML(row.status)}">${stockStatus(row.status)}</span></div>
    <div class="stock-parameters">
      <div><span>On hand</span><b>${stockKnown ? formatValue(p.stock_now, " units") : "Missing"}</b></div>
      <div><span>Average daily demand forecast</span><b>${rackPace(p)}</b>${p.stock_now > 0 && p.daily_use != null ? `<small>Daily demand is about ${formatValue(Number((100 * p.daily_use / p.stock_now).toFixed(1)))}% of the recorded count</small>` : ""}</div>
      <div><span>Days of supply</span><b>${stockKnown && demandKnown ? formatValue(p.cover_days, " days") : "—"}</b></div>
      <div><span>Order by · includes 2-day buffer</span><b>${escapeHTML(orderDeadline(p))}</b></div>
      <div><span>Next scheduled arrival</span><b>${escapeHTML(p.next_scheduled_restock_date || "None recorded")}</b></div>
    </div>
    <details class="stock-technical"><summary>Supplier and ordering details</summary>
    <div class="stock-parameters">
      <div><span>Simulated policy arrival</span><b>${escapeHTML(p.next_arrival_date || "Not predicted")}</b></div>
      <div><span>Supplier lead time</span><b>${formatValue(p.lead_time_weeks, " weeks")}</b></div>
      <div><span>Minimum order</span><b>${formatValue(p.minimum_order_quantity, " units")}</b></div>
      <div><span>Shelf life</span><b>${p.shelf_life_days > 0 ? formatValue(p.shelf_life_days, " days") : "Missing"}</b></div>
      <div><span>Open inbound</span><b>${formatValue(p.open_inbound, " units")}</b></div>
      <div><span>Suggested reorder point</span><b>${formatValue(p.reorder_point_units, " units")}</b></div>
      <div><span>Suggested order size</span><b>${formatValue(p.suggested_order_qty, " units")}</b></div>
    </div>
    </details>
    <div class="stock-rule"><b>Current stock rules</b><span>${rules.length ? rules.map(escapeHTML).join(" · ") : "No custom stock rule; approved base plan applies."}</span></div>
    <div class="stock-rule stock-rule-actions"><button type="button" class="primary-button" id="ask-stock-timing">Ask when to order</button>
    ${stockKnown ? `<details class="stock-adjust"><summary>Update stock count</summary><form id="stock-count-form"><label for="stock-count">Units counted at the planning start</label><div class="stock-form-row"><input id="stock-count" type="number" min="0" step="1" value="${escapeHTML(p.stock_now ?? "")}" required><button type="submit" class="subtle-button" ${state.stockBusy || state.busy ? "disabled" : ""}>Save count</button></div><small>We’ll check the plan and refresh this view once saved.</small></form></details>` : ""}</div>
    <div class="stock-detail-content">${state.stockBusy ? `<div class="stock-progress" role="status">Checking the planning model… This can take several minutes.</div>` : ""}${row.methodology?.data_status ? `<div class="stock-data-gap"><p>${escapeHTML(row.methodology.data_status)}</p></div>` : ""}${dataForm}
      ${estimate ? `<div class="stock-recommendation">
        <b>Nightly review · about ${formatValue(estimate.storage_units)} units of storage could be freed</b>
        <p>${estimate.arrival_caps ? "Agnes found surplus it could trim from planned arrivals." : "A demand-based stock band uses less stock in the simulation."} Forecast lost units: ${formatValue(estimate.current_lost_units)} now → ${formatValue(estimate.estimated_lost_units)} estimated. ${estimate.previous_cycle_delta == null ? "" : `Against the simulated previous cycle: ${formatValue(Math.abs(estimate.previous_cycle_delta))} ${estimate.previous_cycle_delta >= 0 ? "fewer" : "more"} units held on average.`}</p>
        <p>Apply asks Agnes to ${estimate.arrival_caps ? "recheck the adjusted orders" : "solve and check the stock-band proposal"} against all active rules before showing the comparison for approval.</p>
      </div>` : ""}
      <details class="requirements stock-technical"><summary>Data used in this estimate</summary><div>${requirements || "No input details available."}</div></details>
      ${row.warnings?.length ? `<details class="stock-warnings"><summary>Optional data limitations (${row.warnings.length})</summary><ul>${row.warnings.map((item) => `<li>${escapeHTML(item.question)}</li>`).join("")}</ul></details>` : ""}
      <div class="chart-heading"><div><h3>How stock changes week by week</h3><p>Forecast units left at the end of each week</p></div></div>
      ${stockChart(row)}
      ${proposal ? stockCandidateComparison(row, proposal.candidate_analysis) : ""}
      ${row.comparison ? `<details class="stock-technical"><summary>Compare ordering approaches</summary>${stockComparison(row)}</details>` : ""}
      <p class="stock-method">Clearance is forecast sales divided by available units; stagnant stock is an excess-above-target proxy, not measured shelf age. Predictions use the planning snapshot and supplied forecast.</p>
      ${row.recommendation && !missing ? `<details class="stock-technical"><summary>What-if replenishment scenario</summary><p>${escapeHTML(row.recommendation)}</p></details>` : ""}
      ${p.forecast_reserve_units != null && !estimate?.arrival_caps ? `<details class="chart-data"><summary>How Agnes calculated the stock band</summary>
        <p>Forecast use = ${formatValue(p.total_demand)} units ÷ ${formatValue(row.methodology?.horizon_weeks * 7)} days.
        The safety buffer starts with ${formatValue(p.forecast_reserve_units)} units for demand uncertainty plus ${formatValue(p.delay_reserve_units)} units for a two-day delivery delay, capped at 20% of shelf-life demand.
        The reorder point adds forecast use during the reference supplier’s lead time. The stock band applies to ${escapeHTML(row.product.name)} in ${escapeHTML(row.warehouse.name)} across suppliers.</p>
      </details>` : ""}
      ${proposal ? `<div class="stock-proposal"><span class="response-type proposal">Pending approval</span><h3>Review the proposed rule</h3><p>${escapeHTML(proposal.text)}</p>${renderImpact(proposal.impact)}${renderReviewDetails(proposal)}<button class="primary-button" id="approve-stock-rule" ${state.stockBusy ? "disabled" : ""}>${state.stockBusy ? "Applying…" : "Approve rule"}</button><small>Nothing changes until approval.</small></div>` : ""}
      ${state.stockError ? `<div class="stock-error" role="alert">${escapeHTML(state.stockError)}</div>` : ""}
    </div>
  </section>`;
}

function historicalStockExample(rows) {
  let best = null;
  for (const row of rows) {
    const { baseline, current } = row.simulation || {};
    if (row.parameters?.inferred_cycle_days == null || row.methodology?.current_plan_available !== true
      || baseline?.avg_stock == null || current?.avg_stock == null
      || baseline.lost_units == null || current.lost_units == null || current.lost_units > baseline.lost_units) continue;
    const difference = Math.round(baseline.avg_stock - current.avg_stock);
    if (difference > (best?.difference || 0)) best = { row, difference };
  }
  return best;
}

function renderStock() {
  const insights = state.insights;
  if (!insights) return `<div class="loading">Loading product and warehouse analysis…</div>`;
  if (insights.error) return `<div class="error-panel"><b>Stock analysis is unavailable.</b><br>${escapeHTML(insights.error)}<br>Check the service and refresh.</div>`;
  const all = insights.products || [];
  const review = insights.nightly_review;
  const opportunities = review?.opportunities || {};
  const warehouses = [...new Set(all.map((row) => row.warehouse.name))].sort();
  const query = state.stockSearch.trim().toLowerCase();
  const rows = all.filter((row) => matchesProduct(query, row.product.id, `${row.product.name} ${row.product.category || ""} ${row.warehouse.name}`)
    && (state.stockWarehouse === "all" || row.warehouse.name === state.stockWarehouse)
    && (state.stockStatus === "all" || (state.stockStatus === "opportunity" && Boolean(opportunities[stockKey(row)]))
      || (state.stockStatus === "low-supply" && ["stockout", "low"].includes(row.status))
      || (state.stockStatus === "risk" ? ["stockout", "low", "excess"].includes(row.status) : row.status === state.stockStatus)));
  const selected = rows.find((row) => stockKey(row) === state.stockSelected) || rows[0];
  state.stockSelected = selected ? stockKey(selected) : null;
  const summary = insights.summary || {};
  const opportunityCount = Object.keys(opportunities).length;
  const historyExample = review && historicalStockExample(all);
  return `${pageHeading("Stock & replenishment", "Review on-hand inventory, forecast demand, and replenishment timing.", `<button class="subtle-button" data-action="refresh">Refresh stock</button>`)}
    <section class="panel stock-review" aria-label="Nightly stock review">
      <div><b>Inventory review</b><p>${review ? `Checked ${escapeHTML(new Date(review.reviewed_at).toLocaleString())}` : "Reviews run nightly or on demand."}</p></div>
      <button class="subtle-button" data-action="stock-review" ${state.stockReviewBusy || state.stockBusy || state.busy ? "disabled" : ""}>${state.stockReviewBusy ? "Checking…" : "Run review now"}</button>
      ${review ? `<div class="stock-review-summary">
        <strong>${opportunityCount ? `${opportunityCount} possible ${opportunityCount === 1 ? "improvement" : "improvements"}` : "Keep the current plan for now"}</strong>
        <p>${opportunityCount ? "The review found ways to hold less stock without increasing projected shortages. Check each candidate before applying it." : "The review did not verify a storage cut that meets your approved rules and maintains forecast availability."}</p>
        ${summary.stockout_risk ? `<p><button type="button" class="inline-link" data-action="review-low-stock">${formatValue(summary.stockout_risk)} stock ${summary.stockout_risk === 1 ? "record" : "records"} may run low</button>. Review delivery timing.</p>` : ""}
        ${historyExample ? `<p>Compared with a replay of its past ordering pattern, ${escapeHTML(historyExample.row.product.name)} in ${escapeHTML(historyExample.row.warehouse.name)} is projected to hold about ${formatValue(historyExample.difference)} fewer units on average with no increase in forecast shortages.</p>` : ""}
        <details><summary>What the review compared</summary>
          <p>Agnes checks whether smaller deliveries or a revised stock range could free space without increasing forecast shortages. It checks arrival limits against your approved rules before listing them.</p>
          <p>When order history is available, both the current plan and the past ordering pattern are compared using the same demand forecast.</p>
        </details>
      </div>` : ""}
    </section>
    ${insights.has_pending_data ? `<div class="stock-data-gap"><b>Some submitted details are awaiting verification.</b><p>Complete the remaining missing inputs before those details can be applied to the plan.</p></div>` : ""}
    ${insights.plan_status === "unavailable" ? `<div class="stock-data-gap"><b>No verified plan is available.</b><p>Complete the missing source data before a candidate plan can be checked.</p></div>` : ""}
    <div class="stock-summary" aria-label="Stock analysis summary"><span><b>${formatValue(summary.products)}</b> stock records</span><span><b>${formatValue(summary.stockout_risk)}</b> may run low</span><span><b>${formatValue(summary.excess)}</b> have extra stock</span><span><b>${formatValue(summary.incomplete)}</b> need a detail</span></div>
    <section class="panel stock-list"><div class="panel-head"><h2>Products &amp; warehouses</h2><small>${rows.length} of ${all.length} rows</small></div>
      <div class="stock-toolbar"><label><span class="sr-only">Search products by name or ID</span><input id="stock-search" class="search-input" type="search" value="${escapeHTML(state.stockSearch)}" placeholder="Search name or #ID"></label>
      <label><span class="sr-only">Filter by warehouse</span><select id="stock-warehouse" class="select"><option value="all">All warehouses</option>${warehouses.map((name) => `<option value="${escapeHTML(name)}" ${state.stockWarehouse === name ? "selected" : ""}>${escapeHTML(name)}</option>`).join("")}</select></label>
      <label><span class="sr-only">Filter by status</span><select id="stock-status" class="select"><option value="all" ${state.stockStatus === "all" ? "selected" : ""}>All statuses</option><option value="opportunity" ${state.stockStatus === "opportunity" ? "selected" : ""}>Improvement possible</option><option value="low-supply" ${state.stockStatus === "low-supply" ? "selected" : ""}>Low supply or stockout risk</option><option value="risk" ${state.stockStatus === "risk" ? "selected" : ""}>Needs attention</option><option value="incomplete" ${state.stockStatus === "incomplete" ? "selected" : ""}>Needs data</option><option value="healthy" ${state.stockStatus === "healthy" ? "selected" : ""}>On track</option></select></label></div>
      <div class="table-wrap stock-table-wrap"><table class="data-table stock-table"><thead><tr><th>Product</th><th>On hand</th><th>Forecast demand / day</th><th>Days of supply</th><th>Order by</th><th>Next step</th></tr></thead><tbody>
      ${rows.map((row) => {
        const p = row.parameters || {};
        const key = stockKey(row);
        const stockMissing = (row.requirements || []).find((item) => item.field === "stock")?.ok === false;
        const forecastMissing = (row.requirements || []).find((item) => item.field === "forecast")?.ok === false;
        const missing = row.missing?.[0];
        const blocked = !missing && (row.methodology?.draft_pending || insights.plan_status === "unavailable");
        const action = missing ? (missing.submittable === false ? "View missing data" : "Submit data") : "Awaiting data";
        const opportunity = opportunities[key];
        const disabled = state.stockBusy || state.busy || state.stockReviewBusy || blocked;
        const rowActions = missing || blocked
          ? `<button class="subtle-button stock-action" data-stock-action="${key}" ${disabled ? "disabled" : ""}>${action}</button>`
          : opportunity ? `<div class="stock-opportunity">
              <button class="subtle-button" data-stock-select="${key}">Improvement possible</button>
              <button class="primary-button" data-stock-apply="${key}" aria-label="Apply opportunity for ${escapeHTML(row.product.name)} in ${escapeHTML(row.warehouse.name)}" ${disabled ? "disabled" : ""}>Apply</button>
              <small>${estimateSpace(opportunity)}</small>
            </div>` : ["low", "stockout", "excess"].includes(row.status)
              ? `<button type="button" class="subtle-button" data-stock-select="${key}">${row.status === "excess" ? "Review excess stock" : "Check delivery timing"}</button>`
              : `<span class="stock-no-opportunity">${review ? "Keep current plan" : "Awaiting review"}</span>`;
        return `<tr class="${selected && stockKey(selected) === key ? "is-selected" : ""}">
          <td><button class="stock-product" data-stock-select="${key}"><b>${escapeHTML(row.product.name)} <span class="product-id">#${escapeHTML(row.product.id)}</span></b><small>${escapeHTML(row.warehouse.name)} · ${escapeHTML(row.product.category || "Uncategorized")} · ${stockStatus(row.status)}</small><small class="stock-mobile-pace">${rackPace(p)}${p.cover_days == null ? "" : ` · ${formatValue(p.cover_days, " days of supply")}`}</small></button></td>
          <td>${stockMissing ? "Missing" : formatValue(p.stock_now)}</td>
          <td>${forecastMissing ? "Missing" : rackPace(p)}</td>
          <td>${stockMissing || forecastMissing ? "—" : formatValue(p.cover_days, " d")}</td>
          <td>${escapeHTML(orderDeadline(p))}</td>
          <td>${rowActions}</td>
        </tr>`;
      }).join("") || `<tr><td colspan="6" class="stock-empty">No products match these filters. Try another search or warehouse.</td></tr>`}
      </tbody></table></div></section>
    ${selected ? stockDetail(selected) : `<div class="empty-state"><b>No product data available</b>Load products and forecasts to begin.</div>`}
    <p class="stock-disclaimer">Daily demand is forecast, not live rack readings. Days of supply equals on-hand units divided by average daily demand. Order dates allow two extra days for delivery delays.</p>`;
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
  const month = overview.next_month_cost;
  return `
    ${pageHeading("Planning cockpit", "See what the current purchasing plan is expected to cost.", `<button class="subtle-button" data-action="refresh">Refresh data</button>`)}
    <section class="panel month-cost"><div class="panel-head"><h2>Next month’s projected cost${month ? ` · ${escapeHTML(month.month)}` : ""}</h2></div>
      <div class="panel-body">${month?.total != null ? `<strong>${money.format(month.total)}</strong><p>Purchases ${money.format(month.purchase)} · Ordering ${money.format(month.order_fees)} · Storage ${money.format(month.storage)} · Shortages ${money.format(month.shortage)}</p><small>Forecast-based estimate for ${month.weeks} covered weeks, counted by week start. Shortage costs are estimated losses, not cash spending.</small>` : "<p>The available plan does not cover next month.</p>"}</div>
    </section>
    <div class="section-title">Current plan <span class="secondary">Planning horizon</span></div>
    <div class="metric-grid">
      ${metric("Estimated total plan cost", money.format(plan.cost || 0), "Across all covered weeks")}
      ${metric("Planned order lines", number.format(plan.order_lines || 0), "Across all covered weeks")}
      ${metric("Demand we may not cover", number.format(plan.lost_sales_units || 0), "Forecast units")}
      ${metric("Custom rules active", number.format(overview.application?.active_rule_count || 0), "Agnes proposes changes; approval activates them")}
    </div>
    <div class="cockpit-grid">
      <section class="panel"><div class="panel-head"><h2>Forecast demand by week</h2><small>${number.format(allForecast.reduce((sum, item) => sum + item.units, 0))} units in the source forecast</small></div><div class="panel-body"><div class="demand-chart">${chart}</div><div class="chart-caption"><span>Aggregated from retailer forecasts</span><b>Weeks 1–13, 2027</b></div></div></section>
      <section class="panel"><div class="panel-head"><h2>Data quality to review</h2><small>From the supplied database</small></div><div class="panel-body integrity-list">
        <div class="integrity-row"><b>Suppliers missing country</b><span class="${missing.length ? "warning" : ""}">${missing.length ? missing.map((item) => escapeHTML(item.name)).join(", ") : "None found"}</span></div>
        <div class="integrity-row"><b>Country values as stored</b><span>${escapeHTML(countryValues || "No values")}</span></div>
        <div class="integrity-row"><b>Starting stock</b><span>${number.format(overview.stock_units || 0)} units across ${dataCount("Stock")} rows</span></div>
      </div></section>
    </div>
`;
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
  const changeRows = (review.data_changes || []).map((change) => `<tr><th>Data change</th><td>${escapeHTML([change.warehouse_name, change.supplier_name, change.product_name].filter(Boolean).join(" · ") || "Data")} · ${escapeHTML((change.operation || "set").replaceAll("_", " "))} ${escapeHTML(change.value)} ${escapeHTML(change.unit)} · weeks ${(change.weeks || []).join(", ") || "all"}</td></tr>`).join("");
  const assumptionsRows = (review.assumptions || source.assumptions || []).map((item) => `<tr><th>Assumption</th><td>${escapeHTML(item)}</td></tr>`).join("");
  const validation = review.validation;
  const validationRow = validation ? `<tr><th>Validation</th><td>${validation.planner_feasible ? "Candidate plan is feasible" : "Not feasible"} · ${validation.basic_constraints_valid ? "basic constraints pass" : "basic constraint issue"} · ${validation.active_rules_obeyed ? "active rules pass" : "active rule issue"}</td></tr>` : "";
  const request = review.original_request || source.request_text;
  const requestRow = request ? `<tr><th>Exact request</th><td>${escapeHTML(request)}</td></tr>` : "";
  const requesterRow = source.requested_by ? `<tr><th>Requested by</th><td>${escapeHTML(source.requested_by)} <span class="unverified-pill">unverified</span></td></tr>` : "";
  const approverRow = rule.approved_by ? `<tr><th>Approved by</th><td>${escapeHTML(rule.approved_by)} <span class="unverified-pill">unverified</span></td></tr>` : "";
  const space = review.space_comparison;
  const capacityRow = space ? `<tr><th>Capacity at approval</th><td>${capacityChange(space.before?.avg_stock, space.after?.avg_stock)}</td></tr>` : "";
  const table = [requestRow, requesterRow, approverRow, capacityRow, ...sourceRows, ...evidenceRows, ...dataRows, ...changeRows, ...assumptionsRows, validationRow].filter(Boolean).join("");
  return table ? `<details class="review-details"><summary>Why this suggestion?</summary><div class="review-table-wrap"><table class="review-table"><tbody>${table}</tbody></table></div></details>` : "";
}

function renderImpact(impact) {
  if (!impact) return "";
  const costDelta = impact.cost_delta;
  const salesDelta = impact.lost_sales_delta;
  const formatDelta = (value, formatter) => value === null || value === undefined ? "—" : `${value > 0 ? "+" : ""}${formatter(value)}`;
  return `<div class="impact-grid"><div class="impact-item"><small>Current approved cost</small><b>${impact.before?.cost == null ? "—" : money.format(impact.before.cost)}</b></div><div class="impact-item"><small>Scenario cost</small><b>${impact.after?.cost == null ? "—" : money.format(impact.after.cost)}</b></div><div class="impact-item"><small>Cost change</small><b>${formatDelta(costDelta, (value) => money.format(value))}</b></div><div class="impact-item"><small>Lost-sales change</small><b>${formatDelta(salesDelta, (value) => `${number.format(value)} units`)}</b></div><div class="impact-item"><small>Order-line change</small><b>${formatDelta(impact.order_line_delta, number.format)}</b></div></div>`;
}

function productPolicies(row, offers) {
  const includes = (scope, key, id) => (!scope[key]?.length || scope[key].includes(id))
    && !scope[`exclude_${key}`]?.includes(id);
  return state.rules.flatMap((rule) => {
    const constraints = (rule.constraints || []).filter(({ scope = {} }) =>
      includes(scope, "product_ids", row.product.id) && includes(scope, "warehouse_ids", row.warehouse.id)
      && ((!scope.supplier_ids?.length && !scope.exclude_supplier_ids?.length)
        || offers.some((offer) => includes(scope, "supplier_ids", offer.SupplierId))));
    const changes = (rule.data_changes || []).filter((change) =>
      (change.product_id == null || change.product_id === row.product.id)
      && (change.warehouse_id == null || change.warehouse_id === row.warehouse.id));
    return constraints.length || changes.length ? [{ rule, constraints, changes }] : [];
  });
}

function renderRules() {
  const heading = pageHeading("Rules & policies", "Choose a product to see the rules at each warehouse.");
  if (!state.insights || !state.ruleCatalog) return `${heading}<p class="loading">Loading product rules…</p>`;
  if (state.insights.error || state.ruleCatalog.error) return `${heading}<p class="error-panel">Product rules couldn’t load. <button class="subtle-button" data-action="refresh">Try again</button></p>`;
  const products = new Map();
  for (const row of state.insights.products) {
    if (!products.has(row.product.id)) products.set(row.product.id, []);
    products.get(row.product.id).push(row);
  }
  const labels = {
    end_stock_min: "Keep at least", start_stock_max_on_arrival: "Maximum stock when an order arrives:",
    order_line_max: "Maximum per order line:", aggregate_order_limit: "Total order limit:", order_multiple: "Order in multiples of",
  };
  const supplierNames = (ids) => (ids || []).map((id) => state.ruleCatalog.suppliers[id] || `Supplier ${id}`).join(", ");
  const timing = (weeks) => weeks?.length ? ` · weeks ${weeks.join(", ")}` : "";
  const items = [...products.values()].sort((a, b) => a[0].product.name.localeCompare(b[0].product.name)).map((rows) => {
    const { id, name, category } = rows[0].product;
    const offers = state.ruleCatalog.offers.filter((offer) => offer.ProductId === id);
    const locations = rows.map((row) => ({ row, policies: productPolicies(row, offers) }));
    const count = new Set(locations.flatMap(({ policies }) => policies.map(({ rule }) => rule.id))).size;
    return `<details class="product-policy" data-product-id="${escapeHTML(id)}" data-rule-search="${escapeHTML(`${name} ${category || ""} ${rows.map((row) => row.warehouse.name).join(" ")}`)}">
      <summary><span><b>${escapeHTML(name)} <span class="product-id">#${escapeHTML(id)}</span></b><small>${escapeHTML(category || "")}</small></span><small>${count ? `${count} approved ${count === 1 ? "rule" : "rules"}` : "Standard rules"}</small></summary>
      ${locations.map(({ row, policies }) => `<section class="product-policy-location">
        <h3>${escapeHTML(row.warehouse.name)}</h3>
        ${policies.length ? `<ul>${policies.map(({ rule, constraints, changes }) => `<li><b>${escapeHTML(rule.name || rule.id)}</b>
          <ul>${constraints.map((item) => {
            const scope = item.scope || {};
            const suppliers = supplierNames(scope.supplier_ids);
            const excluded = supplierNames(scope.exclude_supplier_ids);
            const unit = item.kind === "aggregate_order_limit" ? ({ orders: "orders", spend: "euros" }[item.measure] || item.unit) : item.unit;
            const comparison = item.kind === "aggregate_order_limit" ? (item.operator === ">=" ? "at least " : "at most ") : "";
            if (item.kind === "order_line_max" && item.value === 0) {
              return `<li>No orders${suppliers ? ` from ${escapeHTML(suppliers)}` : ""}${excluded ? ` · except ${escapeHTML(excluded)}` : ""}${escapeHTML(timing(scope.weeks))}${item.exception_stock_below_days != null ? ` · unless stock falls below ${escapeHTML(item.exception_stock_below_days)} days` : ""}</li>`;
            }
            return `<li>${labels[item.kind] || "Order rule:"} ${comparison}${escapeHTML(item.value)} ${escapeHTML(unit || "units")}${item.kind === "aggregate_order_limit" ? " across all matching orders" : ""}${escapeHTML(timing(scope.weeks))}${suppliers ? ` · ${escapeHTML(suppliers)}` : ""}${excluded ? ` · except ${escapeHTML(excluded)}` : ""}${item.exception_stock_below_days != null ? ` · exception below ${escapeHTML(item.exception_stock_below_days)} days of stock` : ""}</li>`;
          }).join("")}${changes.map((change) => `<li>${escapeHTML(change.kind.replaceAll("_", " "))} · ${escapeHTML((change.operation || "set").replaceAll("_", " "))} ${escapeHTML(change.value)} ${escapeHTML(change.unit || "")}${change.supplier_id != null ? ` · ${escapeHTML(supplierNames([change.supplier_id]))}` : ""}${escapeHTML(timing(change.weeks))}</li>`).join("")}</ul>
          ${renderReviewDetails({ rule })}</li>`).join("")}</ul>` : `<p>Standard planning rules apply here.${row.parameters?.supplier ? ` Reference supplier: ${escapeHTML(row.parameters.supplier)}${row.parameters.minimum_order_quantity > 0 ? ` · minimum order ${formatValue(row.parameters.minimum_order_quantity, " units")}` : ""}${row.parameters.lead_time_weeks != null ? ` · ${formatValue(row.parameters.lead_time_weeks, " weeks")} to deliver` : ""}.` : ""}</p>`}
      </section>`).join("")}
    </details>`;
  }).join("");
  const audit = state.audit.slice().reverse().map((entry) => `<li>${escapeHTML(entry.event)} · ${escapeHTML(entry.rule_name || entry.rule_id || "Rule")}</li>`).join("");
  return `${heading}
    <details class="panel policy-defaults"><summary>Standard rules for every product</summary>
      <p>Order from available suppliers, allow their delivery time, meet their minimum order size, and keep stock within warehouse capacity. Approved rules add requirements where needed.</p>
    </details>
    <section class="panel policy-list" aria-label="Product rules">
      <div class="policy-toolbar"><label for="rule-product-search">Find a product</label><input type="search" id="rule-product-search" class="search-input" placeholder="Search name or #ID"></div>
      <p id="rule-empty" class="empty-state" ${items ? "hidden" : ""}>No products match your search.</p>
      ${items}
    </section>
    ${audit ? `<details class="panel policy-defaults"><summary>Rule history</summary><ul>${audit}</ul></details>` : ""}`;
}

function renderDocuments() {
  const docs = state.documents || [];
  const rows = docs.map((doc) => {
    const ext = (doc.extension || "FILE").replace(".", "").toUpperCase();
    return `<div class="document-row"><span class="document-symbol">${escapeHTML(ext.slice(0,4))}</span><div class="list-main"><b>${escapeHTML(doc.name)}</b><small>${number.format(doc.bytes)} bytes · available as a challenge example</small></div><span class="type-pill">LOCAL</span></div>`;
  }).join("");
  return `
    ${pageHeading("Documents", "Add notes, supplier agreements, schedules, or policies to a conversation.", `<button class="primary-button" data-action="attach">Add notes or files</button>`)}
    <div class="two-column">
      <section class="panel"><div class="panel-head"><h2>Example documents</h2><small>${docs.length} supplied files</small></div><div class="panel-body list-stack">${rows || `<div class="empty-state">No example documents found.</div>`}</div></section>
      <section class="panel"><div class="panel-head"><h2>What happens next</h2></div><div class="panel-body explanation"><p>Agnes reads your attachment, checks the relevant clause against the current plan, and shows the original wording alongside any proposed change.</p></div></section>
    </div>`;
}

function renderConnectors() {
  const data = state.inventory;
  return `${pageHeading("Connectors", "Bring in stock counts from a spreadsheet or an inventory system.")}
    <section class="panel operations-panel"><h2>Upload inventory counts</h2>
      <p>${data?.received_at ? `Latest snapshot: ${escapeHTML(new Date(data.received_at).toLocaleString())}` : "No inventory snapshot received yet."}</p>
      <form id="inventory-import"><label for="inventory-csv">Inventory CSV</label><input id="inventory-csv" type="file" accept=".csv,text/csv" required><button type="submit" class="primary-button">Import counts</button></form>
      <p>Columns: <code>product_id, warehouse_id, on_hand, reorder_at</code>. The reorder threshold is optional.</p>
      <a class="inline-link" download="inventory-template.csv" href="data:text/csv,product_id%2Cwarehouse_id%2Con_hand%2Creorder_at%0A">Download template</a>
    </section>
    <details class="panel operations-panel"><summary>Connect an inventory system by API</summary>
      <p>${data?.api_configured ? "API access is enabled." : "API access is off. Set INVENTORY_CONNECTOR_TOKEN on the server and restart to enable it."}</p>
      <p>Send a JSON snapshot to <code>POST /connectors/feed</code> with a bearer token. Read released requests from <code>GET /connectors/orders</code>.</p>
    </details>`;
}

function signalChart(weeks, orders) {
  const points = weeks.map(({ week, demand, current_arrivals, current_ending }) => ({
    week, demand, arrivals: current_arrivals, ending: current_ending,
    ordered: orders.reduce((sum, order) => sum + (order.OrderWeek === week ? order.Quantity : 0), 0),
  }));
  const max = Math.max(1, ...points.flatMap(({ demand, ordered, arrivals, ending }) => [demand || 0, ordered, arrivals || 0, ending || 0]));
  const step = 688 / points.length;
  const x = (i) => 65 + (i + 0.5) * step;
  const y = (value) => 188 - 154 * value / max;
  const line = (key, style) => points.every((point) => point[key] != null)
    ? `<polyline class="${style}" points="${points.map((point, i) => `${x(i)},${y(point[key])}`).join(" ")}"/>` : "";
  const demandLine = line("demand", "signal-demand");
  const stockLine = line("ending", "signal-stock");
  const arrivals = points.some((point) => point.arrivals != null);
  return `<div class="stock-legend"><span><i class="signal-legend-orders"></i>Orders placed</span>${arrivals ? `<span><i class="signal-legend-receipts"></i>Expected receipts</span>` : ""}${demandLine ? `<span><i class="signal-legend-demand"></i>Demand forecast</span>` : ""}${stockLine ? `<span><i class="signal-legend-stock"></i>End-of-week stock</span>` : ""}</div>
    <div class="signal-plot"><svg class="stock-chart signal-chart" viewBox="0 0 770 221" role="img" aria-label="Orders, receipts, forecast demand and projected stock by week">
      ${[0, 0.5, 1].map((tick) => `<line class="chart-gridline" x1="65" x2="753" y1="${y(max * tick)}" y2="${y(max * tick)}"/><text x="57" y="${y(max * tick) + 4}" text-anchor="end">${formatValue(Math.round(max * tick))}</text>`).join("")}
      ${points.map((point, i) => `<rect x="${x(i) - step / 3}" y="${y(point.ordered)}" width="${step / 3}" height="${188 - y(point.ordered)}" class="signal-order"><title>Week ${point.week}: ${formatValue(point.ordered)} units ordered</title></rect>${point.arrivals != null ? `<rect x="${x(i)}" y="${y(point.arrivals)}" width="${step / 3}" height="${188 - y(point.arrivals)}" class="signal-receipt"><title>Week ${point.week}: ${formatValue(point.arrivals)} units received</title></rect>` : ""}<text x="${x(i)}" y="210" text-anchor="middle">W${point.week}</text>`).join("")}${demandLine}${stockLine}
    </svg></div>`;
}

function renderScheduleAdvice(advice) {
  if (!advice?.options.length) return "";
  return `<div class="reply-table-wrap"><table class="reply-table"><thead><tr><th scope="col">Order in</th><th scope="col">Receiving workload</th><th scope="col">Availability and rules</th></tr></thead>
    <tbody>${advice.options.map((option) => `<tr><th scope="row">Week ${formatValue(option.week)}${option.week === advice.selected_week ? " · Selected" : option.week === advice.recommended_week ? " · Recommended" : ""}</th>
      <td>${option.receiving?.map((receipt) => `${escapeHTML(receipt.warehouse)}, week ${formatValue(receipt.week)}: ${formatValue(receipt.already_scheduled)} already due + ${formatValue(receipt.added)} moved`).join("<br>") || "—"}</td>
      <td>${escapeHTML(option.reason)}</td></tr>`).join("")}</tbody></table></div>`;
}

function renderSignals() {
  const heading = pageHeading("Signal discovery", "Compare forecast demand and planned purchase orders by product and destination warehouse.", `<button class="subtle-button" data-action="refresh">Refresh plan</button>`);
  const rows = state.insights?.products || [];
  if (!rows.length) return `${heading}<p>No product plan available.</p>`;
  const products = [...new Map(rows.map((row) => [row.product.id, row.product])).values()]
    .sort((a, b) => a.name.localeCompare(b.name));
  const product = products.find((item) => item.id === state.signalProduct) || products[0];
  const locations = rows.filter((row) => row.product.id === product.id);
  const row = locations.find((item) => item.warehouse.id === state.signalWarehouse) || locations[0];
  const reading = state.inventory?.signals?.find((item) => item.product_id === product.id && item.warehouse_id === row.warehouse.id);
  const series = row.simulation?.series || [];
  const orders = (state.plannedOrders || []).filter((order) => order.ProductId === product.id && order.WarehouseId === row.warehouse.id);
  const weeks = series.length ? series : (state.overview?.weekly_demand || []).map(({ week }) => ({ week, demand: null }));
  const planAvailable = Array.isArray(state.plannedOrders) && state.insights?.plan_status !== "unavailable";
  const preview = state.replenishment;
  const candidate = preview?.product_id === product.id && preview?.warehouse_id === row.warehouse.id ? preview : null;
  const orderWeeks = [...new Set(orders.map((order) => order.OrderWeek))].sort((a, b) => a - b);
  const candidateWeeks = [...new Set((candidate?.orders || []).map((order) => order.OrderWeek))].sort((a, b) => a - b);
  const currentRules = state.ruleCatalog?.offers ? productPolicies(row, state.ruleCatalog.offers.filter((offer) => offer.ProductId === product.id)) : [];
  return `${heading}
    <section class="panel operations-panel">
      <div class="signal-filters"><label for="signal-product">Product</label><select id="signal-product">${products.map((item) => `<option value="${item.id}" ${item.id === product.id ? "selected" : ""}>${escapeHTML(item.name)} · #${item.id}</option>`).join("")}</select>
      <label for="signal-warehouse">Destination</label><select id="signal-warehouse">${locations.map(({ warehouse }) => `<option value="${warehouse.id}" ${warehouse.id === row.warehouse.id ? "selected" : ""}>${escapeHTML(warehouse.name)}</option>`).join("")}</select></div>
      <h2>${escapeHTML(product.name)} <span class="product-id">#${product.id}</span> · ${escapeHTML(row.warehouse.name)}</h2>
      <p>${row.parameters.daily_use == null ? "Demand forecast unavailable." : `${formatValue(row.parameters.daily_use, " units/day")} average forecast demand.`}
      ${reading ? ` Latest connected count: ${formatValue(reading.on_hand, " units")}${reading.previous_on_hand != null ? `, previously ${formatValue(reading.previous_on_hand)}` : ""}.` : " No connected inventory readings for this location."}</p>
      <p><b>Current order weeks:</b> ${orderWeeks.length ? escapeHTML(orderWeeks.join(", ")) : "None scheduled"} · <b>Recorded shelf life:</b> ${row.parameters.shelf_life_days > 0 ? formatValue(row.parameters.shelf_life_days, " days") : "Not recorded"}</p>
      <p><b>Rules in this plan:</b> ${currentRules.length ? currentRules.map(({rule}) => escapeHTML(rule.name || rule.id)).join(" · ") : "Standard supplier and warehouse rules"}.</p>
      ${planAvailable && weeks.length ? signalChart(weeks, orders) : "<p>No verified order plan available for this chart.</p>"}
      <h3>Where orders are going</h3>
      ${orders.length ? `<div class="table-wrap"><table class="data-table"><thead><tr><th>Order week</th><th>Supplier</th><th>Destination</th><th>Units</th></tr></thead><tbody>${orders.slice().sort((a, b) => a.OrderWeek - b.OrderWeek).map((order) => `<tr><td>Week ${order.OrderWeek}</td><td>${escapeHTML(state.ruleCatalog?.suppliers?.[order.SupplierId] || `Supplier #${order.SupplierId}`)}</td><td>${escapeHTML(row.warehouse.name)}</td><td>${formatValue(order.Quantity)}</td></tr>`).join("")}</tbody></table></div>` : "<p>No planned purchases for this product at this location.</p>"}
      <p>Expected receipts include open deliveries and arrivals from planned orders. End-of-week stock reflects projected demand and receipts.</p>
      <details class="stock-technical" ${candidate ? "open" : ""}><summary>Test a replenishment rule</summary>
        <form id="signal-replenishment" data-product="${product.id}" data-warehouse="${row.warehouse.id}">
          <p>Review stock weekly and order only when needed. A tighter cap tests smaller replenishments instead of stocking up for the full horizon.</p>
          <label for="signal-skip-week">Do not place orders in week <small>Optional</small></label>
          <input id="signal-skip-week" name="skip_week" type="number" min="1" max="${weeks.length || 13}" step="1" placeholder="e.g. 2">
          <label for="signal-preferred-week">Preferred replacement week <small>Optional; immediately before or after the skipped week</small></label>
          <input id="signal-preferred-week" name="preferred_week" type="number" min="1" max="${weeks.length || 13}" step="1" placeholder="Leave blank for Agnes to recommend">
          <label for="signal-cover-days">Maximum days of supply after delivery <small>Optional</small></label>
          <input id="signal-cover-days" name="days" type="number" min="1" max="${Math.min((weeks.length || 13) * 7, row.parameters.shelf_life_days || Infinity)}" step="1" placeholder="e.g. 14">
          <small>The cap can’t exceed recorded shelf life. This helps limit overstock but doesn’t track expiry by batch.</small>
          <button type="submit" class="primary-button" ${state.busy || state.stockBusy ? "disabled" : ""}>Preview order weeks</button>
        </form>
      </details>
      ${candidate ? `<h3>Replenishment preview · not applied</h3>
        <p><b>Candidate order weeks:</b> ${candidateWeeks.length ? escapeHTML(candidateWeeks.join(", ")) : "No new orders"}.
        ${candidate.skip_week ? `Week ${candidate.skip_week} is excluded.` : ""}
        <b>Weeks with orders:</b> ${orderWeeks.length} → ${candidateWeeks.length}.
        <b>Forecast unmet demand:</b> ${formatValue(candidate.current.lost_units)} → ${formatValue(candidate.candidate.lost_units, " units")}.</p>
        ${candidate.current.avg_stock != null && candidate.candidate.avg_stock != null ? `<p><b>Average end-of-week stock:</b> ${formatValue(Math.round(candidate.current.avg_stock))} → ${formatValue(Math.round(candidate.candidate.avg_stock), " units")}.</p>` : ""}
        ${renderScheduleAdvice(candidate.schedule_advice)}
        ${candidate.series.length ? signalChart(candidate.series, candidate.orders) : ""}
        <button type="button" class="subtle-button" data-action="open-replenishment-chat">Review preview in Agnes</button>` : ""}
    </section>`;
}

function mailboxGroups(threads, today = new Date()) {
  const startOfWeek = new Date(today);
  startOfWeek.setHours(0, 0, 0, 0);
  startOfWeek.setDate(startOfWeek.getDate() - (startOfWeek.getDay() + 6) % 7);
  const lastWeek = new Date(startOfWeek);
  lastWeek.setDate(lastWeek.getDate() - 7);
  const groups = new Map(["Ready to send", "Upcoming", "This week", "Last week", "Earlier", "No messages yet"]
    .map((name) => [name, []]));
  for (const thread of threads) {
    const latest = thread.messages.at(-1);
    const day = latest ? new Date(latest.at) : null;
    const section = thread.ready ? "Ready to send" : !latest && thread.due && thread.draft ? "Upcoming"
      : !day ? "No messages yet" : day >= startOfWeek ? "This week" : day >= lastWeek ? "Last week" : "Earlier";
    groups.get(section).push(thread);
  }
  for (const [name, rows] of groups) {
    rows.sort((a, b) => name === "Ready to send" || name === "Upcoming"
      ? Number(Boolean(b.out_of_stock)) - Number(Boolean(a.out_of_stock)) || (a.due || "").localeCompare(b.due || "")
      : Date.parse(b.messages.at(-1)?.at) - Date.parse(a.messages.at(-1)?.at));
  }
  return [...groups].filter(([, rows]) => rows.length);
}

function renderInventoryManager() {
  const data = state.inventory;
  const drafts = data?.drafts || [];
  const threads = data?.mailbox || [];
  const active = threads.find((item) => item.id === state.mailThread);
  const edits = state.mailEdits?.get(active?.id) || {};
  const timestamp = (value) => value ? escapeHTML(new Date(value).toLocaleString()) : "Not yet";
  const status = (thread) => thread.out_of_stock ? "Out of stock" : thread.ready ? "Ready to send" : thread.due ? `Due ${thread.due}` : "History";
  return `${pageHeading("Inventory manager", "See stockouts, upcoming supplier requests, and what was last sent.", `<button class="subtle-button" data-action="inventory-refresh">Refresh</button>`)}
    ${threads.length ? `<div class="panel mailbox ${active ? "mailbox-split" : ""}">
      <section class="mailbox-list" aria-label="Supplier threads">
        <h2 class="mailbox-list-title">Supplier requests</h2>
        ${mailboxGroups(threads).map(([label, rows]) => `<section aria-label="${label}"><h3 class="mailbox-date">${label}</h3>${rows.map((thread) => {
          const latest = thread.messages.at(-1);
          const rowDate = latest ? new Date(latest.at).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : thread.due;
          const preview = latest?.subject || latest?.body || status(thread);
          return `<button type="button" data-mail-thread="${escapeHTML(thread.id)}" aria-current="${thread.id === active?.id ? "true" : "false"}">
            <strong>${escapeHTML(thread.product)} <span class="product-id">#${thread.product_id}</span></strong>
            ${rowDate ? `<small class="mailbox-row-date">${escapeHTML(rowDate)}</small>` : ""}
            <span class="mailbox-preview">${escapeHTML(thread.supplier)} · ${escapeHTML(thread.warehouse)}</span>
            <small class="mailbox-preview">${escapeHTML(preview)}</small>
          </button>`;
        }).join("")}</section>`).join("")}
      </section>
      ${active ? `<section class="operations-panel mailbox-thread" aria-labelledby="mailbox-subject">
        <button type="button" class="subtle-button mailbox-back" data-action="close-mail-thread">Back to requests</button>
        <h2 id="mailbox-subject" tabindex="-1">${escapeHTML(active.messages.at(-1)?.subject || active.product)}</h2>
        ${active.messages.at(-1)?.subject ? `<p>${escapeHTML(active.product)} <span class="product-id">#${active.product_id}</span></p>` : ""}
        <p>${escapeHTML(active.supplier)} · ${escapeHTML(active.warehouse)} · Last requested: ${timestamp(active.last_requested_at)}</p>
        ${active.observation ? `<p><strong>${formatValue(active.observation.on_hand, " units on hand")}</strong> · Reading received ${timestamp(active.observation.received_at)}${active.due ? ` · Contact by ${escapeHTML(active.due)}` : ""}</p>` : ""}
        ${active.draft && active.ready ? `<form id="inventory-email" data-thread="${escapeHTML(active.id)}">
          <label for="supplier-email">To</label><input id="supplier-email" name="recipient" type="email" required value="${escapeHTML(edits.recipient ?? active.recipient)}" placeholder="supplier@example.com">
          <label for="supplier-subject">Subject</label><input id="supplier-subject" name="subject" maxlength="200" required value="${escapeHTML(edits.subject ?? `Replenishment: ${active.product}`)}">
          <label for="supplier-message">Message</label><textarea id="supplier-message" name="body" rows="8" maxlength="20000" required>${escapeHTML(edits.body ?? active.draft)}</textarea>
          ${data.mail_configured ? `<label for="mail-token">Mail access token</label><input id="mail-token" type="password" autocomplete="off" required>` : `<small>Set up the mail service to send from this workspace.</small>`}
          <button type="submit" class="primary-button" ${data.mail_configured ? "" : "disabled"}>Send</button>
        </form>` : ""}
        <h3>Conversation history</h3>
        ${active.messages.slice().reverse().map((message) => `<article class="mailbox-message">
          <strong>${escapeHTML(({ sent: "Sent", received: "Reply recorded", sending: "Send pending confirmation", unconfirmed: "Delivery unconfirmed" })[message.status] || message.status)}</strong>
          <small>${timestamp(message.at)}${message.recipient ? ` · To ${escapeHTML(message.recipient)}` : ""}</small>
          ${message.subject ? `<h4>${escapeHTML(message.subject)}</h4>` : ""}
          <p>${escapeHTML(message.body)}</p>
          ${message.observation ? `<small>Stock reading at the time: ${formatValue(message.observation.on_hand, " units")}${message.observation.reorder_at == null ? "" : ` · reorder point ${formatValue(message.observation.reorder_at)}`} · Received ${timestamp(message.observation.received_at)}</small>` : ""}
        </article>`).join("") || "<p>No messages yet.</p>"}
        ${active.last_requested_at ? `<form id="inventory-reply" data-thread="${escapeHTML(active.id)}"><label for="supplier-reply">Record a supplier reply</label><textarea id="supplier-reply" required rows="3" maxlength="20000"></textarea><button type="submit" class="subtle-button">Add to conversation</button></form>` : ""}
      </section>` : ""}
    </div>` : `<section class="panel operations-panel"><p>${data?.received_at ? "No stockouts or upcoming requests." : "Connect inventory counts to see stockouts and upcoming requests."}</p><button class="subtle-button" data-view="connectors">Open connectors</button></section>`}
    <details class="panel operations-panel"><summary>Release a planned order to the API · ${data?.released_orders || 0} released</summary>
      ${data?.api_configured ? "" : "<p>Enable API access in Connectors to release orders.</p>"}
      ${data?.api_configured && drafts.length ? `<label for="connector-release-token">Connector token</label><input id="connector-release-token" type="password" autocomplete="off">` : ""}
      ${drafts.flatMap((draft, draftIndex) => draft.planned_orders.map((order, index) =>
        `<div class="list-row"><span>${escapeHTML(draft.product)} · ${escapeHTML(draft.warehouse)} · ${formatValue(order.Quantity)} units · order week ${order.OrderWeek}</span><button class="subtle-button" data-release-order="${draftIndex}:${index}" ${data.api_configured ? "" : "disabled"}>Release request</button></div>`,
      )).join("") || "<p>No planned orders for the flagged products.</p>"}
      <p>A released request is available to your connected system. Agnes doesn’t place the order itself.</p>
    </details>`;
}

function render() {
  const titles = { stock: "Stock & replenishment", cockpit: "Cockpit", data: "Data", rules: "Rules & policies", documents: "Documents", signals: "Signal discovery", connectors: "Connectors", inventory: "Inventory manager" };
  $("#top-title").textContent = titles[state.view] || "Cockpit";
  $("#rule-count-nav").textContent = String(state.rules.length);
  $$(".nav-item[data-view]").forEach((button) => button.classList.toggle("active", button.dataset.view === state.view));
  const renderers = { stock: renderStock, cockpit: renderCockpit, data: renderData, rules: renderRules, documents: renderDocuments, signals: renderSignals, connectors: renderConnectors, inventory: renderInventoryManager };
  viewRoot.innerHTML = (renderers[state.view] || renderStock)();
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
  $(".topbar").classList.remove("is-scrolled");
  if (["signals", "connectors", "inventory"].includes(view)) refreshInventory();
}

$("#chat-toggle")?.addEventListener("click", () => {
  const panel = $(".assistant-panel");
  const desktop = window.matchMedia("(min-width: 901px)").matches;
  if (desktop ? !$(".app-shell").classList.contains("chat-closed") : panel.classList.contains("open")) closeAgnes();
  else openAgnes();
});

function openAgnes() {
  $(".app-shell").classList.remove("chat-closed");
  $(".assistant-panel").classList.add("open");
  $("#chat-toggle").setAttribute("aria-expanded", "true");
}

async function refreshInventory() {
  try {
    state.inventory = await request("/connectors/status");
    if (["signals", "connectors", "inventory"].includes(state.view)) render();
  } catch (error) {
    toast(error.message);
  }
}

async function checkForNewReadings() {
  if (state.view !== "signals" || document.hidden) return;
  try {
    const inventory = await request("/connectors/status");
    if (state.view !== "signals" || inventory.snapshot_id === state.inventory?.snapshot_id) return;
    state.inventory = inventory;
    render();
  } catch {
    // Retain the latest successful reading; the refresh button can report connection errors.
  }
}

function bindViewActions() {
  $$("[data-view]", viewRoot).forEach((button) => button.addEventListener("click", () => setView(button.dataset.view)));
  $("[data-action='refresh']", viewRoot)?.addEventListener("click", refreshAll);
  $("[data-action='review-low-stock']", viewRoot)?.addEventListener("click", () => {
    state.stockStatus = "low-supply";
    state.stockSearch = "";
    state.stockWarehouse = "all";
    render();
    $("#stock-status", viewRoot)?.focus();
  });
  $("[data-action='attach']", viewRoot)?.addEventListener("click", () => {
    openAgnes();
    $("#file-input").click();
  });
  $("#inventory-import", viewRoot)?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const file = $("#inventory-csv", viewRoot).files[0];
    const button = event.submitter;
    button.disabled = true;
    try {
      if (!file || file.size > 900_000) throw new Error("Choose a CSV under 900 KB.");
      state.inventory = await request("/connectors/import", { method: "POST", body: JSON.stringify({ csv: await file.text() }) });
      toast("Inventory snapshot imported.");
      render();
    } catch (error) {
      toast(error.message);
    } finally {
      button.disabled = false;
    }
  });
  $("#signal-product", viewRoot)?.addEventListener("change", (event) => {
    state.signalProduct = Number(event.target.value);
    render();
    $("#signal-product", viewRoot)?.focus();
  });
  $("#signal-warehouse", viewRoot)?.addEventListener("change", (event) => {
    state.signalWarehouse = Number(event.target.value);
    render();
    $("#signal-warehouse", viewRoot)?.focus();
  });
  $("[data-action='open-replenishment-chat']", viewRoot)?.addEventListener("click", openAgnes);
  $("#signal-replenishment", viewRoot)?.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (state.busy || state.stockBusy) return;
    const form = event.currentTarget;
    const skipWeek = $("#signal-skip-week", form).value;
    const days = $("#signal-cover-days", form).value;
    const preferredWeek = $("#signal-preferred-week", form).value;
    if (!skipWeek && !days) {
      toast("Enter a week to skip or a maximum days-of-supply cap.");
      return;
    }
    state.busy = true;
    state.replenishment = null;
    state.stockProposal = null;
    clearApprovalButtons();
    const button = event.submitter;
    button.disabled = true;
    openAgnes();
    const progress = showThinking();
    try {
      const response = await request("/scenario/replenishment", { method: "POST", body: JSON.stringify({
        product_id: Number(form.dataset.product), warehouse_id: Number(form.dataset.warehouse), days, skip_week: skipWeek, preferred_week: preferredWeek,
      }) });
      state.replenishment = response.replenishment ? { ...response.replenishment, schedule_advice: response.schedule_advice } : null;
      addMessage("assistant", response.text, response);
    } catch (error) {
      addMessage("assistant", `I couldn’t preview this schedule: ${error.message}`);
    } finally {
      state.busy = false;
      progress.remove();
      if (state.view === "signals") render();
    }
  });
  $("[data-action='inventory-refresh']", viewRoot)?.addEventListener("click", refreshInventory);
  $$("[data-mail-thread]", viewRoot).forEach((button) => button.addEventListener("click", () => {
    const listTop = $(".mailbox-list", viewRoot)?.scrollTop || 0;
    state.mailThread = button.dataset.mailThread;
    render();
    $(".mailbox-list", viewRoot).scrollTop = listTop;
    const selected = $("[aria-current='true'][data-mail-thread]", viewRoot);
    if (window.matchMedia("(max-width: 620px)").matches) $("#mailbox-subject", viewRoot)?.focus();
    else selected?.focus({ preventScroll: true });
  }));
  $("[data-action='close-mail-thread']", viewRoot)?.addEventListener("click", () => {
    const previous = state.mailThread;
    state.mailThread = null;
    render();
    $$("[data-mail-thread]", viewRoot).find((button) => button.dataset.mailThread === previous)?.focus();
  });
  const email = $("#inventory-email", viewRoot);
  email?.addEventListener("input", (event) => {
    if (!["recipient", "subject", "body"].includes(event.target.name)) return;
    state.mailEdits ||= new Map();
    const edits = state.mailEdits.get(email.dataset.thread) || {};
    edits[event.target.name] = event.target.value;
    state.mailEdits.set(email.dataset.thread, edits);
  });
  email?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const thread = state.inventory.mailbox.find((item) => item.id === email.dataset.thread);
    const fields = new FormData(email);
    const token = $("#mail-token", email).value.trim();
    const recipient = fields.get("recipient").trim();
    if (!window.confirm(`Send this email to ${recipient}?`)) return;
    const button = event.submitter;
    button.disabled = true;
    try {
      state.inventory = await request("/connectors/mail/send", {
        method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ thread_id: thread.id, snapshot_id: thread.observation.snapshot_id, recipient,
          subject: fields.get("subject"), body: fields.get("body") }),
      });
      state.mailEdits?.delete(thread.id);
      toast("Email sent and recorded.");
      if (state.view === "inventory") render();
    } catch (error) {
      await refreshInventory();
      toast(error.message);
      button.disabled = false;
    }
  });
  $("#inventory-reply", viewRoot)?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const button = event.submitter;
    button.disabled = true;
    try {
      state.inventory = await request("/connectors/mail/reply", {
        method: "POST", body: JSON.stringify({ thread_id: event.currentTarget.dataset.thread, body: $("#supplier-reply", viewRoot).value }),
      });
      if (state.view === "inventory") render();
      toast("Supplier reply added.");
    } catch (error) {
      button.disabled = false;
      toast(error.message);
    }
  });
  $$("[data-release-order]", viewRoot).forEach((button) => button.addEventListener("click", async () => {
    const [draftIndex, orderIndex] = button.dataset.releaseOrder.split(":").map(Number);
    const draft = state.inventory.drafts[draftIndex];
    const order = draft.planned_orders[orderIndex];
    const token = $("#connector-release-token", viewRoot)?.value.trim();
    if (!token) {
      toast("Enter the connector token first.");
      return;
    }
    if (!window.confirm(`Release ${order.Quantity} units of ${draft.product} in ${draft.warehouse} to the connected order system?`)) return;
    button.disabled = true;
    try {
      await request("/connectors/release", { method: "POST", headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ draft_id: draft.id, order }) });
      await refreshInventory();
      toast("Order request released to the API.");
    } catch (error) {
      button.disabled = false;
      toast(error.message);
    }
  }));
  $("[data-action='stock-review']", viewRoot)?.addEventListener("click", async () => {
    state.stockReviewBusy = true;
    render();
    try {
      await request("/insights/review", { method: "POST", body: "{}" });
      await refreshAll();
    } catch (error) {
      toast(error.message);
    } finally {
      state.stockReviewBusy = false;
      render();
      $("[data-action='stock-review']", viewRoot)?.focus();
    }
  });
  $("#stock-search", viewRoot)?.addEventListener("input", (event) => {
    state.stockSearch = event.target.value;
    const selection = event.target.selectionStart;
    render();
    const search = $("#stock-search", viewRoot);
    search.focus();
    search.setSelectionRange(selection, selection);
  });
  $("#rule-product-search", viewRoot)?.addEventListener("input", (event) => {
    const query = event.target.value.trim().toLowerCase();
    let matches = 0;
    for (const product of $$("[data-rule-search]", viewRoot)) {
      product.hidden = !matchesProduct(query, product.dataset.productId, product.dataset.ruleSearch);
      if (!product.hidden) matches += 1;
    }
    $("#rule-empty", viewRoot).hidden = matches > 0;
  });
  $("#stock-warehouse", viewRoot)?.addEventListener("change", (event) => {
    state.stockWarehouse = event.target.value;
    render();
    $("#stock-warehouse", viewRoot)?.focus();
  });
  $("#stock-status", viewRoot)?.addEventListener("change", (event) => {
    state.stockStatus = event.target.value;
    render();
    $("#stock-status", viewRoot)?.focus();
  });
  $$("[data-stock-select]", viewRoot).forEach((button) => button.addEventListener("click", () => selectStock(button.dataset.stockSelect)));
  $$("[data-stock-action]", viewRoot).forEach((button) => button.addEventListener("click", () => {
    const row = (state.insights?.products || []).find((item) => stockKey(item) === button.dataset.stockAction);
    if (!row) return;
    selectStock(stockKey(row));
    if (!row.missing?.length) improveStock(row);
    else askAgnes(`What data is missing for ${row.product.name} in ${row.warehouse.name}?`);
  }));
  $$("[data-stock-apply]", viewRoot).forEach((button) => button.addEventListener("click", () => {
    const review = state.insights?.nightly_review;
    const row = (state.insights?.products || []).find((item) => stockKey(item) === button.dataset.stockApply);
    if (!review || !row) return;
    selectStock(stockKey(row));
    askAgnes(`Check the nightly stock improvement for ${row.product.name} in ${row.warehouse.name}.`, {
      review_id: review.id, product_id: row.product.id, warehouse_id: row.warehouse.id,
    });
  }));
  $("#stock-data-form", viewRoot)?.addEventListener("submit", submitStockData);
  $("#stock-count-form", viewRoot)?.addEventListener("submit", (event) => {
    submitStockData(event, $("#stock-count", viewRoot).value, true);
  });
  $("#stock-data-back", viewRoot)?.addEventListener("click", () => {
    if (!state.stockOfferDraft || state.stockBusy) return;
    state.stockOfferDraft.step -= 1;
    render();
    $("#stock-data-value", viewRoot)?.focus();
  });
  $("#approve-stock-rule", viewRoot)?.addEventListener("click", approveStockRule);
  $("#ask-stock-timing", viewRoot)?.addEventListener("click", () => {
    const row = (state.insights?.products || []).find((item) => stockKey(item) === state.stockSelected);
    if (row) askAgnes(`When should I buy ${row.product.name} in ${row.warehouse.name}?`);
  });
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

function selectStock(key) {
  if (state.stockSelected !== key) state.stockOfferDraft = null;
  state.stockSelected = key;
  state.stockError = "";
  render();
  $("#stock-detail", viewRoot)?.scrollIntoView({ behavior: "smooth", block: "start" });
}

function clearApprovalButtons() {
  $$(".approve-message", messagesRoot).forEach((button) => {
    button.disabled = true;
    button.textContent = "No longer pending";
  });
}

async function improveStock(row) {
  await askAgnes(`Improve the buying plan for ${row.product.name} in ${row.warehouse.name}.`);
}

async function submitStockData(event, answer, updateCount = false) {
  event?.preventDefault();
  if (state.stockBusy || state.busy) return;
  const row = (state.insights?.products || []).find((item) => stockKey(item) === state.stockSelected);
  const missing = updateCount && row ? { field: "stock" } : row?.missing?.[0];
  if (!missing) return;
  const value = answer ?? $("#stock-data-value", viewRoot).value;
  addMessage("user", updateCount ? `Update ${row.product.name} in ${row.warehouse.name} to ${value} units.` : missing.field === "offers" && state.stockOfferDraft.step === 0
    ? (missing.suppliers.find((supplier) => String(supplier.id) === value)?.name || value) : value);
  const payload = {
    product_id: row.product.id, warehouse_id: row.warehouse.id,
    supplier_id: missing.supplier_id, field: missing.field, value,
    retailer_id: missing.retailer_id, week: missing.week,
  };
  if (missing.field === "offers") {
    const draft = state.stockOfferDraft;
    draft[offerSteps[draft.step].key] = value;
    if (draft.step < offerSteps.length - 1) {
      draft.step += 1;
      render();
      addMessage("assistant", offerSteps[draft.step].label, { type: "question" });
      return;
    }
    Object.assign(payload, {
      supplier_id: draft.supplier_id, price: draft.price,
      lead_time_weeks: draft.lead_time_weeks, min_order_quantity: draft.min_order_quantity,
    });
  }
  state.stockBusy = true;
  state.stockError = "";
  render();
  try {
    const result = await request("/insights/data", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    state.stockOfferDraft = null;
    state.stockProposal = null;
    clearApprovalButtons();
    if (!result.next_question && state.stockStatus === "incomplete") state.stockStatus = "all";
    await refreshAll();
    const nextRow = (state.insights?.products || []).find((item) => stockKey(item) === stockKey(row));
    const next = result.next_question;
    state.stockQuestionKey = next && next.submittable !== false ? stockKey(row) : null;
    addMessage("assistant", next?.question || (result.status === "pending_verification"
      ? "I’ve saved that detail as a draft. I still need missing inputs elsewhere before I can verify the updated plan."
      : updateCount ? "Stock count saved. The plan and stock estimates are up to date."
      : "That detail is saved and verified. I can now check an improvement for this product."),
    { type: next ? "question" : "answer", stockRow: nextRow, mayImprove: !updateCount && !next && result.status === "ok" });
    if (updateCount) toast(result.status === "ok" ? "Stock count updated." : "Count saved for review.");
  } catch (error) {
    state.stockError = error.message;
    addMessage("assistant", `I couldn’t save that detail. ${error.message}`, { type: "data_gap" });
  } finally {
    state.stockBusy = false;
    render();
    $("#stock-detail", viewRoot)?.focus({ preventScroll: true });
  }
}

async function askAgnes(text, opportunity) {
  openAgnes();
  const input = $("#chat-input");
  input.value = text;
  await sendChat(null, "insights", opportunity);
}

function chatStockAnswer(text) {
  const row = (state.insights?.products || []).find((item) => stockKey(item) === state.stockQuestionKey);
  const missing = row?.missing?.[0];
  if (!missing || missing.submittable === false) return null;
  const supplierStep = missing.field === "offers" && (state.stockOfferDraft?.step || 0) === 0;
  const supplier = supplierStep && missing.suppliers?.find((item) => item.name.toLowerCase() === text.toLowerCase());
  const numberAnswer = text.match(/^(\d+(?:[.,]\d+)?)(?:\s*(?:days?|weeks?|units?|euros?))?\.?$/i);
  const value = supplierStep ? supplier && String(supplier.id) : numberAnswer?.[1].replace(",", ".");
  if (!value) return null;
  return { row, value };
}

async function approveStockRule() {
  if (!state.stockProposal || state.stockBusy || state.busy) return;
  const proposalId = state.stockProposal.response.proposal_id;
  if (!proposalId) {
    state.stockError = "Request a new improvement before approving.";
    render();
    return;
  }
  state.stockBusy = true;
  state.stockError = "";
  render();
  try {
    const plan = await request("/approve", { method: "POST", body: JSON.stringify({ proposal_id: proposalId }) });
    if (plan.status === "no_pending_proposal") throw new Error("This proposal is no longer pending. Request a new improvement.");
    state.stockProposal = null;
    clearApprovalButtons();
    await refreshAll();
    addMessage("assistant", plan.explanation || "Rule approved and plan updated.", { type: "answer" });
  } catch (error) {
    state.stockError = error.message;
  } finally {
    state.stockBusy = false;
    render();
    $("#stock-detail", viewRoot)?.focus({ preventScroll: true });
  }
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

async function readCatalogTable(name) {
  const rows = [];
  let total;
  do {
    const page = await request(`/data/table?name=${name}&offset=${rows.length}&limit=250`);
    rows.push(...page.rows);
    total = page.rows.length ? page.total : rows.length;
  } while (rows.length < total);
  return rows;
}

async function refreshAll() {
  try {
    const [overview, rules, plan, documents, insights, catalog] = await Promise.all([
      request("/data/overview"), request("/rules"), request("/plan").catch(() => null), request("/documents"),
      request("/insights").catch((error) => ({ error: error.message })),
      Promise.all([readCatalogTable("Supplier"), readCatalogTable("Supplier_Product")])
        .then(([suppliers, offers]) => ({ suppliers: Object.fromEntries(suppliers.map((row) => [row.Id, row.Name])), offers }))
        .catch((error) => ({ error: error.message })),
    ]);
    state.overview = overview;
    state.rules = rules.rules || [];
    state.audit = rules.audit || [];
    state.plannedOrders = plan?.status === "unavailable" ? null : plan?.orders;
    state.replenishment = null;
    state.documents = documents.documents || [];
    state.insights = insights;
    state.ruleCatalog = catalog;
    setConnection(true, "Local service connected");
    render();
    toast("Planning data is up to date.");
  } catch (error) {
    setConnection(false, "Local service unavailable");
    viewRoot.innerHTML = `<div class="error-panel"><b>Could not load the challenge workspace.</b><br>${escapeHTML(error.message)}<br><br>Start the Python service and refresh this page.</div>`;
  }
}

const listenControl = `<button type="button" class="subtle-button listen-message"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 9v6h4l5 4V5L7 9H3zm13 0a4 4 0 0 1 0 6m3-8a7 7 0 0 1 0 10"/></svg><span>Listen</span></button>`;
let speechReply;

function addListenControl(paragraph) {
  if (paragraph?.textContent?.trim()) {
    paragraph.insertAdjacentHTML("afterend", listenControl);
  }
}

function stopListening() {
  const previous = speechReply;
  speechReply = null;
  if (previous) {
    $("span", previous.button).textContent = "Listen";
    previous.controller.abort();
    if (previous.audio) previous.audio.pause();
    if (previous.url) URL.revokeObjectURL(previous.url);
    if (previous.utterance) window.speechSynthesis.cancel();
  }
}

function spokenReply(body) {
  const summary = $("p", body)?.textContent.trim() || "";
  const table = $(".reply-table", body);
  const headers = table ? $$("thead th", table).map((cell) => cell.textContent.trim()) : [];
  const rows = (table ? $$("tbody tr", table) : [])
    .map((row) => [...row.cells].map((cell, index) => index === 0 || headers.length === 2 ? cell.textContent.trim()
      : `${headers[index]}: ${cell.textContent.trim()}`).join(". "));
  return [summary, ...rows, $(".reply-next", body)?.textContent.trim()].filter(Boolean).join(". ");
}

messagesRoot.addEventListener("click", async (event) => {
  const button = event.target.closest(".listen-message");
  if (!button) return;
  const wasPlaying = speechReply?.button === button;
  stopListening();
  if (wasPlaying) return;
  const text = spokenReply(button.closest(".message-body"));
  if (!text) return;
  const playback = { button, controller: new AbortController() };
  speechReply = playback;
  $("span", button).textContent = "Stop";
  const finish = () => {
    if (speechReply === playback) stopListening();
  };
  try {
    const reply = await fetch("/voice", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }), signal: playback.controller.signal });
    if (!reply.ok || !reply.headers.get("content-type")?.startsWith("audio/")) throw new Error("Voice unavailable");
    const blob = await reply.blob();
    if (speechReply !== playback) return;
    playback.url = URL.createObjectURL(blob);
    playback.audio = new Audio(playback.url);
    playback.audio.onended = finish;
    await playback.audio.play();
    return;
  } catch {
    if (speechReply !== playback) return;
    if (playback.url) URL.revokeObjectURL(playback.url);
    playback.url = null;
    if (playback.audio) playback.audio.pause();
    playback.audio = null;
  }
  if (!window.speechSynthesis || !window.SpeechSynthesisUtterance) {
    finish();
    toast("Voice playback is unavailable in this browser.");
    return;
  }
  toast("OpenAI voice unavailable. Using the browser voice.");
  const utterance = new window.SpeechSynthesisUtterance(text);
  utterance.lang = document.documentElement.lang || "en";
  const voice = window.speechSynthesis.getVoices().find((item) =>
    item.localService && item.lang.toLowerCase().startsWith(utterance.lang.toLowerCase()));
  if (voice) utterance.voice = voice;
  playback.utterance = utterance;
  utterance.onend = finish;
  utterance.onerror = () => {
    if (speechReply !== playback) return;
    finish();
    toast("Voice playback is unavailable. Check your browser’s speech settings and try again.");
  };
  window.speechSynthesis.speak(utterance);
});

function showThinking(controller) {
  const message = document.createElement("div");
  message.className = "message assistant-message thinking-message";
  message.innerHTML = `<span class="message-avatar"><span class="agnes-orb" aria-hidden="true"></span></span><span class="thinking-indicator" role="status"><span class="sr-only">Agnes is thinking</span><i aria-hidden="true"></i><i aria-hidden="true"></i><i aria-hidden="true"></i></span>`;
  if (controller) {
    const stop = document.createElement("button");
    stop.type = "button";
    stop.className = "subtle-button";
    stop.textContent = "Stop waiting";
    stop.addEventListener("click", () => controller.abort());
    message.append(stop);
  }
  messagesRoot.append(message);
  messagesRoot.scrollTop = messagesRoot.scrollHeight;
  return message;
}

function replyPresentation(response, question) {
  if (response.type === "proposal" || response.type === "scenario") {
    const impact = response.impact;
    if (impact?.before?.cost == null || impact?.after?.cost == null) return null;
    return {
      summary: response.schedule_advice?.selected_week != null
        ? `Selected order week ${response.schedule_advice.selected_week} passes the checks`
        : response.schedule_advice?.recommended_week != null
        ? `Recommend placing the order in week ${response.schedule_advice.recommended_week}`
        : response.rule?.name || (response.type === "scenario" ? "Plan preview" : "Proposed rule"),
      columns: ["Measure", "Current plan", "Candidate"],
      rows: [
        ["Estimated cost", money.format(impact.before.cost), money.format(impact.after.cost)],
        ["Projected unmet demand", formatValue(impact.before.lost_sales_units, " units"), formatValue(impact.after.lost_sales_units, " units")],
        ["Order lines", formatValue(impact.before.order_lines), formatValue(impact.after.order_lines)],
      ],
      next: response.needs_shelf_spot_size
        ? "How many units fit in one shelf spot? I can convert the projected change to shelf-spot equivalents."
        : "Review the candidate before approving a change.",
    };
  }
  const products = response.insight_products;
  if (response.type !== "answer" || !products?.length || response.insight_intent === "space"
    || /\b(shelf spots?|space|capacity)\b/i.test(question)) return null;
  const first = products[0];
  const timing = response.insight_intent === "restock" || /\b(buy|order|restock|reorder|lead time|delivery|when)\b/i.test(question);
  if (timing && products.length === 1) {
    // An explicitly named supplier may have a different lead time than the reference supplier.
    if (response.reference_supplier_timing === false
      || Object.values(state.ruleCatalog?.suppliers || {}).some((name) => question.toLowerCase().includes(name.toLowerCase()))) return null;
    const p = first.parameters;
    if (!p.buffered_restock) return null;
    return {
      summary: `${first.product.name} · ${first.warehouse.name}`,
      columns: ["Replenishment check", "Forecast or recorded value"],
      rows: [
        ["Order by", orderDeadline(p)],
        ["Forecast shortage without a new order", p.buffered_restock.shortage_date || "None in the planning horizon"],
        ["Reference supplier", p.supplier || "—"],
        ["Lead time", formatValue(p.lead_time_days, " days")],
        ["Delivery buffer", formatValue(p.buffered_restock.buffer_days, " days")],
        ["Recorded shelf life", p.shelf_life_days > 0 ? formatValue(p.shelf_life_days, " days") : "Not recorded"],
      ],
      next: response.needs_shelf_spot_size ? "How many units fit in one shelf spot?" : "",
    };
  }
  if (response.insight_intent !== "stock" && !/\b(stock|inventory|on hand|forecast|demand|cover|units|usage|consumption)\b/i.test(question)) return null;
  return {
    summary: `Inventory snapshot · ${first.product.name}`,
    columns: ["Warehouse", "On hand", "Forecast demand/day", "Days of supply"],
    rows: products.map(({ warehouse, parameters }) => [
      warehouse.name, formatValue(parameters.stock_now, " units"), formatValue(parameters.daily_use, " units"),
      formatValue(parameters.cover_days, " days"),
    ]),
    next: "On-hand counts are recorded at the planning start; demand is a forecast.",
  };
}

function renderReplyTable(presentation, explanation) {
  if (!presentation) return "";
  return `<div class="reply-table-wrap"><table class="reply-table"><thead><tr>${presentation.columns.map((label) => `<th scope="col">${escapeHTML(label)}</th>`).join("")}</tr></thead>
    <tbody>${presentation.rows.map(([label, ...values]) => `<tr><th scope="row">${escapeHTML(label)}</th>${values.map((value) => `<td>${escapeHTML(value)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>
    ${presentation.next ? `<p class="reply-next">${escapeHTML(presentation.next)}</p>` : ""}
    <details class="reply-explanation"><summary>Explanation</summary><p>${escapeHTML(explanation)}</p></details>`;
}

function addMessage(role, text, response = null, files = []) {
  const wrapper = document.createElement("div");
  wrapper.className = `message ${role === "user" ? "user-message" : "assistant-message"}`;
  if (role === "assistant") {
    const operation = response?.rule?.operation || response?.rule?.review?.operation || "add";
    const approveLabel = operation === "remove" ? "Approve removal" : operation === "replace" ? "Approve replacement" : "Approve rule";
    const presentation = response?.presentation || (response && replyPresentation(response, ""));
    wrapper.innerHTML = `<div class="message-avatar"><span class="agnes-orb"></span></div><div class="message-body"><div class="message-name">Agnes <span>NOW</span></div><p${presentation ? ' class="reply-summary"' : ""}>${escapeHTML(presentation?.summary || text)}</p>${renderReplyTable(presentation, text)}${response ? `<span class="response-type ${escapeHTML(response.type)}">${escapeHTML(response.type.replaceAll("_", " "))}</span>` : ""}${files.length ? `<div class="message-files">Files: ${files.map((file) => escapeHTML(file.name)).join(", ")}</div>` : ""}${presentation ? "" : renderImpact(response?.impact)}${renderReviewDetails(response)}<div class="message-meta">${response?.type === "decline" ? "No plan changes made" : response?.type === "scenario" ? "Temporary preview · not active" : "Planner interface identity unverified"}</div>${response?.type === "proposal" ? `<div class="approve-inline"><button class="primary-button approve-message">${approveLabel}</button><small>Plan stays unchanged until approval.</small></div>` : ""}${response?.type === "scenario" ? `<div class="approve-inline"><button class="primary-button propose-scenario">Propose this rule</button><small>Then approve it to change the active plan.</small></div>` : ""}</div>`;
    const scheduleTable = renderScheduleAdvice(response?.schedule_advice);
    if (scheduleTable) {
      const approval = $(".approve-inline", wrapper);
      if (approval) approval.insertAdjacentHTML("beforebegin", scheduleTable);
      else $(".message-body", wrapper).insertAdjacentHTML("beforeend", scheduleTable);
    }
    if (response?.scheduled_orders?.length) {
      const rows = response.scheduled_orders.map((order) => [order.supplier, order.warehouse, order.order_week, order.delivery_week, formatValue(order.quantity)]);
      const table = `<div class="reply-table-wrap"><table class="reply-table"><thead><tr><th>Supplier</th><th>Warehouse</th><th>Order week</th><th>Delivery week</th><th>Units</th></tr></thead><tbody>${rows.map((row) => `<tr>${row.map((cell) => `<td>${escapeHTML(cell)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
      $(".message-body", wrapper).insertAdjacentHTML("beforeend", table);
    }
    if (response?.choices?.length) {
      const choices = document.createElement("div");
      choices.className = "chat-choices";
      for (const choice of response.choices) {
        const button = document.createElement("button");
        button.type = "button";
        button.className = "subtle-button chat-choice";
        button.textContent = choice.label;
        button.addEventListener("click", () => {
          if (!state.busy && !state.stockBusy) askAgnes(choice.text);
        });
        choices.append(button);
      }
      $(".message-body", wrapper).append(choices);
    }
    addListenControl($("p", wrapper));
    if (response?.stockRow) {
      const button = document.createElement("button");
      button.className = "subtle-button chat-stock-link";
      button.textContent = response.mayImprove ? "Check an improvement"
        : response.type === "data_gap" ? "Open data entry" : "View stock chart";
      button.addEventListener("click", () => {
        showStockRow(response.stockRow);
        if (response.mayImprove) improveStock(response.stockRow);
        else {
          closeAgnes();
          $("#stock-data-value", viewRoot)?.focus();
        }
      });
      $(".message-body", wrapper).append(button);
    }
    $(".approve-message", wrapper)?.addEventListener("click", async (event) => {
      const button = event.currentTarget;
      button.disabled = true;
      button.textContent = "Applying…";
      try {
        const plan = await request("/approve", {
          method: "POST",
          body: JSON.stringify(response.proposal_id ? { proposal_id: response.proposal_id } : {}),
        });
        if (plan.status === "no_pending_proposal") throw new Error("This proposal is no longer pending. Request a new proposal.");
        clearApprovalButtons();
        state.stockProposal = null;
        await refreshAll();
        addMessage("assistant", plan.explanation || "The approved rule was applied.", { type: "answer" });
        toast("Approved. The planner returned an updated plan.");
      } catch (error) {
        button.disabled = false;
        button.textContent = approveLabel;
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
  return wrapper;
}

function readAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({ name: file.name, content_base64: String(reader.result).split(",")[1] || "" });
    reader.onerror = () => reject(new Error(`Could not read ${file.name}`));
    reader.readAsDataURL(file);
  });
}

function insightIntent(text) {
  if (/\bcancel\b.*\borders?\b/i.test(text) && !/\brules?\b/i.test(text)) return true;
  if (/\bevery\s+(?:\d{1,3}|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen)\s+weeks?\b/i.test(text)
    && /\b(buy|order|purchase|reorder|replenish)\b/i.test(text)
    && !/\b(?:do not|don['’]?t|never)\s+(?:buy|order|purchase|reorder|replenish)\b/i.test(text)) return true;
  if (/\bweek\b/i.test(text) && /\b(move|shift|reschedule|bring forward)\b/i.test(text)
    && /\b(purchase|order|buy|delivery)\b/i.test(text)) return true;
  if (/\bweek\b.*\bweek\b/i.test(text) &&
    /\b(?:and|but|then|instead)\s+(?:(?:require|place|make)\s+(?:an?\s+)?)?(?:order|purchase|buy|reorder)\b/i.test(text)) return true;
  if (/^(keep|set|cap|limit|ban|apply|add|change|replace|remove|never|require|use only|do not|don['’]?t)\b/i.test(text)) return false;
  return /\b(stock|restock|reorder|order|buy|on hand|space|shelf (?:spots?|life)|lead time|consumption|usage|improve|forecast|delivery|how many units)\b/i.test(text)
    && /^(what|when|why|how|where|which|is|are|do|can|could|should|show|tell|check|improve|help|next|current)\b/i.test(text);
}

function showStockRow(row) {
  state.stockWarehouse = "all";
  state.stockStatus = "all";
  state.stockSearch = "";
  setView("stock");
  selectStock(stockKey(row));
}

function closeAgnes() {
  $(".assistant-panel").classList.remove("open");
  $(".app-shell").classList.add("chat-closed");
  $("#chat-toggle").setAttribute("aria-expanded", "false");
}

async function sendChat(event, forcedMode, opportunity) {
  event?.preventDefault();
  if (state.busy || state.stockBusy) return;
  const input = $("#chat-input");
  const text = input.value.trim();
  const mode = forcedMode || $("#mode-select").value;
  const selected = forcedMode ? [] : [...state.selectedFiles];
  if (!text && selected.length === 0) return;
  const answer = !forcedMode && selected.length === 0 && ["auto", "insights"].includes(mode) ? chatStockAnswer(text) : null;
  if (answer) {
    showStockRow(answer.row);
    input.value = "";
    await submitStockData(null, answer.value);
    input.focus();
    return;
  }
  const warehouseReply = (state.insights?.products || []).some((row) =>
    row.warehouse.name.toLowerCase() === text.toLowerCase().replace(/[.!?]$/, ""));
  const stockRequest = !selected.length && (mode === "insights" || (mode === "auto" &&
    (state.guidedReplenishment || insightIntent(text) || (state.insightConversation &&
      (warehouseReply || (state.shelfSpotQuestion && /^\d+(?:\s+units?)?\.?$/i.test(text))
         || /^(and\b|what about\b|in\b)|\b(?:shelf )?spots?\b/i.test(text))))));
  state.busy = true;
  if (opportunity || !stockRequest || /\b(improve|fix|optimise|optimize|cancel)\b/i.test(text)) {
    state.stockProposal = null;
    clearApprovalButtons();
  }
  $(".send-button").disabled = true;
  $$(".chat-choice", messagesRoot).forEach((button) => { button.disabled = true; });
  input.value = "";
  addMessage("user", text || "Please review the attached files.", null, selected);
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 75_000);
  const progress = showThinking(controller);
  try {
    const files = await Promise.all(selected.map(readAsBase64));
    const route = mode === "preview" ? "/scenario" : stockRequest ? "/insights/chat" : "/message";
    const response = await request(route, { method: "POST", signal: controller.signal, body: JSON.stringify({ text, files, opportunity, advise_schedule: route === "/message" }) });
    if (!forcedMode && selected.length) {
      state.selectedFiles = state.selectedFiles.filter((file) => !selected.includes(file));
      renderPendingFiles();
    }
    progress.remove();
    const stockRow = response.analysis || (response.insight_products?.length === 1 ? response.insight_products[0] : null);
    state.insightConversation = stockRequest;
    state.guidedReplenishment = Boolean(response.guided_replenishment);
    state.shelfSpotQuestion = Boolean(stockRequest && response.needs_shelf_spot_size);
    const gap = response.missing || response.next_question;
    state.stockQuestionKey = stockRequest && stockRow && gap && gap.submittable !== false ? stockKey(stockRow) : null;
    if (response.type === "proposal") clearApprovalButtons();
    addMessage("assistant", response.text || "The service returned no message.", { ...response, stockRow, presentation: replyPresentation(response, text) });
    if (stockRequest && stockRow) {
      if (response.type === "proposal") {
        state.stockProposal = { key: stockKey(stockRow), response };
      }
      showStockRow(stockRow);
      if (gap?.field === "offers" && gap.submittable !== false) {
        addMessage("assistant", `Which supplier offers this product? ${gap.suppliers.map((supplier) => supplier.name).join(", ")}.`, { type: "question" });
      }
    }
    if (response.type === "proposal" || response.type === "scenario") {
      const currentRules = await request("/rules", { signal: controller.signal });
      state.rules = currentRules.rules || [];
      state.audit = currentRules.audit || [];
      $("#rule-count-nav").textContent = String(state.rules.length);
    }
  } catch (error) {
    progress.remove();
    addMessage("assistant", error.name === "AbortError"
      ? "Stopped waiting. No rule was approved. You can check stock or try the change again."
      : `I could not send that request: ${error.message}`);
  } finally {
    window.clearTimeout(timeout);
    state.busy = false;
    $(".send-button").disabled = false;
    input.focus();
  }
}

async function resetConversation() {
  if (!window.confirm("Reset the session? This removes approved rules and submitted data, and restores the original dataset.")) return;
  try {
    await request("/reset", { method: "POST", body: "{}" });
    stopListening();
    state.stockProposal = null;
    state.stockError = "";
    state.stockOfferDraft = null;
    state.stockQuestionKey = null;
    state.insightConversation = false;
    state.guidedReplenishment = false;
    state.shelfSpotQuestion = false;
    messagesRoot.innerHTML = `<div class="message assistant-message"><div class="message-avatar"><span class="agnes-orb"></span></div><div class="message-body"><div class="message-name">Agnes <span>NOW</span></div><p>New challenge session started. Send a planning request or attach a policy; I’ll show the rule and plan impact before approval.</p><div class="message-meta">Local challenge workspace</div></div></div>`;
    addListenControl($(".assistant-message p", messagesRoot));
    await refreshAll();
  } catch (error) {
    toast(error.message);
  }
}

$$('.nav-item[data-view]').forEach((button) => button.addEventListener("click", () => setView(button.dataset.view)));
window.addEventListener?.("hashchange", () => {
  const view = location.hash.slice(1);
  if (view !== state.view && $$(".nav-item[data-view]").some((item) => item.dataset.view === view)) setView(view);
});
$(".brand").addEventListener("click", (event) => {
  event.preventDefault();
  setView("stock");
});
$("#chat-form").addEventListener("submit", sendChat);
$("#chat-input").addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) sendChat(event);
});
$("#file-input").addEventListener("change", (event) => {
  for (const file of event.target.files) {
    if (!state.selectedFiles.some((item) => item.name === file.name && item.size === file.size && item.lastModified === file.lastModified)) {
      state.selectedFiles.push(file);
    }
  }
  event.target.value = "";
  renderPendingFiles();
});
function renderPendingFiles() {
  const list = $("#pending-files");
  list.hidden = !state.selectedFiles.length;
  list.innerHTML = state.selectedFiles.map((file, index) =>
    `<li><span>${escapeHTML(file.name)}</span><button type="button" data-remove-file="${index}" aria-label="Remove ${escapeHTML(file.name)}">Remove</button></li>`).join("");
  $$("[data-remove-file]", list).forEach((button) => button.addEventListener("click", () => {
    state.selectedFiles.splice(Number(button.dataset.removeFile), 1);
    renderPendingFiles();
    $("#file-input").focus();
  }));
}
$("#clear-chat").addEventListener("click", resetConversation);
$("#close-agnes").addEventListener("click", closeAgnes);
$$('.suggestion').forEach((button) => button.addEventListener("click", () => {
  $("#chat-input").value = button.dataset.prompt;
  $("#chat-input").focus();
}));

let previousScroll = 0;
viewRoot.addEventListener("scroll", () => {
  const top = viewRoot.scrollTop;
  if (top < 24 || top < previousScroll - 4) $(".topbar").classList.remove("is-scrolled");
  else if (top > 72 && top > previousScroll + 4) $(".topbar").classList.add("is-scrolled");
  previousScroll = top;
}, { passive: true });
if (window.matchMedia?.("(min-width: 901px)").matches) $("#chat-toggle").setAttribute("aria-expanded", "true");
refreshAll();
if (["signals", "connectors", "inventory"].includes(state.view)) refreshInventory();
window.setInterval?.(checkForNewReadings, 15000);
addListenControl($(".assistant-message p", messagesRoot));
window.addEventListener?.("keydown", (event) => {
  if (event.key === "Escape") $(".opening")?.classList.add("opening-dismissed");
});
