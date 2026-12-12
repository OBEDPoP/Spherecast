const state = {
  overview: null,
  rules: [],
  audit: [],
  cases: [],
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
  view: ["stock", "cockpit", "data", "rules", "documents", "cases", "signals"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "stock",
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
  if (estimate.too_late) return "Standard lead too late";
  return estimate.order_by || "No order needed";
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
      <div><span>Forecast use / day</span><b>${demandKnown ? formatValue(p.daily_use, " units") : "Missing"}</b></div>
      <div><span>Stock cover</span><b>${stockKnown && demandKnown ? formatValue(p.cover_days, " days") : "—"}</b></div>
      <div><span>Order by · includes 2-day buffer</span><b>${escapeHTML(orderDeadline(p))}</b></div>
      <div><span>Simulated policy arrival</span><b>${escapeHTML(p.next_arrival_date || "Not predicted")}</b></div>
      <div><span>Next scheduled arrival</span><b>${escapeHTML(p.next_scheduled_restock_date || "None recorded")}</b></div>
      <div><span>Supplier lead time</span><b>${formatValue(p.lead_time_weeks, " weeks")}</b></div>
      <div><span>Minimum order</span><b>${formatValue(p.minimum_order_quantity, " units")}</b></div>
      <div><span>Shelf life</span><b>${p.shelf_life_days > 0 ? formatValue(p.shelf_life_days, " days") : "Missing"}</b></div>
      <div><span>Open inbound</span><b>${formatValue(p.open_inbound, " units")}</b></div>
      <div><span>Suggested reorder point</span><b>${formatValue(p.reorder_point_units, " units")}</b></div>
      <div><span>Suggested order size</span><b>${formatValue(p.suggested_order_qty, " units")}</b></div>
    </div>
    <div class="stock-rule"><b>Current stock rules</b><span>${rules.length ? rules.map(escapeHTML).join(" · ") : "No custom stock rule; approved base plan applies."}</span></div>
    <div class="stock-rule"><button type="button" class="subtle-button" id="ask-stock-timing">Ask Agnes when to buy</button></div>
    <div class="stock-detail-content">${state.stockBusy ? `<div class="stock-progress" role="status">Checking the planning model… This can take several minutes.</div>` : ""}${row.methodology?.data_status ? `<div class="stock-data-gap"><p>${escapeHTML(row.methodology.data_status)}</p></div>` : ""}${dataForm}
      ${estimate ? `<div class="stock-recommendation">
        <b>Nightly review · about ${formatValue(estimate.storage_units)} units of storage could be freed</b>
        <p>${estimate.arrival_caps ? "Agnes found surplus it could trim from planned arrivals." : "A demand-based stock band uses less stock in the simulation."} Forecast lost units: ${formatValue(estimate.current_lost_units)} now → ${formatValue(estimate.estimated_lost_units)} estimated. ${estimate.previous_cycle_delta == null ? "" : `Against the simulated previous cycle: ${formatValue(Math.abs(estimate.previous_cycle_delta))} ${estimate.previous_cycle_delta >= 0 ? "fewer" : "more"} units held on average.`}</p>
        <p>Apply asks Agnes to ${estimate.arrival_caps ? "recheck the adjusted orders" : "solve and check the stock-band proposal"} against all active rules before showing the comparison for approval.</p>
      </div>` : ""}
      <div class="requirements"><b>Inputs used</b><div>${requirements || "No input details available."}</div></div>
      ${row.warnings?.length ? `<details class="stock-warnings"><summary>Optional data limitations (${row.warnings.length})</summary><ul>${row.warnings.map((item) => `<li>${escapeHTML(item.question)}</li>`).join("")}</ul></details>` : ""}
      <div class="chart-heading"><div><h3>Stock over the planning horizon</h3><p>End-of-week units · forecast-based, not live inventory</p></div></div>
      ${stockChart(row)}
      ${proposal ? stockCandidateComparison(row, proposal.candidate_analysis) : ""}
      ${stockComparison(row)}
      <p class="stock-method">Clearance is forecast sales divided by available units; stagnant stock is an excess-above-target proxy, not measured shelf age. Predictions use the planning snapshot and supplied forecast.</p>
      ${row.recommendation && !missing ? `<div class="stock-recommendation"><b>Suggested direction</b><p>${escapeHTML(row.recommendation)}</p></div>` : ""}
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

function renderStock() {
  const insights = state.insights;
  if (!insights) return `<div class="loading">Loading product and warehouse analysis…</div>`;
  if (insights.error) return `<div class="error-panel"><b>Stock analysis is unavailable.</b><br>${escapeHTML(insights.error)}<br>Check the service and refresh.</div>`;
  const all = insights.products || [];
  const review = insights.nightly_review;
  const opportunities = review?.opportunities || {};
  const warehouses = [...new Set(all.map((row) => row.warehouse.name))].sort();
  const query = state.stockSearch.trim().toLowerCase();
  const rows = all.filter((row) => (!query || `${row.product.name} ${row.product.category || ""} ${row.warehouse.name}`.toLowerCase().includes(query))
    && (state.stockWarehouse === "all" || row.warehouse.name === state.stockWarehouse)
    && (state.stockStatus === "all" || (state.stockStatus === "opportunity" && Boolean(opportunities[stockKey(row)]))
      || (state.stockStatus === "risk" ? ["stockout", "low", "excess"].includes(row.status) : row.status === state.stockStatus)));
  const selected = rows.find((row) => stockKey(row) === state.stockSelected) || rows[0];
  state.stockSelected = selected ? stockKey(selected) : null;
  const summary = insights.summary || {};
  return `${pageHeading("Stock & usage", "Review each product by warehouse, complete missing inputs, and compare a proposed policy before approval.", `<button class="subtle-button" data-action="refresh">Refresh analysis</button>`)}
    <section class="panel stock-review" aria-label="Nightly stock review">
      <div><b>Nightly stock review</b><p>${review ? `${Object.keys(opportunities).length} possible improvements · Last checked ${escapeHTML(new Date(review.reviewed_at).toLocaleString())}` : "No review for the current plan yet."} Runs at 02:00 server time.</p></div>
      <button class="subtle-button" data-action="stock-review" ${state.stockReviewBusy || state.stockBusy || state.busy ? "disabled" : ""}>${state.stockReviewBusy ? "Checking…" : "Run review now"}</button>
      ${review && !Object.keys(opportunities).length ? `<p>No verified arrival reductions or promising stock-band estimates under the current rules.</p>` : ""}
    </section>
    ${insights.has_pending_data ? `<div class="stock-data-gap"><b>Some submitted details are awaiting verification.</b><p>Complete the remaining missing inputs before those details can be applied to the plan.</p></div>` : ""}
    ${insights.plan_status === "unavailable" ? `<div class="stock-data-gap"><b>No verified plan is available.</b><p>Complete the missing source data before a candidate plan can be checked.</p></div>` : ""}
    <div class="stock-summary" aria-label="Stock analysis summary"><span><b>${formatValue(summary.products)}</b> product / warehouse rows</span><span><b>${formatValue(summary.stockout_risk)}</b> low cover or stockout risk</span><span><b>${formatValue(summary.excess)}</b> excess stock</span><span><b>${formatValue(summary.incomplete)}</b> need data</span></div>
    <section class="panel stock-list"><div class="panel-head"><h2>Products &amp; warehouses</h2><small>${rows.length} of ${all.length} rows</small></div>
      <div class="stock-toolbar"><label><span class="sr-only">Search products</span><input id="stock-search" class="search-input" type="search" value="${escapeHTML(state.stockSearch)}" placeholder="Search product or category"></label>
      <label><span class="sr-only">Filter by warehouse</span><select id="stock-warehouse" class="select"><option value="all">All warehouses</option>${warehouses.map((name) => `<option value="${escapeHTML(name)}" ${state.stockWarehouse === name ? "selected" : ""}>${escapeHTML(name)}</option>`).join("")}</select></label>
      <label><span class="sr-only">Filter by status</span><select id="stock-status" class="select"><option value="all" ${state.stockStatus === "all" ? "selected" : ""}>All statuses</option><option value="opportunity" ${state.stockStatus === "opportunity" ? "selected" : ""}>Improvement possible</option><option value="risk" ${state.stockStatus === "risk" ? "selected" : ""}>Needs attention</option><option value="incomplete" ${state.stockStatus === "incomplete" ? "selected" : ""}>Needs data</option><option value="healthy" ${state.stockStatus === "healthy" ? "selected" : ""}>On track</option></select></label></div>
      <p class="stock-table-hint">Scroll the table sideways for more measures and rules.</p>
      <div class="table-wrap stock-table-wrap"><table class="data-table stock-table"><thead><tr><th>Product / warehouse</th><th>On hand</th><th>Use / day</th><th>Cover</th><th>Order by*</th><th>Predicted arrival</th><th>Current stock rule</th><th>Status</th><th><span class="sr-only">Action</span></th></tr></thead><tbody>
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
            </div>` : `<span class="stock-no-opportunity">—</span>`;
        return `<tr class="${selected && stockKey(selected) === key ? "is-selected" : ""}">
          <td><button class="stock-product" data-stock-select="${key}"><b>${escapeHTML(row.product.name)}</b><small>${escapeHTML(row.warehouse.name)} · ${escapeHTML(row.product.category || "Uncategorized")} · ${stockStatus(row.status)}</small></button></td>
          <td>${stockMissing ? "Missing" : formatValue(p.stock_now)}</td>
          <td>${forecastMissing ? "Missing" : formatValue(p.daily_use)}</td>
          <td>${stockMissing || forecastMissing ? "—" : formatValue(p.cover_days, " d")}</td>
          <td>${escapeHTML(orderDeadline(p))}</td>
          <td>${escapeHTML(p.next_arrival_date || "—")}</td>
          <td class="stock-rule-cell">${escapeHTML((row.active_rule_names || []).join(", ") || "Base plan")}</td>
          <td><span class="stock-status ${escapeHTML(row.status)}">${stockStatus(row.status)}</span></td>
          <td>${rowActions}</td>
        </tr>`;
      }).join("") || `<tr><td colspan="9" class="stock-empty">No products match these filters. Try another search or warehouse.</td></tr>`}
      </tbody></table></div></section>
    ${selected ? stockDetail(selected) : `<div class="empty-state"><b>No product data available</b>Load products and forecasts to begin.</div>`}
    <p class="stock-disclaimer">*Order deadlines include a two-day delivery buffer. Stock is a planning snapshot; usage, dates and capacity are estimates. Rules take effect after approval.</p>`;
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
  const titles = { stock: "Stock & usage", cockpit: "Cockpit", data: "Data", rules: "Rules & policies", documents: "Documents", cases: "Evaluation cases", signals: "Signal discovery" };
  $("#top-title").textContent = titles[state.view] || "Cockpit";
  $("#plan-mode-label").textContent = state.stockBusy ? "Checking plan…" : "Current approved plan";
  $("#rule-count-nav").textContent = String(state.rules.length);
  $$(".nav-item[data-view]").forEach((button) => button.classList.toggle("active", button.dataset.view === state.view));
  const renderers = { stock: renderStock, cockpit: renderCockpit, data: renderData, rules: renderRules, documents: renderDocuments, cases: renderCases, signals: renderSignals };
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
}

$("#chat-toggle")?.addEventListener("click", () => {
  const panel = $(".assistant-panel");
  const open = panel.classList.toggle("open");
  $("#chat-toggle").setAttribute("aria-expanded", String(open));
});

function openAgnes() {
  $(".assistant-panel").classList.add("open");
  $("#chat-toggle").setAttribute("aria-expanded", "true");
}

function bindViewActions() {
  $$("[data-view]", viewRoot).forEach((button) => button.addEventListener("click", () => setView(button.dataset.view)));
  $("[data-action='refresh']", viewRoot)?.addEventListener("click", refreshAll);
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

async function submitStockData(event, answer) {
  event?.preventDefault();
  if (state.stockBusy || state.busy) return;
  const row = (state.insights?.products || []).find((item) => stockKey(item) === state.stockSelected);
  const missing = row?.missing?.[0];
  if (!missing) return;
  const value = answer ?? $("#stock-data-value", viewRoot).value;
  addMessage("user", missing.field === "offers" && state.stockOfferDraft.step === 0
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
      : "That detail is saved and verified. I can now check an improvement for this product."),
    { type: next ? "question" : "answer", stockRow: nextRow, mayImprove: !next && result.status === "ok" });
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

async function refreshAll() {
  try {
    const [overview, rules, cases, documents, insights] = await Promise.all([
      request("/data/overview"), request("/rules"), request("/cases"), request("/documents"),
      request("/insights").catch((error) => ({ error: error.message })),
    ]);
    state.overview = overview;
    state.rules = rules.rules || [];
    state.audit = rules.audit || [];
    state.cases = cases.cases || [];
    state.documents = documents.documents || [];
    state.insights = insights;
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
  if (/^(keep|set|cap|limit|ban|apply|add|change|replace|remove|never|require|use only|don.t order)\b/i.test(text)) return false;
  return /\b(stock|restock|reorder|order|buy|on hand|space|shelf (?:spots?|life)|lead time|consumption|usage|improve|forecast|delivery|how many units)\b/i.test(text)
    && /^(what|when|why|how|where|which|is|are|do|can|could|show|tell|check|improve|help|next|current)\b/i.test(text);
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
  $("#chat-toggle").setAttribute("aria-expanded", "false");
}

async function sendChat(event, forcedMode, opportunity) {
  event?.preventDefault();
  if (state.busy || state.stockBusy) return;
  const input = $("#chat-input");
  const text = input.value.trim();
  const mode = forcedMode || $("#mode-select").value;
  const selected = forcedMode ? [] : [...$("#file-input").files];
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
  const stockRequest = mode === "insights" || (mode === "auto" && !selected.length &&
    (insightIntent(text) || (state.insightConversation &&
      (warehouseReply || (state.shelfSpotQuestion && /^\d+(?:\s+units?)?\.?$/i.test(text))
        || /^(and\b|what about\b|in\b)|\b(?:shelf )?spots?\b/i.test(text)))));
  state.busy = true;
  if (opportunity || !stockRequest || /\b(improve|fix|optimise|optimize)\b/i.test(text)) {
    state.stockProposal = null;
    clearApprovalButtons();
  }
  $(".send-button").disabled = true;
  input.value = "";
  $("#file-label").textContent = "Attach file";
  addMessage("user", text || "Please review the attached file.", null, selected);
  const progress = addMessage("assistant", "I’m checking that now…");
  try {
    const files = await Promise.all(selected.map(readAsBase64));
    const route = mode === "preview" ? "/scenario" : stockRequest ? "/insights/chat" : "/message";
    const response = await request(route, { method: "POST", body: JSON.stringify({ text, files, opportunity }) });
    progress.remove();
    const stockRow = response.analysis || (response.insight_products?.length === 1 ? response.insight_products[0] : null);
    state.insightConversation = stockRequest;
    state.shelfSpotQuestion = Boolean(stockRequest && response.needs_shelf_spot_size);
    const gap = response.missing || response.next_question;
    state.stockQuestionKey = stockRequest && stockRow && gap && gap.submittable !== false ? stockKey(stockRow) : null;
    addMessage("assistant", response.text || "The service returned no message.", { ...response, stockRow });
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
      const currentRules = await request("/rules");
      state.rules = currentRules.rules || [];
      state.audit = currentRules.audit || [];
      $("#rule-count-nav").textContent = String(state.rules.length);
    }
  } catch (error) {
    progress.remove();
    addMessage("assistant", `I could not send that request: ${error.message}`);
  } finally {
    state.busy = false;
    $(".send-button").disabled = false;
    $("#file-input").value = "";
    input.focus();
  }
}

async function resetConversation() {
  if (!window.confirm("Reset the session? This removes approved rules and submitted data, and restores the original dataset.")) return;
  try {
    await request("/reset", { method: "POST", body: "{}" });
    state.stockProposal = null;
    state.stockError = "";
    state.stockOfferDraft = null;
    state.stockQuestionKey = null;
    state.insightConversation = false;
    state.shelfSpotQuestion = false;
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
$("#close-agnes").addEventListener("click", closeAgnes);
$$('.suggestion').forEach((button) => button.addEventListener("click", () => {
  $("#chat-input").value = button.dataset.prompt;
  $("#chat-input").focus();
}));

refreshAll();
