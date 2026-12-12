# Agnes · Spherecast planning workspace

This kit belongs to the challenge **"Can Your AI Manage a Supply Chain with All Its Rules?"** (`challenge.pdf`). The brief says what to build. This README explains the data, the basic plan, the terms and the tests.

All companies, products, people and numbers are invented.

#Watch this to understand what also happens(Not the pitch):
Video: https://youtu.be/943PG7iPSuM

Presentation: https://github.com/karthek-git/chainex/blob/master/docs/Chainex-presentation.pptx

## What Agnes does and how we got there

The challenge is to turn planning instructions into rules the purchasing plan can follow. The starter kit supplied products, forecasts, stock, supplier offers, open orders, a CP-SAT planner, and an independent checker. We kept that baseline and built the step from a manager’s request to a checked, reviewable plan.

1. **Interpret the request.** A message or source document becomes a typed rule: product, warehouse, supplier or weeks, plus what to measure, its limit and the relevant source wording. Agnes asks when a required value is missing or the request has more than one plausible meaning.
2. **Check the rule and candidate plan.** The rule engine validates scope, units and timing against the dataset. It checks the proposed rule alongside approved rules, the stock balance, supplier lead times, minimum order quantities, and warehouse capacity. The independent checker recalculates the result from the proposed orders. A timeout is reported separately from a proven infeasible rule.
3. **Show the decision.** The manager sees the proposed change, affected products, and estimated cost or shortage impact before approving it. The system keeps the approved plan in place while the decision is pending.
4. **Turn the same data into day-to-day signals.** Stock & replenishment shows forecast demand, days of supply and when to order. Signal discovery charts demand and planned purchase orders by product and destination. The overnight review uses these same inputs to screen for lower inventory without higher projected shortages or a breach of existing rules.

This approach came from the [design comparison](research/solution-landscape-and-learning.md) and the [controlled interpretation evaluation](research/blind-api-model-evaluation.md). The key decision was to keep interpretation separate from the calculation and independent check: a plausible description alone is not evidence that a plan works.

Our development loop was **trace the request → reproduce the wrong result → add a regression test → recheck the plan**. The [solver-status regression](research/solver-status-regression.md) is an example: a search that ran out of time was separated from a plan proven impossible. We use the same approach for stock savings: an early estimate suggested cuts, but the checker found that they breached approved minimums. The nightly review now reserves those minimums before looking for a cut. We measure correctness of the resulting orders and active rules, cost versus the reference plan, response time, and whether Agnes asked for clarification when needed.

### What we measure

| Measure | How we calculate and use it |
|---|---|
| Average daily demand forecast | Total forecast units for a product and warehouse ÷ days covered by the forecast. The chart shows the original weekly forecasts alongside units ordered that week. |
| Days of supply | Recorded on-hand units ÷ average daily forecast demand, when demand is positive. The order-date calculation also takes open deliveries into account. |
| Order-by date | Estimate the first shortage day from opening stock, open deliveries, and weekly demand spread evenly across each week. Subtract the supplier’s delivery time and two extra days. If that falls before the planning start, flag that standard delivery may be too late. |
| Suggested stock buffer | Start with the larger of a lead-time-based demand reserve and a forecast-variability reserve, add two days of expected use, then cap it at demand over 20% of shelf life. This is a heuristic, not a measured service guarantee. |
| Storage savings | Compare average end-of-week stock under the approved and proposed plans. Before presenting an adjusted-arrival cut, check that it still respects the active rules. Divide estimated units freed by units per shelf spot only if the manager supplies that conversion. |
| Plan and monthly cost | Price planned quantities at the applicable supplier price; account for order fees, holding costs and projected shortages. The full planning objective also credits remaining stock. The monthly view reports the covered weeks of the next calendar month, not a supplier invoice. |

Connected stock readings show reported counts. They are distinct from forecast demand and do not tell us how many units were sold between readings. See the [pitch deck](presentation/agnes-pitch.pptx) for a walkthrough.

The 13 weeks are a planning horizon, not a purchase quantity or fixed ordering cycle. In **Signal discovery → Test a replenishment rule**, choose a product and destination, then enter an order week to skip, a maximum days-of-supply limit after delivery, or both. The planner checks active rules and suggests order weeks based on forecast demand, stock, open receipts, supplier lead times, and minimum order quantities. Compare the current and candidate trajectories before proposing or approving changes. The delivery cap is limited by recorded shelf life; the data does not include expiry by batch, so it cannot prove zero waste.

