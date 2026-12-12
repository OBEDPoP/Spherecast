const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const element = {
  addEventListener() {},
  setAttribute() {},
  append() {},
  remove() {},
  files: [],
  focus() {},
  scrollIntoView() {},
  querySelector: () => element,
  querySelectorAll: () => [],
  classList: { toggle() {}, add() {}, remove() {} },
};
const context = vm.createContext({
  document: { querySelector: () => element, querySelectorAll: () => [], createElement: () => element },
  location: { hash: "" },
  history: { replaceState() {} },
  window: { setTimeout, clearTimeout },
  fetch: () => new Promise(() => {}),
  Intl, console,
});
vm.runInContext(fs.readFileSync("frontend/app.js", "utf8"), context);

const row = {
  product: { id: 1, name: "Test <product>", category: "Pantry" },
  warehouse: { id: 1, name: "Hamburg" },
  status: "healthy",
  status_reason: "Forecast only",
  requirements: [{ field: "stock", ok: true }, { field: "forecast", ok: true }],
  missing: [],
  active_rule_names: [],
  parameters: { stock_now: 30, daily_use: 2, cover_days: 15, next_order_date: "2027-01-04", next_arrival_date: "2027-01-18" },
  simulation: {
    series: [{ week: 1, current_ending: 28, baseline_ending: 25, improved_ending: 27 }],
    current: { order_count: 1, avg_stock: 28, stagnant_units: 0, clearance_rate: 0.5, stockout_weeks: 0, lost_units: 0 },
  },
  comparison: { order_count: { before: 2, after: 1 } },
};
context.fixture = {
  products: [row],
  summary: { products: 1, stockout_risk: 0, excess: 0, incomplete: 0 },
};
vm.runInContext("state.insights = fixture", context);

test("renders escaped product details and a clearly labelled forecast", () => {
  const html = vm.runInContext("renderStock()", context);
  assert.match(html, /Test &lt;product&gt;/);
  assert.doesNotMatch(html, /Test <product>/);
  assert.match(html, /2027-01-18/);
  assert.match(html, /forecast-based, not live inventory/);
  assert.match(html, /Previous-cycle estimate/);
  assert.doesNotMatch(html, />Improve<\/button>/);
});

test("nightly estimates show an Apply button only for eligible rows", () => {
  context.fixture.nightly_review = {
    id: "review", reviewed_at: "2027-01-04T02:00:00+00:00",
    opportunities: { "1:1": { storage_units: 24, current_lost_units: 0, estimated_lost_units: 0 } },
  };
  const html = vm.runInContext("renderStock()", context);
  assert.match(html, /Improvement possible<\/button>/);
  assert.match(html, /data-stock-apply="1:1"/);
  assert.match(html, /24 fewer units held on average/);
  delete context.fixture.nightly_review;
  assert.doesNotMatch(vm.runInContext("renderStock()", context), /data-stock-apply/);
});

test("missing data is shown instead of an improvement action", () => {
  context.fixture.products[0] = {
    ...row, status: "incomplete",
    requirements: [{ field: "stock", ok: false }, { field: "forecast", ok: true }],
    missing: [{ field: "stock", label: "Current stock", question: "How many units?" }],
  };
  const html = vm.runInContext("renderStock()", context);
  assert.match(html, /Submit data/);
  assert.match(html, /How many units\?/);
  assert.match(html, /id="stock-data-value"/);
  assert.doesNotMatch(html, />Improve<\/button>/);
});

test("unsupported gaps never offer a nonfunctional save form", () => {
  context.fixture.products[0] = {
    ...row, status: "incomplete",
    missing: [{ field: "forecast", label: "Forecast", question: "Add a forecast.", submittable: false }],
  };
  const html = vm.runInContext("renderStock()", context);
  assert.match(html, /View missing data/);
  assert.doesNotMatch(html, /id="stock-data-form"/);
});

test("candidate chart uses the solver plan, not the hypothetical policy", () => {
  context.fixture.products[0] = row;
  context.candidate = {
    candidate_analysis: { simulation: {
      series: [{ week: 1, current_ending: 31 }],
      current: { order_count: 2, avg_stock: 31, stagnant_units: 0, clearance_rate: 0.7, stockout_weeks: 0, lost_units: 0 },
    } },
  };
  vm.runInContext('state.stockProposal = {key: "1:1", response: candidate}', context);
  const chart = vm.runInContext("stockChart(fixture.products[0])", context);
  assert.match(chart, /Candidate plan · pending/);
  assert.doesNotMatch(chart, /Suggested policy estimate/);
  assert.match(chart, />31<\/td>/);
});

