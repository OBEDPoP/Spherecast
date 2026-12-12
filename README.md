# Spherecast Challenge: Starter Kit

This kit belongs to the challenge **"Can Your AI Manage a Supply Chain with All Its Rules?"** (`challenge.pdf`). The brief says what to build. This README explains the data, the basic plan, the terms and the tests.

All companies, products, people and numbers are invented.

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

You need Python 3.10 or newer. Run these commands in the kit folder.

```
python -m venv .venv
source .venv/bin/activate
pip install -r planner/requirements.txt
```

Calculate the basic plan and check it (about 1 minute):

```
python planner/planner.py --db data/db.sqlite --out plan.json
python tests/checker.py --db data/db.sqlite --plan plan.json
```

Create `.env` from `.env.example`, set `OPENAI_API_KEY`, and optionally change `OPENAI_MODEL` (defaults to `gpt-6-luna`). Start Agnes:

```
cp .env.example .env
python service_skeleton/server.py
```

Open `http://localhost:8000` for the Agnes interface. The default **Ask Agnes** mode accepts stock questions and planning requests in the same conversation. **Propose rule** drafts a typed rule and candidate plan; the planner must approve it before it becomes active. **What-if preview** compares a temporary rule against the current approved plan. The challenge `/approve` interface is treated as the approval authority, but its caller identity is explicitly unverified.

The **Stock & usage** dashboard lists each product and warehouse with its planning-start stock, forecast use, coverage, predicted order and arrival, current stock rules, and data status. Select a row to inspect its projected stock and a hypothetical previous-cycle comparison. When a required input is missing, enter the requested detail; the service checks the updated plan before saving. The chart distinguishes the solver-checked candidate plan from the illustrative policy simulation. Clearance and stagnant stock are forecast-based proxies, not measured expiry or inventory age.

Try “When should I buy Olive Oil in Hamburg?” Agnes estimates the first shortage using recorded stock, open deliveries, and weekly forecast demand spread across each week. It subtracts the supplier’s lead time and a two-day delay allowance to estimate an order deadline. The result does not change the weekly plan. **Apply** and **Submit data** start scoped conversations; Agnes can use a confirmed number of units per shelf spot to convert estimated warehouse units freed into shelf-spot equivalents. Stock-band rules govern a shared product/warehouse stock pool; the reference supplier informs the formula but does not restrict purchasing.

The **nightly stock review** runs when the service starts and daily at **02:00 in the server’s local time** while the service is running (UTC in the default Docker image). It looks for surplus that can be trimmed from planned orders or avoided with a demand-based stock band. Trims reserve active stock floors and must pass the independent checker before being listed. **Improvement possible** marks lower projected average end-of-week stock and no increase in projected lost demand versus the approved plan. Where order history supports it, the row also compares with the previous ordering cycle. **Apply** rechecks the trimmed plan or solves and checks the simulated stock band. Only candidates that still reduce storage without increasing product or total forecast shortages reach approval. Review estimates are cleared after a plan or data change. **Run review now** rechecks the current baseline without changing the plan.

Run the example cases from a second terminal:

```
python tests/run_tests.py --url http://localhost:8000
```

The OpenAI model interprets messages and supported `.txt`, `.csv`, `.eml`, and `.pdf` attachments into a strict typed proposal. Deterministic checks validate it; CP-SAT calculates the plan. The final test supplies `OPENAI_API_KEY` as described in `INTERFACE.md`, section 1.

The same with Docker, with the CPU and memory limits of the final test:

```
docker build -t team .
docker run -p 8000:8000 --cpus=4 --memory=6g team
```

The Docker image accepts the API key as an environment variable, following the full command in `INTERFACE.md`, section 1.

## Langfuse Monitoring

Agnes is instrumented to send traces to Langfuse when the environment is configured.

1. Copy [.env.example](.env.example) to `.env` for local development.
2. Set `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` and, if needed, `LANGFUSE_BASE_URL`.
3. Optionally set `LANGFUSE_TRACING_ENVIRONMENT` (for example `development`, `staging` or `production`).
4. Set `LANGFUSE_ENABLED=false` to disable exporting traces from a local environment without Langfuse network access.

What gets traced:

- Every HTTP call to the service (`/health`, `/reset`, `/message`, `/approve`, `/plan`, `/rules`)
- Planning pipeline steps (`load_data`, `build_model`, `solve`)
- One Langfuse session per conversation reset, so related turns stay grouped together
- One model generation per interpretation, with usage and decision metadata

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

## How to Explain Agnes to the Judges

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