For a single skipped order week, Agnes checks moving the affected orders to the preceding and following weeks. It rules out moves that increase forecast unmet demand in any week for that product and location, or break approved rules. Among the eligible neighboring moves it recommends the one with the lower peak inbound volume, using planned order quantities and existing open receipts rather than live warehouse staffing. If both moves fail, it searches the full horizon with availability limits. A manager can preview a preferred adjacent week in Signal discovery; choosing it still requires the same checks and explicit rule approval.

## Models and Hosting

Page 5 of the brief says that you may use any models and any hosting stack. For the final test, the rules of this kit apply:

- **Free:** your frameworks, your orchestration, your architecture, your rule format and your solver. You may change or replace the planning program. As the brief says, coding agents may help you write the code, but each team member must be able to explain it.
- **Fixed for the final test:** your system uses only OpenAI models, through the key that we supply in `OPENAI_API_KEY`. We run it from your `Dockerfile` on our computer. It speaks the interface in `INTERFACE.md`.

We tell you at the start which OpenAI models you may use.

## Content

| Path | What it is |
|---|---|
| `challenge.pdf` | The challenge brief |
| `README.md` | This file: data model, basic plan, definitions |
| `INTERFACE.md` | The fixed interface of the final test, the case format and the scoring |
| `data/db.sqlite` | The dataset |
| `planner/planner.py` | The planning program: it calculates the basic plan with the solver CP-SAT |
| `tests/checker.py` | Checks a plan and calculates its cost. The final test uses it. |
| `tests/run_tests.py` | Plays the planner, talks to your system and scores it. The final test uses it. |
| `examples/cases/` | 17 example cases, each with its expected result: cases from all five levels and one long case with 10 turns (`ex-16`) |
| `examples/documents/` | The documents of the level 3 examples (`.eml`, `.pdf`, `.txt` and `.csv`) |
| `service_skeleton/`, `frontend/`, `Dockerfile` | Agnes service, typed AI rule interpreter, deterministic validation and planner, and chat interface |
| `bonus/` | Material for the two bonus tracks |

## Quick Start

Run these commands from the repository root. Python **3.12** matches the Docker image. If you already have a `.env` file, keep it and skip the copy command.

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r planner\requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

**macOS or Linux**

```sh
python3.12 -m venv .venv
./.venv/bin/python -m pip install -r planner/requirements.txt
test -f .env || cp .env.example .env
```

### Set up OpenAI-backed features