test("improve starts a scoped conversation and displays the pending proposal", async () => {
  let call;
  context.fetch = async (path, options = {}) => {
    if (path === "/insights/chat") call = { path, body: JSON.parse(options.body) };
    return {
      ok: true,
      headers: { get: () => "application/json" },
      json: async () => (path === "/insights/chat" ? { type: "proposal", text: "Candidate rule", analysis: row } : {}),
    };
  };
  await vm.runInContext("improveStock(fixture.products[0])", context);
  assert.equal(call.path, "/insights/chat");
  assert.match(call.body.text, /Improve .+ Test <product> in Hamburg/);
  assert.equal(vm.runInContext("state.stockProposal.response.type", context), "proposal");
});

test("Apply sends the exact nightly review and row scope to Agnes", async () => {
  let payload;
  context.fetch = async (path, options) => {
    assert.equal(path, "/insights/chat");
    payload = JSON.parse(options.body);
    return {
      ok: true, headers: { get: () => "application/json" },
      json: async () => ({ type: "decline", text: "The opportunity expired." }),
    };
  };
  await vm.runInContext('askAgnes("Check this opportunity", { review_id: "review-1", product_id: 1, warehouse_id: 1 })', context);
  assert.deepEqual(payload.opportunity, { review_id: "review-1", product_id: 1, warehouse_id: 1 });
});

test("natural stock questions use the assistant and explicit rules stay with the rule interpreter", () => {
  assert.equal(vm.runInContext('insightIntent("When should I buy Olive Oil?")', context), true);
  assert.equal(vm.runInContext('insightIntent("What is current stock?")', context), true);
  assert.equal(vm.runInContext('insightIntent("Keep 30 days of safety stock for drinks")', context), false);
});

test("supplier offer details are collected one at a time", async () => {
  const missing = {
    field: "offers", label: "Supplier offer", question: "Add an offer.",
    submittable: true, suppliers: [{ id: 2, name: "Supplier Two" }],
  };
  context.fixture.products[0] = { ...row, status: "incomplete", missing: [missing] };
  vm.runInContext('state.stockSelected = "1:1"; state.stockOfferDraft = null; renderStock()', context);
  assert.match(vm.runInContext("renderStock()", context), /Which supplier offers this product/);

  let submitted;
  context.fetch = async (path, options = {}) => {
    if (path === "/insights/data") submitted = JSON.parse(options.body);
    const data = path === "/insights" ? context.fixture : path === "/insights/data" ? { status: "pending_verification" } : {};
    return { ok: true, headers: { get: () => "application/json" }, json: async () => data };
  };
  context.formEvent = { preventDefault() {} };
  for (const value of ["2", "5.25", "3", "100"]) {
    element.value = value;
    await vm.runInContext("submitStockData(formEvent)", context);
  }
  assert.equal(submitted.field, "offers");
  assert.equal(submitted.supplier_id, "2");
  assert.equal(submitted.price, "5.25");
  assert.equal(submitted.lead_time_weeks, "3");
  assert.equal(submitted.min_order_quantity, "100");
});

test("forecast submission keeps the specified retailer and week", async () => {
  context.fixture.products[0] = {
    ...row, status: "incomplete",
    missing: [{ field: "forecast", label: "Forecast", question: "Week 3?", submittable: true, retailer_id: 8, week: 3 }],
  };
  vm.runInContext('state.stockSelected = "1:1"; state.stockBusy = false', context);
  let submitted;
  context.fetch = async (path, options = {}) => {
    if (path === "/insights/data") submitted = JSON.parse(options.body);
    const data = path === "/insights" ? context.fixture : path === "/insights/data" ? { status: "pending_verification" } : {};
    return { ok: true, headers: { get: () => "application/json" }, json: async () => data };
  };
  element.value = "0";
  await vm.runInContext("submitStockData(formEvent)", context);
  assert.equal(submitted.field, "forecast");
  assert.equal(submitted.retailer_id, 8);
  assert.equal(submitted.week, 3);
  assert.equal(submitted.value, "0");
});

test("unverified draft data is not labelled as an approved plan", () => {
  context.fixture.products[0] = {
    ...row,
    methodology: { current_plan_available: false, draft_pending: true, data_status: "Includes unverified data." },
  };
  vm.runInContext("state.stockProposal = null", context);
  const html = vm.runInContext("renderStock()", context);
  assert.match(html, /Includes unverified data/);
  assert.match(html, /Awaiting data/);
  assert.doesNotMatch(vm.runInContext("stockChart(fixture.products[0])", context), /Current approved plan/);
});
