const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const element = {
  addEventListener() {},
  setAttribute() {},
  append() {},
  remove() {},
  insertAdjacentHTML() {},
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
  Intl, console, AbortController,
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
  assert.match(html, /not live rack readings/);
  assert.match(html, /2 units\/day/);
  assert.match(html, /6.7% of the recorded count/);
  assert.match(html, /Update stock count/);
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
  assert.equal(vm.runInContext('insightIntent("Should I buy Olive Oil in Hamburg?")', context), true);
  assert.equal(vm.runInContext('insightIntent("Order banana every three weeks")', context), true);
  assert.equal(vm.runInContext('insightIntent("Cancel the order for banana in week 2")', context), true);
  assert.equal(vm.runInContext('insightIntent("Do not order banana every three weeks")', context), false);
  assert.equal(vm.runInContext('insightIntent("No, I thought I could move the purchase to 1st week")', context), true);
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

test("an existing stock count can be corrected without a missing-data flag", async () => {
  context.fixture.products[0] = row;
  vm.runInContext('state.stockSelected = "1:1"; state.stockBusy = false', context);
  let submitted;
  context.fetch = async (path, options = {}) => {
    if (path === "/insights/data") submitted = JSON.parse(options.body);
    return {
      ok: true, headers: { get: () => "application/json" },
      json: async () => path === "/insights" ? context.fixture : { status: "ok" },
    };
  };
  await vm.runInContext('submitStockData(null, "0", true)', context);
  assert.deepEqual(submitted, { product_id: 1, warehouse_id: 1, field: "stock", value: "0" });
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

test("product rulebook groups locations and lists only matching policy clauses", () => {
  context.fixture.products = [
    row,
    { ...row, warehouse: { id: 2, name: "Munich" } },
    { ...row, product: { id: 2, name: "Other item" } },
  ];
  vm.runInContext(`state.ruleCatalog = { suppliers: { 5: "Supplier Five" }, offers: [{ ProductId: 1, SupplierId: 5 }] };
    state.rules = [{ id: "R1", name: "Stock policy", constraints: [
      { kind: "end_stock_min", scope: { product_ids: [1], warehouse_ids: [1] }, value: 12, unit: "units" },
      { kind: "order_line_max", scope: { exclude_product_ids: [1], supplier_ids: [5] }, value: 0, unit: "units" }
    ] }];`, context);
  const html = vm.runInContext("renderRules()", context);
  assert.match(html, /1 approved rule/);
  assert.match(html, /Keep at least.*12 units/);
  assert.match(html, /Munich<\/h3>\s*<p>Standard planning rules apply here/);
  assert.match(html, /Other item/);
  assert.match(html, /data-product-id="1"/);
  assert.match(html, /class="product-id">#1/);
  assert.doesNotMatch(html, /No orders|Rule lifecycle/);
});

test("search finds an exact product ID with or without a hash", () => {
  assert.equal(vm.runInContext('matchesProduct("#1", 1, "Banana Chips")', context), true);
  assert.equal(vm.runInContext('matchesProduct("1", 1, "Banana Chips")', context), true);
  assert.equal(vm.runInContext('matchesProduct("#1", 11, "Banana Chips")', context), false);
  assert.equal(vm.runInContext('matchesProduct("banana", 11, "Banana Chips")', context), true);
  assert.equal(vm.runInContext('matchesProduct("120 g", 11, "Banana Chips 120 g")', context), true);
});

test("mailbox shows supplier, product ID, past message and observed count", () => {
  context.mailbox = {
    mail_configured: true, mailbox: [{
      id: "1:2:3", product_id: 1, product: "Banana Chips", supplier: "Supplier Three", warehouse: "Munich",
      recipient: "ops@example.com", ready: true, out_of_stock: true, draft: "Confirm earliest delivery",
      last_requested_at: "2027-01-04T12:00:00Z",
      observation: { on_hand: 0, received_at: "2027-01-05T12:00:00Z" },
      messages: [{
        status: "sent", at: "2027-01-04T12:00:00Z", body: "Original <exact> text",
        observation: { on_hand: 3, received_at: "2027-01-04T11:00:00Z" },
      }],
    }],
  };
  const list = vm.runInContext("state.inventory = mailbox; state.mailThread = null; renderInventoryManager()", context);
  assert.match(list, /Supplier requests/);
  assert.match(list, /Ready to send/);
  assert.doesNotMatch(list, /mailbox-thread|Conversation history/);
  const html = vm.runInContext('state.mailThread = "1:2:3"; renderInventoryManager()', context);
  assert.match(html, /panel mailbox mailbox-split/);
  assert.match(html, /Banana Chips.*#1/);
  assert.match(html, /Supplier Three/);
  assert.match(html, /Original &lt;exact&gt; text/);
  assert.match(html, /Stock reading at the time: 3 units/);
  assert.match(html, /Confirm earliest delivery/);
  assert.match(html, />Send<\/button>/);
});

test("mailbox history groups messages by calendar week", () => {
  const groups = vm.runInContext(`mailboxGroups([
    { id: "a", messages: [{at: "2027-01-13T12:00:00"}] },
    { id: "b", messages: [{at: "2027-01-07T12:00:00"}] },
    { id: "c", messages: [{at: "2027-01-02T12:00:00"}] },
  ], new Date("2027-01-14T12:00:00")).map(([name]) => name).join(",")`, context);
  assert.equal(groups, "This week,Last week,Earlier");
});

test("signal chart totals orders by week and lists only the selected destination", () => {
  context.signals = { products: [
    { ...row, simulation: { series: [{ week: 1, demand: 50 }, { week: 2, demand: 40 }] } },
    { ...row, warehouse: { id: 2, name: "Munich" } },
  ] };
  context.signalOrders = [
    { ProductId: 1, WarehouseId: 1, SupplierId: 5, OrderWeek: 1, Quantity: 20 },
    { ProductId: 1, WarehouseId: 1, SupplierId: 5, OrderWeek: 1, Quantity: 30 },
    { ProductId: 1, WarehouseId: 2, SupplierId: 5, OrderWeek: 1, Quantity: 999 },
  ];
  const html = vm.runInContext("state.insights = signals; state.plannedOrders = signalOrders; renderSignals()", context);
  assert.match(html, /Week 1: 50 units ordered/);
  assert.match(html, /Demand forecast/);
  assert.match(html, /Supplier Five<\/td><td>Hamburg/);
  assert.doesNotMatch(html, /999/);
});

test("stock review explains an unchanged plan and compares a measured order cadence", () => {
  context.stockReview = {
    nightly_review: { reviewed_at: "2027-01-04T02:00:00Z", opportunities: {} },
    summary: { stockout_risk: 1 },
    products: [{
      ...row, status: "low", parameters: { ...row.parameters, inferred_cycle_days: 14 },
      methodology: { current_plan_available: true },
      simulation: { ...row.simulation, baseline: { avg_stock: 90, lost_units: 4 }, current: { avg_stock: 60, lost_units: 2 } },
    }],
  };
  const html = vm.runInContext('state.insights = stockReview; state.stockStatus = "all"; state.stockSearch = ""; renderStock()', context);
  assert.match(html, /Keep the current plan for now/);
  assert.match(html, /30 fewer units on average/);
  assert.match(html, /1 stock record may run low/);
  assert.match(html, /Check delivery timing/);
});

test("stock and replenishment questions get structured replies using recorded fields", () => {
  context.stockAnswer = { type: "answer", insight_products: [{
    ...row,
    parameters: { ...row.parameters, supplier: "Supplier Five", lead_time_days: 7, shelf_life_days: 365,
      buffered_restock: { order_by: "2027-01-08", shortage_date: "2027-01-17", buffer_days: 2 } },
  }] };
  const stock = vm.runInContext('replyPresentation(stockAnswer, "What stock is on hand?")', context);
  assert.deepEqual(Array.from(stock.rows[0]), ["Hamburg", "30 units", "2 units", "15 days"]);
  const restock = vm.runInContext('replyPresentation(stockAnswer, "When should I buy?")', context);
  assert.equal(restock.rows[0][1], "2027-01-08");
  assert.equal(vm.runInContext('replyPresentation(stockAnswer, "How much shelf space is saved?")', context), null);
});

test("replacement week comparison shows workload and explains an availability rejection", () => {
  const html = vm.runInContext(`renderScheduleAdvice({
    recommended_week: 1, options: [
      {week: 1, reason: "Preserves forecast availability", receiving: [{warehouse: "Hamburg", week: 3, already_scheduled: 200, added: 50}]},
      {week: 3, reason: "Would increase projected unmet demand in week 4."}
    ]
  })`, context);
  assert.match(html, /Week 1 · Recommended/);
  assert.match(html, /Hamburg, week 3: 200 already due \+ 50 moved/);
  assert.match(html, /unmet demand in week 4/);
});