1. Create an [OpenAI API key](https://platform.openai.com/api-keys) in a project with API billing or credits and access to the model you intend to use. ChatGPT subscriptions and OpenAI API billing are separate.
2. Open `.env` in the repository root and set `OPENAI_API_KEY`. Use your own key on each installation, or have the server administrator configure it once if everyone uses the same hosted instance. Keep the key on the server; it is not entered in the browser and must not be committed.
3. `OPENAI_MODEL` defaults to `gpt-6-luna`. If your project does not have access to it, set `OPENAI_MODEL` to an OpenAI model ID your project can use that supports Structured Outputs. The final challenge may require the organizer’s model instead. Set `LANGFUSE_ENABLED=false` if you are not configuring tracing.
4. Start or restart Agnes:

   - Windows: `.\.venv\Scripts\python.exe service_skeleton\server.py`
   - macOS/Linux: `./.venv/bin/python service_skeleton/server.py`

5. Wait for `Ready on port 8000` and open [localhost:8000](http://localhost:8000) on the machine running Agnes. To test model access, ask **“Keep at least 20 units of Olive Oil 500 ml in Hamburg.”** This should enter the rule interpretation flow. A basic stock question uses local calculations and does not test the key. Stock analysis, the nightly review, and inventory charts work without a key.

If a rule request fails, check that the file is named `.env` (not `.env.txt`), the process was restarted after changing it, the configured API project has credits and model access, and the server can reach the OpenAI API. Check the server log for details without sharing your key.

**Listen** uses the AI-generated OpenAI `coral` voice through `gpt-4o-mini-tts` when the API project has access. The reply text is sent for speech generation only when Listen is pressed. If the voice service is unavailable, Agnes falls back to the browser’s speech voice and says so.

For inventory checks, replenishment questions, and comparable plan proposals, the reply leads with a short summary, then a table of recorded or calculated values and a next step where applicable. **Explanation** holds assumptions and context. Agnes keeps a plain-language answer when there is no reliable comparison to tabulate, and asks for the missing information rather than completing a table with guesses.

Ask “Should I buy Olive Oil in Hamburg?” for a forecast-based buying recommendation, or continue with “Can I move the purchase to week 1?” to check a different schedule. Agnes carries the product and warehouse into the guided flow and asks one question at a time: preview or propose a rule, supplier, and quantity. Quantity shortcuts use an existing order or a recorded supplier minimum; they are inputs to check, not claims about supplier inventory. The resulting table shows the verified order and delivery weeks. A partial product name resolves directly only when it uniquely matches the catalog; if several items match, use the product-ID buttons to choose.

Open `http://localhost:8000` for the Agnes interface. The default **Ask Agnes** mode accepts stock questions and planning requests in the same conversation. **Propose rule** drafts a typed rule and candidate plan; the planner must approve it before it becomes active. **What-if preview** compares a temporary rule against the current approved plan. The challenge `/approve` interface is treated as the approval authority, but its caller identity is explicitly unverified.

The **Stock & replenishment** dashboard lists on-hand inventory, forecast demand, days of supply, predicted order and arrival dates, and current stock rules by product and warehouse. Select a row to inspect its projected stock and a hypothetical previous-cycle comparison. When a required input is missing, enter the requested detail; the service checks the updated plan before saving. The chart distinguishes the solver-checked candidate plan from the illustrative policy simulation. Clearance and stagnant stock are forecast-based proxies, not measured expiry or inventory age.

Try “When should I buy Olive Oil in Hamburg?” Agnes estimates the first shortage using recorded stock, open deliveries, and weekly forecast demand spread across each week. It subtracts the supplier’s lead time and a two-day delay allowance to estimate an order deadline. The result does not change the weekly plan. **Apply** and **Submit data** start scoped conversations; Agnes can use a confirmed number of units per shelf spot to convert estimated warehouse units freed into shelf-spot equivalents. Stock-band rules govern a shared product/warehouse stock pool; the reference supplier informs the formula but does not restrict purchasing.

The **nightly stock review** runs when the service starts and daily at **02:00 in the server’s local time** while the service is running (UTC in the default Docker image). It looks for surplus that can be trimmed from planned orders or avoided with a demand-based stock band. Trims reserve active stock floors and must pass the independent checker before being listed. **Improvement possible** marks lower projected average end-of-week stock and no increase in projected lost demand versus the approved plan. Where order history supports it, the row also compares with the previous ordering cycle. **Apply** rechecks the trimmed plan or solves and checks the simulated stock band. Only candidates that still reduce storage without increasing product or total forecast shortages reach approval. Review estimates are cleared after a plan or data change. **Run review now** rechecks the current baseline without changing the plan.

Run the example cases from a second terminal:

```
python tests/run_tests.py --url http://localhost:8000
```

The OpenAI model interprets messages and supported `.txt`, `.csv`, `.eml`, and `.pdf` attachments into a strict typed proposal. Deterministic checks validate it; CP-SAT calculates the plan. The final test supplies `OPENAI_API_KEY` as described in `INTERFACE.md`, section 1.

To run locally with Docker, use the same `.env` setup and pass it to the container explicitly:

```sh
docker build -t agnes .
docker run --rm --env-file .env -p 127.0.0.1:8000:8000 --cpus=4 --memory=6g agnes
```

If you already run Agnes directly, stop that process or choose a different host port, for example `-p 127.0.0.1:8001:8000`. Follow [INTERFACE.md](INTERFACE.md) for the challenge deployment.

## Langfuse Monitoring

Agnes is instrumented to send traces to Langfuse when the environment is configured.

1. Copy [.env.example](.env.example) to `.env` for local development.
2. Set `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and, if needed, `LANGFUSE_BASE_URL`.
3. Optionally set `LANGFUSE_TRACING_ENVIRONMENT` (for example `development`, `staging` or `production`).
4. Set `LANGFUSE_ENABLED=false` to disable exporting traces from a local environment without Langfuse network access.

What gets traced:

- Manager workflows such as rule requests, plan previews, approvals, inventory imports, order releases, and mail actions. Health probes and static files do not create traces.
- Planning pipeline steps (`load_data`, `build_model`, `solve`)
- One Langfuse session per conversation reset, so related turns stay grouped together
- One model generation per interpretation, with usage and decision metadata
- **Listen**: the speech model, voice, character count, and audio size or error. The spoken text and generated audio are not stored in the trace.
- **Nightly stock review**: startup or scheduled trigger, completion status, and opportunity count. A manual review is recorded separately.
- **Replacement-week checks**: the skipped week, recommended week, and number of options that passed.

Look in the configured Langfuse project's `development` environment for `interpret-rule-request`, `generate-agnes-speech`, `run-nightly-stock-review`, and `preview-replenishment-schedule`. Stock lookups and the nightly calculation are deterministic and appear as spans, not model generations.

To avoid leaking large payloads, file names are traced but file contents are not.

## Data Model

```mermaid
erDiagram
    Supplier ||--o{ Supplier_Product : offers
    Product ||--o{ Supplier_Product : "is offered as"
    Supplier_Product ||--o{ Purchase_Order : "is ordered in"
    Warehouse ||--o{ Purchase_Order : receives
    Warehouse ||--o{ Stock : holds
    Product ||--o{ Stock : "is stored as"
    Warehouse ||--o{ Retailer : supplies
    Retailer ||--o{ Forecast : "expects sales in"
    Product ||--o{ Forecast : "is forecast in"

    Product { int Id PK
              text SKU
              text Name
              text Category
              int ShelfLifeDays
              real StorageCost
              real ShortageCost }
    Supplier { int Id PK
               text Name
               text Country
               real OrderCost }
    Supplier_Product { int SupplierId PK
                       int ProductId PK
                       real Price
                       int LeadTimeWeeks
                       int MinOrderQuantity }
    Warehouse { int Id PK
                text Name
                int Capacity }
    Retailer { int Id PK
               text Name
               int WarehouseId FK }
    Stock { int ProductId PK
            int WarehouseId PK
            int Quantity }
    Purchase_Order { int Id PK
                     text OrderNumber
                     int SupplierId FK
                     int ProductId FK
                     int WarehouseId FK
                     int Quantity
                     text OrderDate
                     text DeliveryDate
                     text Status }
    Forecast { int ProductId PK
               int RetailerId PK
               int Week PK
               int Quantity }
    Settings { text PlanningStart
               int PlanningWeeks }
```

| Table | What one row means | Rows |
|---|---|---|
| `Product` | A finished product that the company buys and sells. `ShelfLifeDays` is in days, `StorageCost` in euros per unit and week, `ShortageCost` in euros per missing unit. | 30 |
| `Supplier` | A company that sells products to us. `OrderCost` is the fixed cost of one order in euros. | 6 |
| `Supplier_Product` | A supplier can deliver this product. `Price` is in euros per unit, `LeadTimeWeeks` in weeks. A product can have several suppliers. | 45 |
| `Warehouse` | A place that stores products. `Capacity` is in units. | 2 |
| `Retailer` | A customer that sells our products. One warehouse supplies each retailer. | 5 |
| `Stock` | Units of a product in a warehouse at the planning start | 60 |
| `Purchase_Order` | One product in a past or open order. Rows with the same `OrderNumber` belong to one order. The history covers two years. `Status` is `open` when the delivery is still to come. | 612 |
| `Forecast` | Expected sales of a product at a retailer in one week, in units | 1,950 |
| `Settings` | The planning start and the number of planning weeks | 1 |

The plan covers weeks 1 to 13 of 2027. Week 1 starts on Monday, 4 January 2027.

The database has no table for rules. How you store rules is your decision, and you may add tables.

## How the Basic Plan Works

The planning program decides what to order, from which supplier, for which warehouse, in which week and how much. It minimizes the total cost:

**Total cost = purchase cost + order cost + storage cost + shortage cost − value of the remaining stock**

- **Delivery:** an order in week 1 with a lead time of 2 weeks is available at the start of week 3. Every order must arrive by week 13.
- **Open orders:** they arrive in the week of their delivery date. The plan cannot change them.
- **Minimum order quantity:** for each supplier, product, warehouse and week, an order line is either zero or at least this quantity.
- **Order cost:** it is paid once per supplier, warehouse and week, for any number of products.
- **Storage cost:** it is paid for each unit in stock at the end of a week.
- **Shortage cost:** stock must be sold when there is demand. Sales are lost only when the stock is empty, and each missing unit costs this amount.
- **Remaining stock:** each unit in stock at the end of week 13 is worth 80% of the lowest purchase price of the product, over all its suppliers.
- **Capacity:** at the end of a week, the stock in a warehouse cannot exceed its capacity.

The demand of a warehouse is the sum of the forecasts of its retailers.

The planning program uses fixed solver settings, so the same data always gives the same plan. A plan is defined by its new orders only. The checker calculates stock, lost sales and cost from them.

## Definitions for Rules

The checker uses these definitions when it tests your plan.

- **Order:** all products that one supplier gets for one warehouse in one week. An **order line** is one product in an order.
- **Weeks:** calendar weeks from Monday to Sunday. Week 1 starts on 4 January 2027, week 13 on 29 March 2027.
- **Months and quarter:** a week belongs to the month of its Monday. January is weeks 1 to 4, February weeks 5 to 8, March weeks 9 to 13. "This quarter" means weeks 1 to 13.
- **When an order counts:** a rule about orders, quantities or spending counts each order in the week in which it is placed, not in the week of its delivery.
- **Spend:** the purchase cost of the new order lines: quantity × price. The database has one price for each supplier and product. When a rule changes a price, spend uses the changed price. When a rule changes a price only for some weeks, the week in which the order is placed decides which price applies. Spend does not include the order cost, and it does not include the open orders.
- **Days of stock:** the stock divided by the average daily forecast of that product in that warehouse over all 13 weeks. Exactly: a stock of S units has at least N days when S × 91 ≥ N × (sum of the 13 weekly forecasts).
- **Safety stock:** the minimum stock at the end of each week. It applies from the first week in which a new order of the product can arrive.
- **Maximum stock:** in a week in which a new order arrives, the stock at the start of the week, after deliveries, may not be above the maximum. Existing stock and open orders alone do not break the rule.
- **Conditions on stock**, such as "less than 10 days": they use the stock at the start of the week, after deliveries.
- **Rules that change data:** when a rule changes a value, such as a price, a lead time or a capacity, all calculations use the changed value.

## Imperfect Data

Like real company data, the dataset has gaps and errors. We do not list them: finding them is part of the challenge.

- When a rule depends on a missing or wrong value, your system must say so. It must not guess or silently skip the value.
- A gap that no active rule needs does not stop the plan. For example, the planning program skips a supplier and product pair without a lead time and prints a warning.

## Tests and Scoring

`INTERFACE.md` describes the interface, the format of the case files and the scoring. In short:

- A test case is a short conversation. The test script sends the planner's messages, approves each proposal and checks the plan that your system returns.
- The checker tests the basic constraints, the checks of each active rule and the cost. Different plans can be equally good, so it never compares plans line by line.
- The example cases have the format and the difficulty of the final test, including a long case with 10 turns. The final test has about twice as many cases with other rules, other documents and other difficulties.
- If a call fails or takes too long, the turn and the rest of its case get 0 points (a problem with `GET /rules` is only noted). The final test also has a time limit for all cases together: `python tests/run_tests.py --max-minutes 120` runs the examples with it.
- The final test also words its rules differently. To test another wording of an example rule, copy its case file and change `say`: the checks and the reference cost stay valid as long as the meaning is the same.

## Inventory connections

Use **Documents → Add notes or files** to attach `.txt`, `.eml`, `.csv`, or `.pdf` files to an Agnes conversation. Files can be added in multiple selections before sending.

For stock readings, use **Connectors** to upload a CSV with `product_id,warehouse_id,on_hand,reorder_at`. A blank `reorder_at` tracks stock without triggering a request. Each import replaces the current snapshot, retaining the previous one for the Signal discovery replay. These observations do not overwrite the forecasts or reorder the planning database.

To connect an external system, generate a secret and set `INVENTORY_CONNECTOR_TOKEN` on the server. Use `Authorization: Bearer <token>` for:

- `POST /connectors/feed`: send `{"rows":[{"product_id":1,"warehouse_id":1,"on_hand":80,"reorder_at":100}]}`. IDs must already exist in the catalog.
- `GET /connectors/orders`: fetch explicitly released order requests, including the planned order date and a stable request `id` for deduplication.

**Inventory manager** groups correspondence by product, warehouse, and supplier. Out-of-stock items and upcoming contact dates appear first. The contact date uses the latest count, forecast use, supplier lead time, and two extra delivery days; zero stock or a reached reorder point makes the request due immediately. Drafts are ready up to three days before that date. Edit the subject and message before pressing **Send**. The thread retains the exact message, timestamp, and stock reading, and the next draft uses the last request date and any manually recorded reply. A planning reset keeps sent correspondence.

Sending is disabled unless the server has `INVENTORY_MAIL_TOKEN`, `INVENTORY_SMTP_HOST`, and `INVENTORY_SMTP_FROM` configured. Optional settings: `INVENTORY_SMTP_PORT` (default 587 with STARTTLS), `INVENTORY_SMTP_USER`, and `INVENTORY_SMTP_PASSWORD`. Enter the mail token on the send form. Use a test mailbox for the challenge. Agnes does not send automatically or connect to an inbox; paste replies into the appropriate thread.

The manager can also explicitly release a matching planned order using the connector token. The external system decides how to process the request and must deduplicate by `id`; Agnes does not place orders itself.

**Planning cockpit** estimates next calendar month’s cost from covered plan weeks, using planned quantities and effective supplier prices, order fees, forecast inventory holding costs, and estimated shortage losses. Weekly costs are assigned by week start. No estimate is shown outside the plan horizon.

## How to Explain Agnes to the Judges

The stock view puts day-to-day decisions first. **Average daily demand forecast** is expected demand in units per day. Select a product to see its days of supply, check its order date, or update the planning-start count. A saved count refreshes the estimates after the plan check. The [official Spherecast logo](https://www.spherecast.ai/) is bundled from the company website.

Open [the Agnes pitch deck](presentation/agnes-pitch.pptx) for a live demo walkthrough, presenter notes, and judge Q&A. The editable deck generator is in [`presentation/agnes-pitch.cjs`](presentation/agnes-pitch.cjs).

**What did we build?** The starter kit supplied the dataset, a basic CP-SAT planner, the checker, and example cases. We built the layer that turns planner messages and documents into typed rule proposals, validates them, compiles them into solver constraints, and shows the evidence and plan impact before approval. We also built the stock conversation and nightly review.

**Who writes the rule?** For an explicit policy, the planner provides the intent and the model fills a schema: rule kind, scope, value, units, and evidence. For a nightly opportunity, our deterministic code drafts a rule from forecast demand, planned deliveries, and projected stock. The model does not write executable code or purchase orders. The solver generates the orders; the checker verifies the plan; the planner decides whether the rule goes live.

**Why this design?** Policy interpretation is flexible, but stock constraints and checks must be reproducible. A typed rule lets the same implementation handle new products, warehouses, weeks, and values without new code. Missing facts produce questions or data gaps; infeasible plans and solver timeouts are reported separately. The stock review estimates capacity in units, and only converts to shelf spots when a planner supplies units per spot.

## What You Hand In

One link to your Git repository. Nothing else.

- If the repository is private, give read access to the account that we name at the start.
- At the code freeze, we clone the repository. We test the newest commit of its default branch at that time.
- The repository has a `Dockerfile` at its root that starts your system (see `INTERFACE.md`).
- Your system also has a simple way for a planner to talk to it, such as a chat. The final test uses only the interface, but the jury looks at this in your demo.
- Put the other deliverables of the brief into the repository too: your own evaluation, your decision log and your presentation. Say in the README of your repository where they are.
- Do not put an API key into the repository.

## Final Test

- We run your system on our computer from your `Dockerfile`, with our OpenAI API key in `OPENAI_API_KEY`. Use only OpenAI models.
- The data is the same `db.sqlite`. The rules are new.
- No code changes during the test. This applies to you and to your AI: the AI saves each rule as data, and code that you wrote before the test applies it.

## Bonus Tracks

| Folder | Track |
|---|---|
| `bonus/a_planner_changes/` | A: find the rules that nobody wrote down, from a log of past suggestions and what the planners did with them |
| `bonus/b_external_signal/` | B: from a news item to supplier inquiries, prepared supplier replies and new rules |

Each folder has its own README. The bonus tracks are not part of the automatic final test. They count in the jury's criteria.
