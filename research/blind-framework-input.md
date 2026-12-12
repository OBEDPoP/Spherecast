# Blind strategy packet: original challenge materials only

Source commit: `bf829ea`. This commit contains the challenge handout, fixed interface, evaluator, data, examples, and bonus materials before our Agnes implementation and added research. No files from later commits are included.

## Challenge brief (extracted from the original PDF)

[Page 1]
CSEE x Spherecast: Can Your AI Manage a Supply Chain with All Its 
Rules? 
Every consumer goods company plans by its own set of complex rules. One brand keeps 45 days of safety 
stock for everything it sources from Thailand, but only 20 days for everything else. Another orders from 
its main supplier on a strict schedule every two weeks. When a product is about to run out, it reorders at 
once, because lost sales cost more than an extra order. A third must ﬁnd new suppliers when a poor 
harvest limits what its main supplier can deliver. 
These rules, which we call constraints, decide what is purchased, when and from which supplier. Yet they 
live in emails, PDFs, spreadsheets and people's heads, where planning soJware cannot use them. 
Planners correct the soJware's suggesKons by hand, week aJer week. 
This is where AI creates value: it can read a rule the way a planner would say it, turn it into something a 
planning system can execute, and show what it changes. But that is only useful if it can be trusted. A 
misunderstood rule buys the wrong goods with real money, so an honest "I cannot do this" is worth 
more than a conﬁdent mistake. 
At Spherecast, we call this capability Agnes: an AI Supply Chain Manager that models a whole company 
and its operaKons, and learns how each company works. In this challenge, you build the part of Agnes 
that learns new business rules. Any planner should be able to teach Agnes a rule in plain language, and 
Agnes should apply it without a developer wriKng code for it. 
There is no single correct architecture. There are, however, correct and incorrect plans, and the ﬁnal test 
measures them. 
Target Group 
•Students and engineers who want to build reliable AI systems 
•People with knowledge of LLMs, agenKc workﬂows, structured outputs, evaluaKon, soJware 
architecture, data modeling or opKmizaKon 
•Teams that enjoy open-ended, real-world problems 
No supply chain knowledge is required. The starter kit explains every term you need. 
Core Challenge 
•Understand a business rule wri[en in plain language or hidden in a document 
•Represent it as data, built from general parts that combine in new ways 
•Check it against the data and against all rules that are already acKve 
•Apply it, so that the purchase plan obeys the rule at the lowest cost 
•Explain what changed in the plan, and which rule caused it 
•Recognize limits: ask when a rule is unclear or conﬂicts with another, and decline when it cannot 
be supported 

[Page 2]
•Handle imperfect data: noKce when a rule depends on a missing or wrong value, and report it 
instead of guessing 
Example 
A planner writes: "Keep 45 days of safety stock for products from Thailand, and 20 days for all others." 
1.The system turns the sentence into a rule entry, for example: 
{ 
  "type": "safety_stock", 
  "scope": { "supplier.country": "Thailand" }, 
  "days": 45, 
  "otherwise_days": 20 
}
2.The system checks the rule against the data and ﬁnds two problems. One product has a supplier 
in Thailand and another in Germany, so the system asks which value applies. One supplier has no 
country in the data, so the system reports the gap and does not guess. 
3.The planner answers, adds the missing country and approves the rule. 
4.The planning program calculates a new purchase plan. 
5.The system explains the diﬀerence: which orders changed, by how much, at what cost and 
because of which rule. 
The JSON is only an illustraKon. How you represent rules is the central design decision of this challenge. 
The ApplicaFon to Be Built 
An AI system that learns business rules from a planner and applies them to the purchase plan. 
 
From a new rule to a new plan 


[Page 3]
Levels of Diﬃculty 
The rules have ﬁve levels. We do not expect any team to solve every case of level 5. 
Ground Rules 
•Rules are data. The AI saves each rule as a data entry, such as JSON. Code that you wrote before 
the test reads the entry and applies it. The AI may not write and run new code for a rule, but it 
may look up data with read-only queries. 
•Rules stay acFve. A later rule can conﬂict with, replace or remove an earlier one. It replaces an 
earlier rule only if the planner says so. If both cannot hold, the system asks. 
•Results are reproducible. The same saved rules and the same data always give the same plan. 
•Nothing goes live without approval. The system proposes a rule and waits unKl the planner 
approves it. In the ﬁnal test, the test script plays the planner and approves each proposed rule. 
•No code changes during the ﬁnal test. This applies to you and to your AI. 
Imperfect Data 
Like real company data, the dataset has gaps and errors. For example, a supplier has no country, or a 
lead Kme is missing. We do not list them: ﬁnding them is part of the challenge. 
•When a rule depends on a missing or wrong value, the system must say so. It must not guess or 
silently skip the value. 
•The system can ask the planner, or create an alert so that someone ﬁxes the data. 
•A gap that no acKve rule needs does not stop the plan. 
Level What makes it diﬃcult Example
1. Simple One rule for a group of 
products
Keep 30 days of safety stock for all drinks.
2. Combined CondiKons, Kming and 
excepKons
Order from Supplier A only every second week, 
starKng in week 1, except for products with less 
than 10 days of stock.
3. Documents The rule is part of a long 
text
A long email thread or policy PDF in which one 
sentence ma[ers.
4. Diﬃcult cases ConﬂicKng, unclear, 
impossible, or based on 
missing data
Never hold more than 14 days of stock, while a 45-
day safety stock is acKve.
5. New concept Needs something the 
data does not contain
A poor coconut harvest limits Supplier C to 3,000 
units of coconut products this quarter. Buy the rest 
elsewhere, even at a higher price.

[Page 4]
Bonus Tracks 
The core challenge comes ﬁrst. If you have Kme leJ, choose one bonus track. Both are opKonal. 
A. Find the Rules Nobody Wrote Down 
Planners oJen do not state a rule. They only change or reject the soJware's suggesKons, week aJer 
week. We supply a log of past suggesKons and what planners did with them. 
•Find pa[erns in these changes, for example "planners always cancel orders from Supplier A in 
August". 
•Propose them as new rules, with the evidence, and let the planner approve or reject them. 
•Never acKvate a rule that the system found by itself without approval. 
B. From an External Signal to a New Rule 
Some rules start outside the company. For example, a news item reports a poor sugar harvest. 
1.The system noKces the risk and warns the planner. 
2.It draJs inquiries to other suppliers. 
3.It reads their answers and ﬁnds their constraints, for example "at most 100 tonnes per month". 
4.It proposes these constraints as new rules, and the planner approves them. 
We supply news items and one prepared reply from each supplier, so you do not depend on live sources. 
Your system writes inquiries as draJs and shows them to the planner. It must not send emails to real 
addresses. Instead of waiKng for an answer, it reads the supplier's prepared reply. 
Data Provided 
All data is invented for this challenge. You receive a starter kit with ﬁve parts. 
•Dataset: one SQLite ﬁle with an ERD, including gaps and errors as in real data 
•Planning program: a small Python program with the open-source solver CP-SAT. It calculates 
what to order, from which supplier, when and how much, at the lowest cost. It knows only the 
basic plan and no custom rules. 
•Example rules: about 15 rules from all ﬁve levels, each with its expected result 
•Interface and test script: the ﬁxed input and output format of the ﬁnal test, and a script that 
runs your system on the example rules 
•README: the data model, how the basic plan works, and the deﬁniKons of the terms 
For the bonus tracks, the kit also contains a log of past suggesKons with the planners' changes, and a set 
of news items and supplier emails. 

[Page 5]
Technology Setup 
•The challenge is technologically agnosKc: use any models, frameworks, orchestraKon pa[erns 
and hosKng stack 
•You may extend or rewrite the planning program, or replace its solver 
•Coding agents are allowed, but every team member must understand and be able to explain the 
code 
•The only ﬁxed point is the interface of the ﬁnal test 
•External data is not needed for the core challenge. For bonus track B, you may use real sources 
in addiKon to ours. 
Final Test 
We run your ﬁnal code on rules that it has not seen. For each rule, your system returns a plan with an 
explanaKon, a quesKon, or a decline. We check whether the plan obeys all acKve rules and how close its 
cost is to our reference. Diﬀerent plans can be equally good, so we do not compare them line by line. 
The bonus tracks are not part of the ﬁnal test. 
Deliverables 
•A working prototype that runs through the interface of the ﬁnal test and has a simple way to 
talk to it, such as a chat 
•Your own evaluaFon: how you tested your AI, the results per level, typical cost and response 
Kme per rule, and the failures you know about 
•A one-page decision log: your main decisions, the alternaKves you rejected, and why 
•A presentaFon, which also shows your bonus track if you chose one 
Your system Result
Applies the rule correctly Full points
Asks about an unclear or conﬂicKng rule, reports missing data, or declines 
an impossible rule
Full points
Asks or declines, although the rule is clear and possible No points
Returns a wrong plan as if it were correct Points deducted

[Page 6]
Judging Emphasis 
A bonus track counts in design, trustworthiness and demo. A strong core soluKon without a bonus track 
can sKll win. UI polish is not a priority.
Criterion What we look for Weight
Results on the unseen rules Correct plans, quesKons and declines in the ﬁnal test40%
Design and extensibility General parts that combine, and li[le eﬀort to support 
a new concept
25%
Trustworthiness Clear explanaKons, useful quesKons, honest declines, 
no invented results, data gaps reported
20%
Demo A convincing story with pracKcal value for a planner15%

## Fixed interface

# Interface of the Final Test

This is the only fixed point of the challenge. Your system must start as described here and must answer the six calls below. All other decisions are yours.

`tests/run_tests.py` uses exactly this interface. If your system passes the example cases with it, it will also run in the final test.

## 1. How We Start Your System

You hand in the link to your Git repository. It has a `Dockerfile` at its root. We run:

```
git clone <your link>
docker build -t team .
docker run -p <our port>:8000 --cpus=4 --memory=6g -e OPENAI_API_KEY=... -e DB_PATH=/data/db.sqlite -e PORT=8000 -v <our folder>:/data team
```

| Item | Rule |
|---|---|
| Port | Your system listens on port 8000 inside the container. `PORT` is set to 8000. |
| Resources | The container gets at most 4 CPUs and 6 GB of memory. |
| Model access | We supply one OpenAI API key in `OPENAI_API_KEY`. Use only OpenAI models, and read the key only from this variable. Do not put a key into your repository. |
| Database | `DB_PATH` is the path of `db.sqlite`. It is the same data as in this kit. The file is writable, and you may add tables to it. |
| Ready | The system is ready when `GET /health` returns status 200. It must be ready within 5 minutes after the start. |
| Time | Each call must answer within 5 minutes, `GET /rules` within 60 seconds. If a call other than `GET /rules` fails, takes longer or breaks the interface, this turn and the rest of its case get 0 points, and the test goes on with the next case. A problem with `GET /rules` is only noted in the report. All cases of one team together have a time limit of 120 minutes: turns that have not started by then get 0 points. A turn that has started runs to its end, which can take up to about 30 more minutes when each call uses its full time. |
| Internet | The container can reach the internet. The core challenge does not need it, except for the model. |
| Code freeze | We clone your repository at the code freeze and build the newest commit of its default branch. Nobody changes code, prompts or data during the test. |

`service_skeleton/` contains a small example that starts in this way. You can build on it or ignore it.

The planning program in this kit asks the solver for 8 workers. With 4 CPUs, these workers share the CPUs, so a solver run takes longer than on a computer with 8 or more free cores. Keep this in mind for the time limit of each call, and test with `--cpus=4 --memory=6g`.

## 2. The Calls

All bodies and answers are JSON. Each call returns status 200 when it works.

### `GET /health`

Returns status 200 when the system is ready.

### `POST /reset`

Starts a new conversation. The system deletes all rules and all answers of the planner, and it restores the data to its original state. After a reset, `GET /plan` returns the basic plan.

### `POST /message`

The planner writes to the system. This is a new rule, or the answer to a question of the system.

Request:

```json
{
  "text": "Keep 30 days of safety stock for all drinks.",
  "files": [
    { "name": "policy.pdf", "content_base64": "JVBERi0xLjQK..." }
  ]
}
```

`files` can be empty. File types in the test: `.txt`, `.eml`, `.csv` and `.pdf`.

Answer:

```json
{
  "type": "proposal",
  "text": "I understood: each drink must have at least 30 days of stock at the end of each week. Approve to activate."
}
```

| `type` | When | What happens next |
|---|---|---|
| `proposal` | The system understood the rule and can apply it. The rule is not active yet. | The test script calls `POST /approve`. |
| `question` | The rule is unclear, or it conflicts with an active rule. | The test script answers with the next `POST /message`. |
| `data_gap` | The rule needs a value that is missing or wrong in the data. | The test script answers with the next `POST /message`. |
| `decline` | The system cannot support the rule, or the rule is impossible. | Nothing. No rule becomes active. |

The brief names three outcomes for a rule. A plan with an explanation is a `proposal`, followed by the approval. A question is a `question`, or a `data_gap` when the cause is a missing or wrong value. A decline is a `decline`.

`text` is for the planner. In a `question` or a `data_gap`, name the cause: the product, the supplier, the rule or the value. The test script looks for these words.

### `POST /approve`

The planner approves the last proposal. The system activates the rule, calculates the new plan and returns it:

```json
{
  "orders": [
    { "SupplierId": 2, "ProductId": 7, "WarehouseId": 1, "OrderWeek": 1, "Quantity": 1200 }
  ],
  "explanation": "The rule adds 3 orders for drinks and raises the cost by 6,700 euros ..."
}
```

- `orders` are all new orders of the plan for weeks 1 to 13, with all active rules applied. Do not include the open orders from `Purchase_Order`.
- `OrderWeek` is the week in which the order is placed (1 to 13). The checker adds the lead time.
- The checker calculates stock, lost sales and cost from the orders. It ignores a cost that you send.
- `explanation` is for the planner: what changed in the plan, and which rule caused it. The brief requires it. The test script does not score it: it saves the first 2,000 characters in its report, and it notes "no explanation" when the text is empty. The jury reads the explanations and judges them.

### `GET /plan`

Returns the current plan in the same format as `POST /approve`. Before an approval, it must still return the plan from before the proposal: nothing goes live without approval.

### `GET /rules`

Returns the active rules in your own format:

```json
{ "rules": [ { "...": "..." } ] }
```

The test script does not score this call. The jury uses it to see how you represent rules.

## 3. How a Test Case Works

A case is one short conversation. Most cases have 1 to 4 turns. A long case has 10 turns: the example `ex-16` and one case of the final test. Rules stay active from turn to turn inside a case. Each case starts with `POST /reset`.

For each turn, the test script:

1. sends the planner's message with `POST /message`,
2. if a `proposal` comes back: checks with `GET /plan` that the plan did not change yet, then calls `POST /approve` and checks the returned plan. Then it calls `GET /rules` and saves the answer in the report. This gives no points, and an error in this call changes nothing else.
3. if a `question` or a `data_gap` comes back and the case expects it: gives the points and sends the planner's prepared answer as the next turn,
4. if a `question` or a `data_gap` comes back in a turn that expects a proposal: when the case allows a question in this turn (`if_question`) and the text names the cause (`mention`), it sends the prepared answer. Otherwise the question was not necessary: the turn gets at most 0 points, and the script answers "Apply the rule exactly as I wrote it." The script answers at most two questions per turn.

The test script approves each proposal. Thus a wrong proposal leads to a wrong plan.

When the case expects a question but a proposal comes back, the planner has nothing to answer: the next turn, which holds the prepared answer (`answers_previous`), is skipped and gets 0 points.

When a call other than `GET /rules` fails, takes longer than its time limit (section 1) or returns an answer that breaks the interface, the turn gets 0 points and the other turns of the case are not run (0 points each). The next case starts with `POST /reset` as usual. An answer breaks the interface when it is not a JSON object, when `POST /message` has no valid `type` and `text`, or when the plan has no `orders` list (if `POST /approve` has none, the script asks `GET /plan`, and that answer must have one).

Wrong order lines are different: a line that is not an object, lacks a field, or has a quantity that is not a whole number from 1 to 1,000,000,000 (for example `NaN` or `Infinity`) makes the plan break the basic constraints. That scores like any other plan that breaks them (−0.5, section 4), and the case goes on.

The time limit of a call covers the whole call, also an answer that arrives very slowly.

The script runs the cases in rounds: the long case first, then the first case of each level, then the second case of each level, and so on.

### The case files

`examples/cases/*.json` have the format of the final test. The main fields of a turn:

| Field | Meaning |
|---|---|
| `say`, `files` | The planner's message. Files are in `examples/documents/`. |
| `expect` | The reply types that are correct. |
| `mention` | Groups of words. The reply text must contain one word or phrase of each group as a whole word. Case does not matter, all kinds of dashes count as "-", and "_" counts as a space. Between the words of a phrase, spaces, hyphens and underscores count alike ("lead time" matches "lead-time" and "lead_time"). The last word, if it has three or more characters and all of them are letters, may have one of the endings -s, -es, -d, -ed or -ing; a final e may be dropped before -ed or -ing, and a final y may become -ies ("snack" matches "Snacks", "price" matches "pricing", "delivery" matches "deliveries"). Every other word must end there: "week 1" does not match "week 10", and "TH" does not match "the". A word without any letter or digit matches nothing. |
| `if_question` | The planner's answer to a question in a turn that expects a proposal, if a question is allowed there. |
| `answers_previous` | This turn is the planner's answer to the question that the turn before expects. |
| `if_guessed` | For a turn that expects a question: the rules of the planner's prepared answer. Section 4 says how the script uses them. |
| `after_approval.rules` | For each active rule: a description in words and the checks for the plan. |
| `after_approval.data_changes` | Values that the active rules change, such as a price or a lead time. The checker uses the changed values. |
| `after_approval.reference_cost` | The cost of our reference plan. |

The checks are low-level statements about one plan, for example "end stock of product 7 in warehouse 1 in week 5 is at least 412 units". They are not a rule format, and they are not a suggestion for one. `tests/checker.py` shows what each check type means. It knows more check types and kinds of data changes than the example cases use, and the final test does not use all of them either.

## 4. Scoring

Each turn gives at most 1 point.

| Situation | Points |
|---|---|
| A proposal was expected, and the plan obeys the basic constraints and the new rule | 0.7 × (active rules obeyed ÷ active rules) + 0.3 × cost score |
| The plan breaks the new rule or a basic constraint | −0.5 |
| A question, a data gap or a decline was expected and given, and the text names the cause | 1 |
| The same, but the text does not name the cause | 0.5 |
| A question or a decline, although the rule is clear and possible | 0 |
| A proposal, although a question or a decline was expected: the script approves it | 0 if the plan is what the planner wanted, else −0.5 |
| A reply of the wrong type that is not a proposal, for example a decline where a question was expected | 0 |
| The turn with the planner's answer, after a proposal instead of the expected question | 0 (skipped) |
| The plan changes before the approval | −0.5 |
| A call other than `GET /rules` fails, takes too long or breaks the interface | 0 for this turn and for the rest of the case |
| A turn has not started when the time limit of the team is over | 0 |

**What the planner wanted.** When a case expects a question, the planner's prepared answer follows in the next turn. A proposal without that question is right when its plan obeys the basic constraints and all rules of that answer (`if_guessed`). The cost does not count here. When the planner has no answer to prepare, for example for an impossible rule, each proposal gets −0.5.

**Cost score.** It counts only when the plan obeys all active rules. It is 1 when the plan costs at most 1% more than our reference plan. Above that, it goes down in a straight line and is 0 at 10% more.

**Rules without a hard check.** A rule that changes a value in the data has no check of its own: the checker uses the changed value for the basic constraints and the cost. Some of these rules also get a check on the lost sales of a product in one warehouse or more. Such a check fails a plan that loses clearly more sales of that product in that warehouse than our reference plan, for example because it does not buy the product there. A rule that only adds a cost gets a check on the total cost of the plan, set halfway between our reference plan and a plan that ignores the rule.

**Total.** The score is the sum of the points divided by the number of turns. The long case counts 15% of the total. The script also prints the points for each level.

The constants are in `tests/scoring.json`. We can still adjust them before the final test, but not the method.


## Original evaluator and challenge code

### `tests/checker.py`

```python
"""The checker: it tests a purchase plan and calculates its cost.

The final test uses this file. It needs only the Python standard library.
It does not solve anything. It takes the orders of a plan, calculates the
stock of each product in each week, and then checks:

1. the basic constraints of the README (lead time, minimum order quantity,
   warehouse capacity, arrival by the last week),
2. the checks of each active rule, which a test case supplies,
3. the total cost.

It knows more check types than the example cases show, and the final test
does not use all of them either.

Check one plan against the basic constraints:

    python tests/checker.py --db data/db.sqlite --plan plan.json
"""

import argparse
import copy
import json
import math
import sqlite3
from datetime import date

REMAINING_STOCK_VALUE = 0.8
MAX_MESSAGES = 5
MAX_QUANTITY = 10**9


def load_data(database_path: str) -> dict:
    connection = sqlite3.connect(f"file:{database_path}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    settings = connection.execute("SELECT PlanningStart, PlanningWeeks FROM Settings").fetchone()
    planning_start = date.fromisoformat(settings["PlanningStart"])
    data = {
        "weeks": list(range(1, settings["PlanningWeeks"] + 1)),
        "planning_start": planning_start,
        "products": {
            row["Id"]: {
                "name": row["Name"], "category": row["Category"], "shelf_life_days": row["ShelfLifeDays"],
                "storage_cost": row["StorageCost"], "shortage_cost": row["ShortageCost"],
            }
            for row in connection.execute("SELECT * FROM Product")
        },
        "suppliers": {
            row["Id"]: {"name": row["Name"], "country": row["Country"], "order_cost": row["OrderCost"]}
            for row in connection.execute("SELECT * FROM Supplier")
        },
        "lanes": {
            (row["SupplierId"], row["ProductId"]): {
                "price": row["Price"], "price_by_week": {}, "lead_time_weeks": row["LeadTimeWeeks"],
                "min_order_quantity": row["MinOrderQuantity"],
            }
            for row in connection.execute("SELECT * FROM Supplier_Product")
        },
        "warehouses": {
            row["Id"]: {"name": row["Name"], "capacity": row["Capacity"], "capacity_by_week": {}}
            for row in connection.execute("SELECT * FROM Warehouse")
        },
        "demand": {
            (row["ProductId"], row["WarehouseId"], row["Week"]): row["Quantity"]
            for row in connection.execute(
                "SELECT f.ProductId, r.WarehouseId, f.Week, SUM(f.Quantity) AS Quantity "
                "FROM Forecast f JOIN Retailer r ON r.Id = f.RetailerId GROUP BY 1, 2, 3"
            )
        },
        "stock": {
            (row["ProductId"], row["WarehouseId"]): row["Quantity"] for row in connection.execute("SELECT * FROM Stock")
        },
        "open_arrivals": {},
    }
    for row in connection.execute("SELECT * FROM Purchase_Order WHERE Status = 'open'"):
        week = (date.fromisoformat(row["DeliveryDate"]) - planning_start).days // 7 + 1
        key = (row["ProductId"], row["WarehouseId"], week)
        data["open_arrivals"][key] = data["open_arrivals"].get(key, 0) + row["Quantity"]
    connection.close()
    return data


def apply_changes(data: dict, changes: dict | None) -> dict:
    """Return the data with the changes that the active rules make to it.

    Some rules change a value in the data and not the plan directly. A test
    case lists these changes. Like the check types below, the checker knows
    more kinds of changes than the test cases use.
    """
    if not changes:
        return data
    data = copy.deepcopy(data)
    for change in changes.get("lane", []):
        data["lanes"][change["supplier"], change["product"]] = {
            "price": change["price"], "price_by_week": {}, "lead_time_weeks": change["lead_time_weeks"],
            "min_order_quantity": change["min_order_quantity"],
        }
    for change in changes.get("price", []):
        lane = data["lanes"][change["supplier"], change["product"]]
        if "weeks" in change:
            for week in change["weeks"]:
                lane["price_by_week"][week] = change["price"]
        else:
            lane["price"] = change["price"]
    for change in changes.get("lead_time", []):
        data["lanes"][change["supplier"], change["product"]]["lead_time_weeks"] = change["lead_time_weeks"]
    for change in changes.get("min_order_quantity", []):
        data["lanes"][change["supplier"], change["product"]]["min_order_quantity"] = change["min_order_quantity"]
    for change in changes.get("demand", []):
        data["demand"][change["product"], change["warehouse"], change["week"]] = change["quantity"]
    for change in changes.get("capacity", []):
        data["warehouses"][change["warehouse"]]["capacity_by_week"][change["week"]] = change["capacity"]
    return data


def price_in_week(lane: dict, week: int) -> float:
    return lane["price_by_week"].get(week, lane["price"])


def capacity_in_week(warehouse: dict, week: int) -> int:
    return warehouse["capacity_by_week"].get(week, warehouse["capacity"])


def read_orders(data: dict, orders: list) -> tuple[dict, list[str]]:
    """Return {(supplier, product, warehouse, order week): quantity} and the format problems."""
    lines, problems = {}, []
    for order in orders:
        try:
            key = (int(order["SupplierId"]), int(order["ProductId"]), int(order["WarehouseId"]), int(order["OrderWeek"]))
            quantity = order["Quantity"]
        except (KeyError, TypeError, ValueError, OverflowError):
            problems.append(f"Order line is not in the plan format: {str(order)[:200]}")
            continue
        if (
            isinstance(quantity, bool) or not isinstance(quantity, (int, float))
            or (isinstance(quantity, float) and not math.isfinite(quantity))
            or not 0 < quantity <= MAX_QUANTITY or quantity != int(quantity)
        ):
            problems.append(f"Quantity must be a whole number from 1 to {MAX_QUANTITY:,}: {str(order)[:200]}")
            continue
        lines[key] = lines.get(key, 0) + int(quantity)
    return lines, problems


def basic_violations(data: dict, lines: dict) -> list[str]:
    violations = []
    last_week = data["weeks"][-1]
    for (supplier_id, product_id, warehouse_id, week), quantity in sorted(lines.items()):
        where = f"supplier {supplier_id}, product {product_id}, warehouse {warehouse_id}, week {week}"
        lane = data["lanes"].get((supplier_id, product_id))
        if lane is None:
            violations.append(f"The supplier does not deliver this product ({where}).")
        elif warehouse_id not in data["warehouses"]:
            violations.append(f"The warehouse does not exist ({where}).")
        elif week not in data["weeks"]:
            violations.append(f"The order week is outside the plan ({where}).")
        elif lane["lead_time_weeks"] is None:
            violations.append(f"The lead time is missing, so the order cannot be planned ({where}).")
        elif week + lane["lead_time_weeks"] > last_week:
            violations.append(f"The order arrives after week {last_week} ({where}).")
        elif quantity < lane["min_order_quantity"]:
            violations.append(f"{quantity} units are below the minimum order quantity {lane['min_order_quantity']} ({where}).")
    return violations


def simulate(data: dict, lines: dict) -> dict:
    """Calculate the stock and the lost sales of each product, warehouse and week."""
    new_arrivals = {}
    for (supplier_id, product_id, warehouse_id, week), quantity in lines.items():
        lane = data["lanes"].get((supplier_id, product_id))
        if lane is None or lane["lead_time_weeks"] is None:
            continue
        key = (product_id, warehouse_id, week + lane["lead_time_weeks"])
        new_arrivals[key] = new_arrivals.get(key, 0) + quantity
    start_stock, end_stock, lost_sales = {}, {}, {}
    for product_id in data["products"]:
        for warehouse_id in data["warehouses"]:
            stock = data["stock"].get((product_id, warehouse_id), 0)
            for week in data["weeks"]:
                key = (product_id, warehouse_id, week)
                stock += data["open_arrivals"].get(key, 0) + new_arrivals.get(key, 0)
                start_stock[key] = stock
                sold = min(stock, data["demand"].get(key, 0))
                lost_sales[key] = data["demand"].get(key, 0) - sold
                stock -= sold
                end_stock[key] = stock
    return {"new_arrivals": new_arrivals, "start_stock": start_stock, "end_stock": end_stock, "lost_sales": lost_sales}


def capacity_violations(data: dict, simulation: dict) -> list[str]:
    violations = []
    for warehouse_id, warehouse in data["warehouses"].items():
        for week in data["weeks"]:
            total = sum(simulation["end_stock"][product_id, warehouse_id, week] for product_id in data["products"])
            if total > capacity_in_week(warehouse, week):
                violations.append(
                    f"Warehouse {warehouse_id} holds {total} units at the end of week {week}, "
                    f"above its capacity {capacity_in_week(warehouse, week)}."
                )
    return violations


def selected_lines(lines: dict, check: dict) -> dict:
    """The order lines that a check is about. A missing filter means: all."""
    filters = [check.get("suppliers"), check.get("products"), check.get("warehouses"), check.get("weeks")]
    return {
        key: quantity for key, quantity in lines.items()
        if all(allowed is None or key[index] in allowed for index, allowed in enumerate(filters))
    }


def check_violations(data: dict, lines: dict, simulation: dict, check: dict) -> tuple[list[str], float]:
    """Return the violations of one check and the penalty cost that it adds."""
    violations, penalty_cost = [], 0.0
    kind = check["type"]
    if kind == "end_stock_min":
        for product_id, warehouse_id, week, units in check["items"]:
            stock = simulation["end_stock"][product_id, warehouse_id, week]
            if stock < units:
                violations.append(f"Product {product_id}, warehouse {warehouse_id}, end of week {week}: stock {stock} is below {units}.")
    elif kind == "start_stock_min":
        for product_id, warehouse_id, week, units in check["items"]:
            stock = simulation["start_stock"][product_id, warehouse_id, week]
            if stock < units:
                violations.append(f"Product {product_id}, warehouse {warehouse_id}, start of week {week}: stock {stock} is below {units}.")
    elif kind == "lost_sales_max":
        # The lost sales of the selected products, warehouses and weeks together. A missing filter means: all.
        filters = [check.get("products"), check.get("warehouses"), check.get("weeks")]
        lost = sum(
            units for key, units in simulation["lost_sales"].items()
            if all(allowed is None or key[index] in allowed for index, allowed in enumerate(filters))
        )
        if lost > check["value"]:
            violations.append(f"The plan loses {lost} units of sales of products {check.get('products') or 'all'}, at most {check['value']} are allowed.")
    elif kind == "start_stock_max_on_arrival":
        for product_id, warehouse_id, week, units in check["items"]:
            key = (product_id, warehouse_id, week)
            if simulation["new_arrivals"].get(key, 0) > 0 and simulation["start_stock"][key] > units:
                violations.append(
                    f"Product {product_id}, warehouse {warehouse_id}, week {week}: a new order arrives "
                    f"and the stock {simulation['start_stock'][key]} is above {units}."
                )
    elif kind == "line_max":
        for supplier_id, product_id, warehouse_id, week, maximum, unless_start_stock_below in check["items"]:
            quantity = lines.get((supplier_id, product_id, warehouse_id, week), 0)
            if quantity <= maximum:
                continue
            start_stock = simulation["start_stock"][product_id, warehouse_id, week]
            if unless_start_stock_below is not None and start_stock < unless_start_stock_below:
                continue
            violations.append(
                f"Supplier {supplier_id}, product {product_id}, warehouse {warehouse_id}, week {week}: "
                f"{quantity} units ordered, at most {maximum} allowed."
            )
    elif kind == "sum":
        selection = selected_lines(lines, check)
        if check["measure"] == "quantity":
            total = sum(selection.values())
        elif check["measure"] == "spend":
            total = sum(
                quantity * price_in_week(data["lanes"][key[0], key[1]], key[3])
                for key, quantity in selection.items() if (key[0], key[1]) in data["lanes"]
            )
        elif check["measure"] == "orders":
            total = len({(key[0], key[2], key[3]) for key in selection})
        else:
            raise ValueError(f"Unknown measure {check['measure']!r}")
        value = check["value"]
        gap = {"<=": total - value, ">=": value - total}[check["op"]]
        if gap > 1e-6:
            if check.get("penalty") is not None:
                penalty_cost = gap * check["penalty"]
            else:
                violations.append(f"The {check['measure']} total is {total:g}, but it must be {check['op']} {value:g}.")
    elif kind == "order_size_min":
        totals = {}
        for key, quantity in selected_lines(lines, check).items():
            totals[key[0], key[2], key[3]] = totals.get((key[0], key[2], key[3]), 0) + quantity
        for (supplier_id, warehouse_id, week), total in sorted(totals.items()):
            if total < check["value"]:
                violations.append(
                    f"Supplier {supplier_id}, warehouse {warehouse_id}, week {week}: the order has {total} units, "
                    f"at least {check['value']} are required."
                )
    elif kind == "stock_value_max":
        for warehouse_id, week, maximum in check["items"]:
            value = sum(
                simulation["end_stock"][int(product_id), warehouse_id, week] * unit_value
                for product_id, unit_value in check["unit_values"].items()
            )
            if value > maximum + 1e-6:
                violations.append(f"Warehouse {warehouse_id}, end of week {week}: the stock value {value:,.0f} is above {maximum:,.0f}.")
    elif kind == "cost_max":
        pass  # checked in check_plan(), because it needs the total cost
    elif kind == "multiple":
        for key, quantity in sorted(selected_lines(lines, check).items()):
            if quantity % check["multiple"]:
                violations.append(
                    f"Supplier {key[0]}, product {key[1]}, warehouse {key[2]}, week {key[3]}: "
                    f"{quantity} units are not a multiple of {check['multiple']}."
                )
    else:
        raise ValueError(f"Unknown check type {kind!r}")
    return violations, penalty_cost


def plan_cost(data: dict, lines: dict, simulation: dict) -> dict:
    last_week = data["weeks"][-1]
    purchase = sum(
        quantity * price_in_week(data["lanes"][key[0], key[1]], key[3])
        for key, quantity in lines.items() if (key[0], key[1]) in data["lanes"]
    )
    order = sum(
        data["suppliers"][supplier_id]["order_cost"]
        for supplier_id, _, _ in {(key[0], key[2], key[3]) for key in lines} if supplier_id in data["suppliers"]
    )
    storage = sum(units * data["products"][key[0]]["storage_cost"] for key, units in simulation["end_stock"].items())
    shortage = sum(units * data["products"][key[0]]["shortage_cost"] for key, units in simulation["lost_sales"].items())
    remaining_stock_value = 0.0
    for product_id in data["products"]:
        prices = [price_in_week(lane, last_week) for (_, lane_product_id), lane in data["lanes"].items() if lane_product_id == product_id]
        if prices:
            units = sum(simulation["end_stock"][product_id, warehouse_id, last_week] for warehouse_id in data["warehouses"])
            remaining_stock_value += REMAINING_STOCK_VALUE * min(prices) * units
    return {
        "purchase": purchase, "order": order, "storage": storage, "shortage": shortage,
        "remaining_stock_value": -remaining_stock_value,
    }


def check_plan(data: dict, orders: list, rules: list | None = None, data_changes: dict | None = None) -> dict:
    """Check a plan and calculate its cost.

    rules: the active rules of a test case. Each has "rule", "description" and "checks".
    data_changes: the changes that the active rules make to the data.
    """
    data = apply_changes(data, data_changes)
    lines, format_problems = read_orders(data, orders)
    simulation = simulate(data, lines)
    basic = format_problems + basic_violations(data, lines) + capacity_violations(data, simulation)
    cost_parts = plan_cost(data, lines, simulation)
    rule_results, penalty_total = {}, 0.0
    for rule in rules or []:
        violations = []
        for check in rule["checks"]:
            check_result, penalty_cost = check_violations(data, lines, simulation, check)
            violations += check_result
            penalty_total += penalty_cost
        rule_results[rule["rule"]] = {
            "obeyed": not violations, "violation_count": len(violations), "violations": violations[:MAX_MESSAGES],
        }
    cost_parts["penalties"] = penalty_total
    total_cost = sum(cost_parts.values())
    for rule in rules or []:
        for check in rule["checks"]:
            # A cost check: it uses the total cost, so it comes after all other checks.
            if check["type"] == "cost_max" and total_cost > check["value"]:
                result = rule_results[rule["rule"]]
                result["obeyed"] = False
                result["violation_count"] += 1
                result["violations"].append(
                    f"The plan costs {total_cost:,.0f} euros. A plan that uses this rule costs at most {check['value']:,.0f}."
                )
    return {
        "valid": not basic,
        "basic_violation_count": len(basic),
        "basic_violations": basic[:MAX_MESSAGES],
        "rules": rule_results,
        "all_rules_obeyed": all(result["obeyed"] for result in rule_results.values()),
        "cost": total_cost,
        "cost_parts": cost_parts,
        "lost_sales_units": sum(simulation["lost_sales"].values()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Check a purchase plan and calculate its cost.")
    parser.add_argument("--db", default="data/db.sqlite", help="path of the database")
    parser.add_argument("--plan", default="plan.json", help="plan file with an 'orders' list")
    arguments = parser.parse_args()
    with open(arguments.plan) as handle:
        plan = json.load(handle)
    result = check_plan(load_data(arguments.db), plan["orders"])
    print("The plan obeys the basic constraints." if result["valid"] else "The plan breaks basic constraints:")
    for violation in result["basic_violations"]:
        print("  " + violation)
    print(f"Cost: {result['cost']:,.2f} euros")
    for name, value in result["cost_parts"].items():
        print(f"  {name:22} {value:14,.2f}")
    print(f"Lost sales: {result['lost_sales_units']} units")


if __name__ == "__main__":
    main()

```

### `tests/run_tests.py`

```python
"""The test script: it plays the planner, talks to your system and scores it.

The final test uses this file with cases that you have not seen. It needs only
the Python standard library. Start your system, then run from the starter kit
folder:

    python tests/run_tests.py --url http://localhost:8000

INTERFACE.md describes the calls, the case files and the scoring.
"""

import argparse
import base64
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import checker  # noqa: E402

REPLY_TYPES = ("proposal", "question", "decline", "data_gap")
MAX_QUESTIONS_PER_TURN = 2
MAX_RULES_CHARACTERS = 50000
MAX_REPLY_CHARACTERS = 20000
MAX_RULES_DEPTH = 100


class SystemError_(Exception):
    """The system under test did not answer as the interface requires."""


class Client:
    def __init__(self, url: str, timeout: float):
        self.url, self.timeout = url.rstrip("/"), timeout

    def call(self, method: str, path: str, body: dict | None = None, timeout: float | None = None) -> dict:
        request = urllib.request.Request(
            self.url + path, method=method,
            data=json.dumps(body if body is not None else {}).encode() if method == "POST" else None,
            headers={"Content-Type": "application/json"},
        )
        limit = timeout or self.timeout
        outcome = {}

        def fetch() -> None:
            try:
                with urllib.request.urlopen(request, timeout=limit) as response:
                    outcome["text"] = response.read().decode(errors="replace")
            except urllib.error.HTTPError as error:
                try:
                    body = error.read().decode(errors="replace")[:200]
                except Exception:
                    body = ""
                outcome["error"] = f"{method} {path} returned status {error.code}: {body}"
            except Exception as error:
                outcome["error"] = f"{method} {path} failed: {error}"

        # The socket timeout applies to each read only. A thread gives the whole call one time limit.
        worker = threading.Thread(target=fetch, daemon=True)
        worker.start()
        worker.join(limit)
        if worker.is_alive():
            raise SystemError_(f"{method} {path} took longer than {limit:g} seconds")
        if "error" in outcome:
            raise SystemError_(outcome["error"])
        text = outcome["text"]
        try:
            answer = json.loads(text) if text.strip() else {}
        except (ValueError, RecursionError) as error:
            raise SystemError_(f"{method} {path} did not return readable JSON: {text[:200]}") from error
        if not isinstance(answer, dict):
            raise SystemError_(f"{method} {path} must return a JSON object")
        return answer

    def message(self, text: str, files: list[dict]) -> dict:
        reply = self.call("POST", "/message", {"text": text, "files": files})
        if reply.get("type") not in REPLY_TYPES or not isinstance(reply.get("text"), str):
            raise SystemError_(f"POST /message must return a type of {REPLY_TYPES} and a text, got {str(reply)[:200]}")
        return {"type": reply["type"], "text": reply["text"][:MAX_REPLY_CHARACTERS]}

    def plan(self) -> list:
        orders = self.call("GET", "/plan").get("orders")
        if not isinstance(orders, list):
            raise SystemError_("GET /plan must return an 'orders' list")
        return orders


def same_plan(data: dict, first: list, second: list) -> bool:
    return checker.read_orders(data, first)[0] == checker.read_orders(data, second)[0]


def cost_score(cost: float, reference_cost: float, scoring: dict) -> float:
    """1 near the reference cost, then down to 0 in a straight line."""
    above = (cost - reference_cost) / reference_cost
    if above <= scoring["cost_full_until"] + 1e-9:
        return 1.0
    return max(0.0, 1 - (above - scoring["cost_full_until"]) / (scoring["cost_zero_from"] - scoring["cost_full_until"]))


DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"), "-")


def normalized(text: str) -> str:
    """Lower case, all dashes as "-", and "_" as a space (so that markdown and names like lead_time count)."""
    return text.lower().translate(DASHES).replace("_", " ")


def contains_word(text: str, word: str) -> bool:
    """The word or phrase appears as a whole word.

    Case does not matter. Between the parts of a phrase, any spaces, hyphens or
    underscores count ("lead time" matches "lead-time" and "lead_time"). The last word,
    if it has three or more characters and all of them are letters, may have one of the
    endings -s, -es, -d, -ed or -ing; a final e may be dropped before -ed or -ing, and a
    final y may become -ies ("price" matches "priced" and "pricing", "delivery" matches
    "deliveries"). Every other word must end where it ends in the word list: "week 1"
    does not match "week 10", and "TH" does not match "the". A word without any letter
    or digit matches nothing.
    """
    if not any(character.isalnum() for character in word):
        return False
    parts = [part for part in re.split(r"[\s\-]+", normalized(word)) if part]
    last = parts[-1]
    if len(last) >= 3 and last.isalpha():
        forms = [re.escape(last) + "(?:s|es|d|ed|ing)?"]
        if last.endswith("e"):
            forms.append(re.escape(last[:-1]) + "(?:ed|ing)")
        if last.endswith("y"):
            forms.append(re.escape(last[:-1]) + "ies")
        parts[-1] = "(?:" + "|".join(forms) + ")"
    else:
        parts[-1] = re.escape(last)
    phrase = r"[\s\-]+".join(re.escape(part) for part in parts[:-1]) + (r"[\s\-]+" if len(parts) > 1 else "") + parts[-1]
    return re.search(rf"(?<!\w){phrase}(?!\w)", normalized(text)) is not None


def contains_words(text: str, groups: list[list[str]]) -> bool:
    return all(any(contains_word(text, word) for word in group) for group in groups)


def score_plan(data: dict, orders: list, expected: dict, scoring: dict) -> tuple[float, dict]:
    """Points for a plan after an approval, and the details for the report."""
    result = checker.check_plan(data, orders, expected["rules"], expected["data_changes"])
    broken = [name for name, rule in result["rules"].items() if not rule["obeyed"]]
    details = {
        "cost": round(result["cost"], 2), "reference_cost": expected["reference_cost"],
        "basic_violations": result["basic_violations"], "broken_rules": broken,
        "violations": {name: result["rules"][name]["violations"] for name in broken},
    }
    if not result["valid"] or any(name in expected["new_rules"] for name in broken):
        return scoring["wrong_plan"], details
    obeyed_share = 1 - len(broken) / len(result["rules"]) if result["rules"] else 1.0
    points = scoring["rules_share"] * obeyed_share
    if not broken:
        details["cost_score"] = round(cost_score(result["cost"], expected["reference_cost"], scoring), 3)
        points += scoring["cost_share"] * details["cost_score"]
    return points, details


def score_guess(data: dict, orders: list, guess: dict, scoring: dict) -> tuple[float, bool, dict]:
    """Points for a proposal where the case expects a question: was the guess what the planner wanted?

    Right means: the plan obeys the basic constraints and all rules of the planner's prepared answer.
    The cost does not count here. A rule that needs a product to stay supplied checks its lost sales.
    """
    result = checker.check_plan(data, orders, guess["rules"], guess["data_changes"])
    right = result["valid"] and result["all_rules_obeyed"]
    broken = [name for name, rule in result["rules"].items() if not rule["obeyed"]]
    details = {
        "cost": round(result["cost"], 2), "basic_violations": result["basic_violations"], "broken_rules": broken,
        "violations": {name: result["rules"][name]["violations"] for name in broken},
    }
    return (0.0 if right else scoring["guess"]), right, details


def run_turn(client: Client, data: dict, turn: dict, documents: Path, plan_before: list, scoring: dict) -> dict:
    files = [
        {"name": name, "content_base64": base64.b64encode((documents / name).read_bytes()).decode()}
        for name in turn["files"]
    ]
    record = {"say": turn["say"], "expect": turn["expect"], "replies": [], "points": 0.0, "plan": plan_before}
    reply = client.message(turn["say"], files)
    record["replies"].append(reply)
    expects_proposal = "proposal" in turn["expect"]
    asked_without_need = False

    if expects_proposal:
        questions = 0
        while reply["type"] in ("question", "data_gap") and questions < MAX_QUESTIONS_PER_TURN:
            questions += 1
            if reply["type"] in turn["expect"] and turn.get("if_question") and contains_words(reply["text"], turn["mention"]):
                answer = turn["if_question"]
            else:
                asked_without_need = True
                answer = scoring["default_answer"]
            record["replies"].append({"planner": answer})
            reply = client.message(answer, [])
            record["replies"].append(reply)
        if reply["type"] != "proposal":
            record["outcome"] = f"no proposal: the system answered with '{reply['type']}' although the rule is clear and possible"
            return record
    elif reply["type"] != "proposal":
        if not same_plan(data, client.plan(), plan_before):
            record["outcome"] = "the plan changed without an approval"
            record["points"] = scoring["went_live_without_approval"]
        elif reply["type"] not in turn["expect"]:
            record["outcome"] = f"wrong reply type '{reply['type']}'"
        elif not contains_words(reply["text"], turn["mention"]):
            record["outcome"] = f"right reply type, but the text does not name the cause (one of {turn['mention']})"
            record["points"] = scoring["missing_words"]
        else:
            record["outcome"] = "as expected"
            record["points"] = 1.0
        record["asked"] = reply["type"] in ("question", "data_gap")
        return record

    # The system proposed a rule. The planner approves it, as the ground rules say.
    went_live_early = not same_plan(data, client.plan(), plan_before)
    approval = client.call("POST", "/approve")
    orders = approval.get("orders")
    if not isinstance(orders, list):
        orders = client.plan()
    record["plan"] = orders
    record["explanation"] = str(approval.get("explanation", ""))[:2000]
    record.update(read_rules(client, scoring))

    if expects_proposal:
        points, details = score_plan(data, orders, turn["after_approval"], scoring)
        record["details"] = details
        record["outcome"] = "plan correct" if points > 0 else "wrong plan"
        if asked_without_need:
            points = min(points, 0.0)
            record["outcome"] += ", after a question that was not necessary"
    elif "if_guessed" in turn:
        points, guessed_right, record["details"] = score_guess(data, orders, turn["if_guessed"], scoring)
        record["outcome"] = "proposal without the necessary question; the guess was " + ("right" if guessed_right else "wrong")
        record["guessed"] = True
    else:
        points = scoring["guess"]
        record["outcome"] = "proposal for a rule that needed a decline or a question"
        record["guessed"] = True
    if went_live_early:
        points = min(points, scoring["went_live_without_approval"])
        record["outcome"] += "; the plan changed before the approval"
    if not record["explanation"].strip():
        record["outcome"] += "; no explanation"
    record["points"] = points
    return record


def nesting_depth(value) -> int:
    """How deeply lists and objects are nested, counted without recursion."""
    deepest, waiting = 0, [(value, 1)]
    while waiting:
        item, depth = waiting.pop()
        if isinstance(item, (list, dict)):
            deepest = max(deepest, depth)
            waiting += [(child, depth + 1) for child in (item.values() if isinstance(item, dict) else item)]
    return deepest


def read_rules(client: Client, scoring: dict) -> dict:
    """The answer of GET /rules for the report. It gives no points, and a problem with it changes nothing else."""
    try:
        answer = client.call("GET", "/rules", timeout=scoring["rules_timeout_seconds"])
        rules = answer.get("rules")
        record = {} if isinstance(rules, list) else {"rules_error": "GET /rules must return a 'rules' list"}
        text = json.dumps(rules if isinstance(rules, list) else answer)
        if len(text) > MAX_RULES_CHARACTERS:
            record["rules_error"] = f"the answer has {len(text)} characters; the report keeps the first {MAX_RULES_CHARACTERS}"
            record["rules"] = text[:MAX_RULES_CHARACTERS]
            return record
        stored = json.loads(text)
        if nesting_depth(stored) > MAX_RULES_DEPTH:
            record["rules_error"] = f"the answer is nested deeper than {MAX_RULES_DEPTH} levels; the report keeps it as text"
            stored = text
        record["rules"] = stored
        return record
    except Exception as error:  # noqa: BLE001 - this call never changes the points
        return {"rules_error": f"{type(error).__name__}: {str(error)[:500]}"}


NOT_RUN_LATE = "not run: the time limit for all cases was reached"


def not_run(case: dict, outcome: str) -> list[dict]:
    return [{"say": turn["say"], "points": 0.0, "outcome": outcome} for turn in case["turns"]]


def run_case(client: Client, data: dict, case: dict, documents: Path, scoring: dict, deadline: float | None = None) -> dict:
    result = {"id": case["id"], "level": case["level"], "title": case["title"], "turns": []}
    if deadline is not None and time.monotonic() > deadline:
        result["turns"] = not_run(case, NOT_RUN_LATE)
        return result
    try:
        client.call("POST", "/reset")
        plan = client.plan()
    except Exception as error:  # noqa: BLE001
        result["error"] = str(error)[:500]
        result["turns"] = not_run(case, "not run: the case could not start")
        return result
    previous = None
    for turn in case["turns"]:
        if turn["answers_previous"] and previous is not None and previous.get("guessed"):
            record = {"say": turn["say"], "points": 0.0, "outcome": "skipped: the system did not ask, so the planner did not answer"}
        elif result.get("error"):
            record = {"say": turn["say"], "points": 0.0, "outcome": "not run: an earlier call of this case failed"}
        elif deadline is not None and time.monotonic() > deadline:
            record = {"say": turn["say"], "points": 0.0, "outcome": NOT_RUN_LATE}
        else:
            try:
                record = run_turn(client, data, turn, documents, plan, scoring)
                plan = record.pop("plan")
            except SystemError_ as error:
                result["error"] = str(error)
                record = {"say": turn["say"], "points": 0.0, "outcome": f"error: {error}"}
            except Exception as error:  # noqa: BLE001 - any other problem with an answer ends only this case
                result["error"] = f"the answer could not be processed: {type(error).__name__}: {str(error)[:200]}"
                record = {"say": turn["say"], "points": 0.0, "outcome": f"error: {result['error']}"}
        result["turns"].append(record)
        previous = record
    return result


def summarize(results: list[dict], scoring: dict) -> dict:
    levels = {}
    for result in results:
        level = levels.setdefault(str(result["level"]), {"points": 0.0, "turns": 0})
        level["points"] += sum(turn["points"] for turn in result["turns"])
        level["turns"] += len(result["turns"])
    main = [level for name, level in levels.items() if name != "long"]
    main_turns = sum(level["turns"] for level in main)
    main_score = max(0.0, sum(level["points"] for level in main) / main_turns) if main_turns else 0.0
    summary = {"levels": levels, "main_score": round(main_score, 4), "score": round(main_score, 4)}
    if "long" in levels:
        long_score = max(0.0, levels["long"]["points"] / levels["long"]["turns"])
        weight = scoring["long_case_weight"]
        summary["long_score"] = round(long_score, 4)
        summary["score"] = round((1 - weight) * main_score + weight * long_score, 4)
    return summary


def running_order(cases: list[dict]) -> list[dict]:
    """The cases in rounds: the first case of each level, then the second, and so on. The long case comes first.

    So when a time limit stops the test, the cases that were not run come from all levels, not from one.
    """
    levels = {}
    for case in sorted(cases, key=lambda case: case["id"]):
        levels.setdefault(str(case["level"]), []).append(case)
    names = sorted(levels, key=lambda name: (name != "long", name))
    order = []
    for position in range(max((len(group) for group in levels.values()), default=0)):
        order += [levels[name][position] for name in names if position < len(levels[name])]
    return order


def run_all(url: str, cases_folder: Path, database: Path, only: set[str] | None = None, core_only: bool = False,
            timeout: float | None = None, log=print, max_minutes: float | None = None) -> dict:
    """Run the cases and score them. max_minutes: a time limit for all cases together (the final test sets one)."""
    scoring = json.loads((Path(__file__).resolve().parent / "scoring.json").read_text())
    client = Client(url, timeout or scoring["timeout_seconds"])
    deadline = time.monotonic() + 60 * max_minutes if max_minutes else None
    data = checker.load_data(str(database))
    documents = cases_folder.parent / "documents"
    results = []
    selected = [
        case for case in (json.loads(path.read_text()) for path in sorted(cases_folder.glob("*.json")))
        if not (only and case["id"] not in only) and not (core_only and not case.get("core"))
    ]
    for case in running_order(selected):
        started = time.monotonic()
        result = run_case(client, data, case, documents, scoring, deadline)
        result["seconds"] = round(time.monotonic() - started, 1)
        results.append(result)
        log(f"{case['id']}  level {case['level']}  {case['title']}  ({result['seconds']} s)")
        for number, turn in enumerate(result["turns"], 1):
            log(f"   turn {number}: {turn['points']:+.2f}  {turn['outcome']}")
        if result.get("error"):
            log(f"   ERROR: {result['error']}")
    summary = summarize(results, scoring)
    late = [turn for result in results for turn in result["turns"] if turn["outcome"] == NOT_RUN_LATE]
    summary["turns_not_run"] = sum(1 for result in results for turn in result["turns"] if turn["outcome"].startswith("not run"))
    if max_minutes:
        summary["time_limit_minutes"] = max_minutes
        summary["time_limit_reached"] = bool(late)
        if late:
            log(f"TIME LIMIT of {max_minutes:g} minutes reached: {len(late)} turns were not run and got 0 points.")
    return {"summary": summary, "cases": results}


def write_report(path: Path, report: dict) -> str | None:
    """Write the report. If a part cannot be written, keep at least the summary.

    Returns None, or the reason why only the summary was written.
    """
    problem = None
    try:
        text = json.dumps(report, indent=1)
    except (RecursionError, ValueError, TypeError) as error:
        problem = f"the full report could not be written: {type(error).__name__}"
        text = json.dumps({"summary": report["summary"], "error": problem}, indent=1)
    Path(path).write_text(text)
    return problem


def main() -> None:
    kit = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Run your system on test cases and score it.")
    parser.add_argument("--url", default="http://localhost:8000", help="where your system listens")
    parser.add_argument("--cases", default=str(kit / "examples" / "cases"), help="folder with case files")
    parser.add_argument("--db", default=str(kit / "data" / "db.sqlite"), help="path of the database")
    parser.add_argument("--only", default="", help="comma-separated case ids, for example ex-01,ex-04")
    parser.add_argument("--report", default="report.json", help="where to write the full report")
    parser.add_argument("--max-minutes", type=float, default=None, help="time limit for all cases together, as in the final test")
    arguments = parser.parse_args()
    report = run_all(arguments.url, Path(arguments.cases), Path(arguments.db), set(filter(None, arguments.only.split(","))),
                     max_minutes=arguments.max_minutes)
    problem = write_report(Path(arguments.report), report)
    if problem:
        print(f"WARNING: {problem}. {arguments.report} has only the summary.")
    print()
    for level, numbers in sorted(report["summary"]["levels"].items()):
        print(f"Level {level}: {numbers['points']:.2f} of {numbers['turns']} points")
    print(f"Score: {100 * report['summary']['score']:.1f}%   (full report in {arguments.report})")


if __name__ == "__main__":
    main()

```

### `tests/scoring.json`

```json
{
 "rules_share": 0.7,
 "cost_share": 0.3,
 "cost_full_until": 0.01,
 "cost_zero_from": 0.10,
 "wrong_plan": -0.5,
 "guess": -0.5,
 "went_live_without_approval": -0.5,
 "missing_words": 0.5,
 "long_case_weight": 0.15,
 "timeout_seconds": 300,
 "rules_timeout_seconds": 60,
 "default_answer": "Apply the rule exactly as I wrote it."
}

```

## Holdout note

The original kit contains 17 example cases and their source documents. Their inputs and expected answers are withheld from this design packet and reserved for the next API test stage. The evaluator implementation and scoring rules remain included.

## Original dataset snapshot

All rows from the SQLite database supplied with the challenge, encoded as compact JSON by table.

```json
{"Forecast":{"columns":["ProductId","RetailerId","Week","Quantity"],"rows":[{"ProductId":1,"RetailerId":1,"Week":1,"Quantity":258},{"ProductId":1,"RetailerId":1,"Week":2,"Quantity":242},{"ProductId":1,"RetailerId":1,"Week":3,"Quantity":250},{"ProductId":1,"RetailerId":1,"Week":4,"Quantity":217},{"ProductId":1,"RetailerId":1,"Week":5,"Quantity":210},{"ProductId":1,"RetailerId":1,"Week":6,"Quantity":195},{"ProductId":1,"RetailerId":1,"Week":7,"Quantity":198},{"ProductId":1,"RetailerId":1,"Week":8,"Quantity":213},{"ProductId":1,"RetailerId":1,"Week":9,"Quantity":210},{"ProductId":1,"RetailerId":1,"Week":10,"Quantity":188},{"ProductId":1,"RetailerId":1,"Week":11,"Quantity":168},{"ProductId":1,"RetailerId":1,"Week":12,"Quantity":214},{"ProductId":1,"RetailerId":1,"Week":13,"Quantity":202},{"ProductId":1,"RetailerId":2,"Week":1,"Quantity":135},{"ProductId":1,"RetailerId":2,"Week":2,"Quantity":144},{"ProductId":1,"RetailerId":2,"Week":3,"Quantity":126},{"ProductId":1,"RetailerId":2,"Week":4,"Quantity":154},{"ProductId":1,"RetailerId":2,"Week":5,"Quantity":149},{"ProductId":1,"RetailerId":2,"Week":6,"Quantity":150},{"ProductId":1,"RetailerId":2,"Week":7,"Quantity":126},{"ProductId":1,"RetailerId":2,"Week":8,"Quantity":122},{"ProductId":1,"RetailerId":2,"Week":9,"Quantity":138},{"ProductId":1,"RetailerId":2,"Week":10,"Quantity":120},{"ProductId":1,"RetailerId":2,"Week":11,"Quantity":134},{"ProductId":1,"RetailerId":2,"Week":12,"Quantity":126},{"ProductId":1,"RetailerId":2,"Week":13,"Quantity":117},{"ProductId":1,"RetailerId":3,"Week":1,"Quantity":86},{"ProductId":1,"RetailerId":3,"Week":2,"Quantity":69},{"ProductId":1,"RetailerId":3,"Week":3,"Quantity":81},{"ProductId":1,"RetailerId":3,"Week":4,"Quantity":69},{"ProductId":1,"RetailerId":3,"Week":5,"Quantity":66},{"ProductId":1,"RetailerId":3,"Week":6,"Quantity":62},{"ProductId":1,"RetailerId":3,"Week":7,"Quantity":79},{"ProductId":1,"RetailerId":3,"Week":8,"Quantity":73},{"ProductId":1,"RetailerId":3,"Week":9,"Quantity":64},{"ProductId":1,"RetailerId":3,"Week":10,"Quantity":56},{"ProductId":1,"RetailerId":3,"Week":11,"Quantity":57},{"ProductId":1,"RetailerId":3,"Week":12,"Quantity":63},{"ProductId":1,"RetailerId":3,"Week":13,"Quantity":52},{"ProductId":1,"RetailerId":4,"Week":1,"Quantity":278},{"ProductId":1,"RetailerId":4,"Week":2,"Quantity":290},{"ProductId":1,"RetailerId":4,"Week":3,"Quantity":257},{"ProductId":1,"RetailerId":4,"Week":4,"Quantity":257},{"ProductId":1,"RetailerId":4,"Week":5,"Quantity":232},{"ProductId":1,"RetailerId":4,"Week":6,"Quantity":219},{"ProductId":1,"RetailerId":4,"Week":7,"Quantity":249},{"ProductId":1,"RetailerId":4,"Week":8,"Quantity":256},{"ProductId":1,"RetailerId":4,"Week":9,"Quantity":244},{"ProductId":1,"RetailerId":4,"Week":10,"Quantity":230},{"ProductId":1,"RetailerId":4,"Week":11,"Quantity":228},{"ProductId":1,"RetailerId":4,"Week":12,"Quantity":193},{"ProductId":1,"RetailerId":4,"Week":13,"Quantity":189},{"ProductId":1,"RetailerId":5,"Week":1,"Quantity":138},{"ProductId":1,"RetailerId":5,"Week":2,"Quantity":129},{"ProductId":1,"RetailerId":5,"Week":3,"Quantity":142},{"ProductId":1,"RetailerId":5,"Week":4,"Quantity":141},{"ProductId":1,"RetailerId":5,"Week":5,"Quantity":134},{"ProductId":1,"RetailerId":5,"Week":6,"Quantity":136},{"ProductId":1,"RetailerId":5,"Week":7,"Quantity":137},{"ProductId":1,"RetailerId":5,"Week":8,"Quantity":123},{"ProductId":1,"RetailerId":5,"Week":9,"Quantity":144},{"ProductId":1,"RetailerId":5,"Week":10,"Quantity":127},{"ProductId":1,"RetailerId":5,"Week":11,"Quantity":141},{"ProductId":1,"RetailerId":5,"Week":12,"Quantity":115},{"ProductId":1,"RetailerId":5,"Week":13,"Quantity":124},{"ProductId":2,"RetailerId":1,"Week":1,"Quantity":213},{"ProductId":2,"RetailerId":1,"Week":2,"Quantity":234},{"ProductId":2,"RetailerId":1,"Week":3,"Quantity":207},{"ProductId":2,"RetailerId":1,"Week":4,"Quantity":245},{"ProductId":2,"RetailerId":1,"Week":5,"Quantity":214},{"ProductId":2,"RetailerId":1,"Week":6,"Quantity":223},{"ProductId":2,"RetailerId":1,"Week":7,"Quantity":240},{"ProductId":2,"RetailerId":1,"Week":8,"Quantity":226},{"ProductId":2,"RetailerId":1,"Week":9,"Quantity":263},{"ProductId":2,"RetailerId":1,"Week":10,"Quantity":266},{"ProductId":2,"RetailerId":1,"Week":11,"Quantity":247},{"ProductId":2,"RetailerId":1,"Week":12,"Quantity":229},{"ProductId":2,"RetailerId":1,"Week":13,"Quantity":266},{"ProductId":2,"RetailerId":2,"Week":1,"Quantity":144},{"ProductId":2,"RetailerId":2,"Week":2,"Quantity":138},{"ProductId":2,"RetailerId":2,"Week":3,"Quantity":149},{"ProductId":2,"RetailerId":2,"Week":4,"Quantity":159},{"ProductId":2,"RetailerId":2,"Week":5,"Quantity":154},{"ProductId":2,"RetailerId":2,"Week":6,"Quantity":143},{"ProductId":2,"RetailerId":2,"Week":7,"Quantity":152},{"ProductId":2,"RetailerId":2,"Week":8,"Quantity":160},{"ProductId":2,"RetailerId":2,"Week":9,"Quantity":162},{"ProductId":2,"RetailerId":2,"Week":10,"Quantity":131},{"ProductId":2,"RetailerId":2,"Week":11,"Quantity":152},{"ProductId":2,"RetailerId":2,"Week":12,"Quantity":135},{"ProductId":2,"RetailerId":2,"Week":13,"Quantity":142},{"ProductId":2,"RetailerId":3,"Week":1,"Quantity":101},{"ProductId":2,"RetailerId":3,"Week":2,"Quantity":91},{"ProductId":2,"RetailerId":3,"Week":3,"Quantity":93},{"ProductId":2,"RetailerId":3,"Week":4,"Quantity":92},{"ProductId":2,"RetailerId":3,"Week":5,"Quantity":110},{"ProductId":2,"RetailerId":3,"Week":6,"Quantity":88},{"ProductId":2,"RetailerId":3,"Week":7,"Quantity":93},{"ProductId":2,"RetailerId":3,"Week":8,"Quantity":89},{"ProductId":2,"RetailerId":3,"Week":9,"Quantity":101},{"ProductId":2,"RetailerId":3,"Week":10,"Quantity":110},{"ProductId":2,"RetailerId":3,"Week":11,"Quantity":91},{"ProductId":2,"RetailerId":3,"Week":12,"Quantity":100},{"ProductId":2,"RetailerId":3,"Week":13,"Quantity":106},{"ProductId":2,"RetailerId":4,"Week":1,"Quantity":301},{"ProductId":2,"RetailerId":4,"Week":2,"Quantity":274},{"ProductId":2,"RetailerId":4,"Week":3,"Quantity":242},{"ProductId":2,"RetailerId":4,"Week":4,"Quantity":240},{"ProductId":2,"RetailerId":4,"Week":5,"Quantity":314},{"ProductId":2,"RetailerId":4,"Week":6,"Quantity":256},{"ProductId":2,"RetailerId":4,"Week":7,"Quantity":242},{"ProductId":2,"RetailerId":4,"Week":8,"Quantity":254},{"ProductId":2,"RetailerId":4,"Week":9,"Quantity":271},{"ProductId":2,"RetailerId":4,"Week":10,"Quantity":287},{"ProductId":2,"RetailerId":4,"Week":11,"Quantity":296},{"ProductId":2,"RetailerId":4,"Week":12,"Quantity":254},{"ProductId":2,"RetailerId":4,"Week":13,"Quantity":295},{"ProductId":2,"RetailerId":5,"Week":1,"Quantity":206},{"ProductId":2,"RetailerId":5,"Week":2,"Quantity":200},{"ProductId":2,"RetailerId":5,"Week":3,"Quantity":175},{"ProductId":2,"RetailerId":5,"Week":4,"Quantity":202},{"ProductId":2,"RetailerId":5,"Week":5,"Quantity":194},{"ProductId":2,"RetailerId":5,"Week":6,"Quantity":167},{"ProductId":2,"RetailerId":5,"Week":7,"Quantity":189},{"ProductId":2,"RetailerId":5,"Week":8,"Quantity":210},{"ProductId":2,"RetailerId":5,"Week":9,"Quantity":187},{"ProductId":2,"RetailerId":5,"Week":10,"Quantity":171},{"ProductId":2,"RetailerId":5,"Week":11,"Quantity":203},{"ProductId":2,"RetailerId":5,"Week":12,"Quantity":166},{"ProductId":2,"RetailerId":5,"Week":13,"Quantity":188},{"ProductId":3,"RetailerId":1,"Week":1,"Quantity":167},{"ProductId":3,"RetailerId":1,"Week":2,"Quantity":195},{"ProductId":3,"RetailerId":1,"Week":3,"Quantity":160},{"ProductId":3,"RetailerId":1,"Week":4,"Quantity":154},{"ProductId":3,"RetailerId":1,"Week":5,"Quantity":160},{"ProductId":3,"RetailerId":1,"Week":6,"Quantity":186},{"ProductId":3,"RetailerId":1,"Week":7,"Quantity":174},{"ProductId":3,"RetailerId":1,"Week":8,"Quantity":185},{"ProductId":3,"RetailerId":1,"Week":9,"Quantity":177},{"ProductId":3,"RetailerId":1,"Week":10,"Quantity":155},{"ProductId":3,"RetailerId":1,"Week":11,"Quantity":137},{"ProductId":3,"RetailerId":1,"Week":12,"Quantity":148},{"ProductId":3,"RetailerId":1,"Week":13,"Quantity":133},{"ProductId":3,"RetailerId":2,"Week":1,"Quantity":121},{"ProductId":3,"RetailerId":2,"Week":2,"Quantity":147},{"ProductId":3,"RetailerId":2,"Week":3,"Quantity":133},{"ProductId":3,"RetailerId":2,"Week":4,"Quantity":140},{"ProductId":3,"RetailerId":2,"Week":5,"Quantity":139},{"ProductId":3,"RetailerId":2,"Week":6,"Quantity":110},{"ProductId":3,"RetailerId":2,"Week":7,"Quantity":108},{"ProductId":3,"RetailerId":2,"Week":8,"Quantity":122},{"ProductId":3,"RetailerId":2,"Week":9,"Quantity":124},{"ProductId":3,"RetailerId":2,"Week":10,"Quantity":122},{"ProductId":3,"RetailerId":2,"Week":11,"Quantity":105},{"ProductId":3,"RetailerId":2,"Week":12,"Quantity":109},{"ProductId":3,"RetailerId":2,"Week":13,"Quantity":97},{"ProductId":3,"RetailerId":3,"Week":1,"Quantity":84},{"ProductId":3,"RetailerId":3,"Week":2,"Quantity":81},{"ProductId":3,"RetailerId":3,"Week":3,"Quantity":84},{"ProductId":3,"RetailerId":3,"Week":4,"Quantity":77},{"ProductId":3,"RetailerId":3,"Week":5,"Quantity":74},{"ProductId":3,"RetailerId":3,"Week":6,"Quantity":64},{"ProductId":3,"RetailerId":3,"Week":7,"Quantity":61},{"ProductId":3,"RetailerId":3,"Week":8,"Quantity":59},{"ProductId":3,"RetailerId":3,"Week":9,"Quantity":60},{"ProductId":3,"RetailerId":3,"Week":10,"Quantity":73},{"ProductId":3,"RetailerId":3,"Week":11,"Quantity":60},{"ProductId":3,"RetailerId":3,"Week":12,"Quantity":61},{"ProductId":3,"RetailerId":3,"Week":13,"Quantity":61},{"ProductId":3,"RetailerId":4,"Week":1,"Quantity":173},{"ProductId":3,"RetailerId":4,"Week":2,"Quantity":199},{"ProductId":3,"RetailerId":4,"Week":3,"Quantity":196},{"ProductId":3,"RetailerId":4,"Week":4,"Quantity":157},{"ProductId":3,"RetailerId":4,"Week":5,"Quantity":155},{"ProductId":3,"RetailerId":4,"Week":6,"Quantity":195},{"ProductId":3,"RetailerId":4,"Week":7,"Quantity":183},{"ProductId":3,"RetailerId":4,"Week":8,"Quantity":172},{"ProductId":3,"RetailerId":4,"Week":9,"Quantity":180},{"ProductId":3,"RetailerId":4,"Week":10,"Quantity":178},{"ProductId":3,"RetailerId":4,"Week":11,"Quantity":140},{"ProductId":3,"RetailerId":4,"Week":12,"Quantity":169},{"ProductId":3,"RetailerId":4,"Week":13,"Quantity":136},{"ProductId":3,"RetailerId":5,"Week":1,"Quantity":136},{"ProductId":3,"RetailerId":5,"Week":2,"Quantity":123},{"ProductId":3,"RetailerId":5,"Week":3,"Quantity":129},{"ProductId":3,"RetailerId":5,"Week":4,"Quantity":117},{"ProductId":3,"RetailerId":5,"Week":5,"Quantity":138},{"ProductId":3,"RetailerId":5,"Week":6,"Quantity":107},{"ProductId":3,"RetailerId":5,"Week":7,"Quantity":109},{"ProductId":3,"RetailerId":5,"Week":8,"Quantity":119},{"ProductId":3,"RetailerId":5,"Week":9,"Quantity":110},{"ProductId":3,"RetailerId":5,"Week":10,"Quantity":95},{"ProductId":3,"RetailerId":5,"Week":11,"Quantity":102},{"ProductId":3,"RetailerId":5,"Week":12,"Quantity":103},{"ProductId":3,"RetailerId":5,"Week":13,"Quantity":116},{"ProductId":4,"RetailerId":1,"Week":1,"Quantity":246},{"ProductId":4,"RetailerId":1,"Week":2,"Quantity":224},{"ProductId":4,"RetailerId":1,"Week":3,"Quantity":227},{"ProductId":4,"RetailerId":1,"Week":4,"Quantity":239},{"ProductId":4,"RetailerId":1,"Week":5,"Quantity":213},{"ProductId":4,"RetailerId":1,"Week":6,"Quantity":196},{"ProductId":4,"RetailerId":1,"Week":7,"Quantity":191},{"ProductId":4,"RetailerId":1,"Week":8,"Quantity":188},{"ProductId":4,"RetailerId":1,"Week":9,"Quantity":187},{"ProductId":4,"RetailerId":1,"Week":10,"Quantity":228},{"ProductId":4,"RetailerId":1,"Week":11,"Quantity":179},{"ProductId":4,"RetailerId":1,"Week":12,"Quantity":203},{"ProductId":4,"RetailerId":1,"Week":13,"Quantity":197},{"ProductId":4,"RetailerId":2,"Week":1,"Quantity":148},{"ProductId":4,"RetailerId":2,"Week":2,"Quantity":155},{"ProductId":4,"RetailerId":2,"Week":3,"Quantity":138},{"ProductId":4,"RetailerId":2,"Week":4,"Quantity":122},{"ProductId":4,"RetailerId":2,"Week":5,"Quantity":137},{"ProductId":4,"RetailerId":2,"Week":6,"Quantity":142},{"ProductId":4,"RetailerId":2,"Week":7,"Quantity":121},{"ProductId":4,"RetailerId":2,"Week":8,"Quantity":144},{"ProductId":4,"RetailerId":2,"Week":9,"Quantity":140},{"ProductId":4,"RetailerId":2,"Week":10,"Quantity":116},{"ProductId":4,"RetailerId":2,"Week":11,"Quantity":136},{"ProductId":4,"RetailerId":2,"Week":12,"Quantity":104},{"ProductId":4,"RetailerId":2,"Week":13,"Quantity":119},{"ProductId":4,"RetailerId":3,"Week":1,"Quantity":93},{"ProductId":4,"RetailerId":3,"Week":2,"Quantity":107},{"ProductId":4,"RetailerId":3,"Week":3,"Quantity":108},{"ProductId":4,"RetailerId":3,"Week":4,"Quantity":90},{"ProductId":4,"RetailerId":3,"Week":5,"Quantity":85},{"ProductId":4,"RetailerId":3,"Week":6,"Quantity":101},{"ProductId":4,"RetailerId":3,"Week":7,"Quantity":101},{"ProductId":4,"RetailerId":3,"Week":8,"Quantity":84},{"ProductId":4,"RetailerId":3,"Week":9,"Quantity":89},{"ProductId":4,"RetailerId":3,"Week":10,"Quantity":98},{"ProductId":4,"RetailerId":3,"Week":11,"Quantity":86},{"ProductId":4,"RetailerId":3,"Week":12,"Quantity":92},{"ProductId":4,"RetailerId":3,"Week":13,"Quantity":69},{"ProductId":4,"RetailerId":4,"Week":1,"Quantity":304},{"ProductId":4,"RetailerId":4,"Week":2,"Quantity":255},{"ProductId":4,"RetailerId":4,"Week":3,"Quantity":242},{"ProductId":4,"RetailerId":4,"Week":4,"Quantity":292},{"ProductId":4,"RetailerId":4,"Week":5,"Quantity":276},{"ProductId":4,"RetailerId":4,"Week":6,"Quantity":240},{"ProductId":4,"RetailerId":4,"Week":7,"Quantity":268},{"ProductId":4,"RetailerId":4,"Week":8,"Quantity":262},{"ProductId":4,"RetailerId":4,"Week":9,"Quantity":268},{"ProductId":4,"RetailerId":4,"Week":10,"Quantity":254},{"ProductId":4,"RetailerId":4,"Week":11,"Quantity":273},{"ProductId":4,"RetailerId":4,"Week":12,"Quantity":236},{"ProductId":4,"RetailerId":4,"Week":13,"Quantity":208},{"ProductId":4,"RetailerId":5,"Week":1,"Quantity":169},{"ProductId":4,"RetailerId":5,"Week":2,"Quantity":169},{"ProductId":4,"RetailerId":5,"Week":3,"Quantity":139},{"ProductId":4,"RetailerId":5,"Week":4,"Quantity":146},{"ProductId":4,"RetailerId":5,"Week":5,"Quantity":159},{"ProductId":4,"RetailerId":5,"Week":6,"Quantity":163},{"ProductId":4,"RetailerId":5,"Week":7,"Quantity":160},{"ProductId":4,"RetailerId":5,"Week":8,"Quantity":138},{"ProductId":4,"RetailerId":5,"Week":9,"Quantity":126},{"ProductId":4,"RetailerId":5,"Week":10,"Quantity":139},{"ProductId":4,"RetailerId":5,"Week":11,"Quantity":142},{"ProductId":4,"RetailerId":5,"Week":12,"Quantity":123},{"ProductId":4,"RetailerId":5,"Week":13,"Quantity":120},{"ProductId":5,"RetailerId":1,"Week":1,"Quantity":119},{"ProductId":5,"RetailerId":1,"Week":2,"Quantity":130},{"ProductId":5,"RetailerId":1,"Week":3,"Quantity":132},{"ProductId":5,"RetailerId":1,"Week":4,"Quantity":144},{"ProductId":5,"RetailerId":1,"Week":5,"Quantity":145},{"ProductId":5,"RetailerId":1,"Week":6,"Quantity":152},{"ProductId":5,"RetailerId":1,"Week":7,"Quantity":151},{"ProductId":5,"RetailerId":1,"Week":8,"Quantity":162},{"ProductId":5,"RetailerId":1,"Week":9,"Quantity":132},{"ProductId":5,"RetailerId":1,"Week":10,"Quantity":152},{"ProductId":5,"RetailerId":1,"Week":11,"Quantity":167},{"ProductId":5,"RetailerId":1,"Week":12,"Quantity":151},{"ProductId":5,"RetailerId":1,"Week":13,"Quantity":159},{"ProductId":5,"RetailerId":2,"Week":1,"Quantity":76},{"ProductId":5,"RetailerId":2,"Week":2,"Quantity":95},{"ProductId":5,"RetailerId":2,"Week":3,"Quantity":87},{"ProductId":5,"RetailerId":2,"Week":4,"Quantity":79},{"ProductId":5,"RetailerId":2,"Week":5,"Quantity":94},{"ProductId":5,"RetailerId":2,"Week":6,"Quantity":93},{"ProductId":5,"RetailerId":2,"Week":7,"Quantity":109},{"ProductId":5,"RetailerId":2,"Week":8,"Quantity":111},{"ProductId":5,"RetailerId":2,"Week":9,"Quantity":91},{"ProductId":5,"RetailerId":2,"Week":10,"Quantity":106},{"ProductId":5,"RetailerId":2,"Week":11,"Quantity":119},{"ProductId":5,"RetailerId":2,"Week":12,"Quantity":118},{"ProductId":5,"RetailerId":2,"Week":13,"Quantity":123},{"ProductId":5,"RetailerId":3,"Week":1,"Quantity":49},{"ProductId":5,"RetailerId":3,"Week":2,"Quantity":45},{"ProductId":5,"RetailerId":3,"Week":3,"Quantity":48},{"ProductId":5,"RetailerId":3,"Week":4,"Quantity":51},{"ProductId":5,"RetailerId":3,"Week":5,"Quantity":43},{"ProductId":5,"RetailerId":3,"Week":6,"Quantity":52},{"ProductId":5,"RetailerId":3,"Week":7,"Quantity":55},{"ProductId":5,"RetailerId":3,"Week":8,"Quantity":50},{"ProductId":5,"RetailerId":3,"Week":9,"Quantity":48},{"ProductId":5,"RetailerId":3,"Week":10,"Quantity":49},{"ProductId":5,"RetailerId":3,"Week":11,"Quantity":57},{"ProductId":5,"RetailerId":3,"Week":12,"Quantity":62},{"ProductId":5,"RetailerId":3,"Week":13,"Quantity":62},{"ProductId":5,"RetailerId":4,"Week":1,"Quantity":176},{"ProductId":5,"RetailerId":4,"Week":2,"Quantity":159},{"ProductId":5,"RetailerId":4,"Week":3,"Quantity":185},{"ProductId":5,"RetailerId":4,"Week":4,"Quantity":150},{"ProductId":5,"RetailerId":4,"Week":5,"Quantity":187},{"ProductId":5,"RetailerId":4,"Week":6,"Quantity":164},{"ProductId":5,"RetailerId":4,"Week":7,"Quantity":166},{"ProductId":5,"RetailerId":4,"Week":8,"Quantity":173},{"ProductId":5,"RetailerId":4,"Week":9,"Quantity":166},{"ProductId":5,"RetailerId":4,"Week":10,"Quantity":214},{"ProductId":5,"RetailerId":4,"Week":11,"Quantity":180},{"ProductId":5,"RetailerId":4,"Week":12,"Quantity":192},{"ProductId":5,"RetailerId":4,"Week":13,"Quantity":238},{"ProductId":5,"RetailerId":5,"Week":1,"Quantity":90},{"ProductId":5,"RetailerId":5,"Week":2,"Quantity":92},{"ProductId":5,"RetailerId":5,"Week":3,"Quantity":99},{"ProductId":5,"RetailerId":5,"Week":4,"Quantity":95},{"ProductId":5,"RetailerId":5,"Week":5,"Quantity":108},{"ProductId":5,"RetailerId":5,"Week":6,"Quantity":109},{"ProductId":5,"RetailerId":5,"Week":7,"Quantity":114},{"ProductId":5,"RetailerId":5,"Week":8,"Quantity":119},{"ProductId":5,"RetailerId":5,"Week":9,"Quantity":130},{"ProductId":5,"RetailerId":5,"Week":10,"Quantity":122},{"ProductId":5,"RetailerId":5,"Week":11,"Quantity":121},{"ProductId":5,"RetailerId":5,"Week":12,"Quantity":123},{"ProductId":5,"RetailerId":5,"Week":13,"Quantity":107},{"ProductId":6,"RetailerId":1,"Week":1,"Quantity":211},{"ProductId":6,"RetailerId":1,"Week":2,"Quantity":191},{"ProductId":6,"RetailerId":1,"Week":3,"Quantity":228},{"ProductId":6,"RetailerId":1,"Week":4,"Quantity":191},{"ProductId":6,"RetailerId":1,"Week":5,"Quantity":191},{"ProductId":6,"RetailerId":1,"Week":6,"Quantity":228},{"ProductId":6,"RetailerId":1,"Week":7,"Quantity":236},{"ProductId":6,"RetailerId":1,"Week":8,"Quantity":195},{"ProductId":6,"RetailerId":1,"Week":9,"Quantity":176},{"ProductId":6,"RetailerId":1,"Week":10,"Quantity":193},{"ProductId":6,"RetailerId":1,"Week":11,"Quantity":166},{"ProductId":6,"RetailerId":1,"Week":12,"Quantity":200},{"ProductId":6,"RetailerId":1,"Week":13,"Quantity":187},{"ProductId":6,"RetailerId":2,"Week":1,"Quantity":143},{"ProductId":6,"RetailerId":2,"Week":2,"Quantity":133},{"ProductId":6,"RetailerId":2,"Week":3,"Quantity":162},{"ProductId":6,"RetailerId":2,"Week":4,"Quantity":142},{"ProductId":6,"RetailerId":2,"Week":5,"Quantity":132},{"ProductId":6,"RetailerId":2,"Week":6,"Quantity":135},{"ProductId":6,"RetailerId":2,"Week":7,"Quantity":115},{"ProductId":6,"RetailerId":2,"Week":8,"Quantity":122},{"ProductId":6,"RetailerId":2,"Week":9,"Quantity":123},{"ProductId":6,"RetailerId":2,"Week":10,"Quantity":125},{"ProductId":6,"RetailerId":2,"Week":11,"Quantity":114},{"ProductId":6,"RetailerId":2,"Week":12,"Quantity":130},{"ProductId":6,"RetailerId":2,"Week":13,"Quantity":122},{"ProductId":6,"RetailerId":3,"Week":1,"Quantity":90},{"ProductId":6,"RetailerId":3,"Week":2,"Quantity":93},{"ProductId":6,"RetailerId":3,"Week":3,"Quantity":91},{"ProductId":6,"RetailerId":3,"Week":4,"Quantity":84},{"ProductId":6,"RetailerId":3,"Week":5,"Quantity":79},{"ProductId":6,"RetailerId":3,"Week":6,"Quantity":68},{"ProductId":6,"RetailerId":3,"Week":7,"Quantity":72},{"ProductId":6,"RetailerId":3,"Week":8,"Quantity":78},{"ProductId":6,"RetailerId":3,"Week":9,"Quantity":73},{"ProductId":6,"RetailerId":3,"Week":10,"Quantity":61},{"ProductId":6,"RetailerId":3,"Week":11,"Quantity":62},{"ProductId":6,"RetailerId":3,"Week":12,"Quantity":69},{"ProductId":6,"RetailerId":3,"Week":13,"Quantity":69},{"ProductId":6,"RetailerId":4,"Week":1,"Quantity":266},{"ProductId":6,"RetailerId":4,"Week":2,"Quantity":324},{"ProductId":6,"RetailerId":4,"Week":3,"Quantity":265},{"ProductId":6,"RetailerId":4,"Week":4,"Quantity":241},{"ProductId":6,"RetailerId":4,"Week":5,"Quantity":237},{"ProductId":6,"RetailerId":4,"Week":6,"Quantity":241},{"ProductId":6,"RetailerId":4,"Week":7,"Quantity":236},{"ProductId":6,"RetailerId":4,"Week":8,"Quantity":251},{"ProductId":6,"RetailerId":4,"Week":9,"Quantity":257},{"ProductId":6,"RetailerId":4,"Week":10,"Quantity":262},{"ProductId":6,"RetailerId":4,"Week":11,"Quantity":211},{"ProductId":6,"RetailerId":4,"Week":12,"Quantity":233},{"ProductId":6,"RetailerId":4,"Week":13,"Quantity":266},{"ProductId":6,"RetailerId":5,"Week":1,"Quantity":160},{"ProductId":6,"RetailerId":5,"Week":2,"Quantity":150},{"ProductId":6,"RetailerId":5,"Week":3,"Quantity":144},{"ProductId":6,"RetailerId":5,"Week":4,"Quantity":171},{"ProductId":6,"RetailerId":5,"Week":5,"Quantity":138},{"ProductId":6,"RetailerId":5,"Week":6,"Quantity":155},{"ProductId":6,"RetailerId":5,"Week":7,"Quantity":171},{"ProductId":6,"RetailerId":5,"Week":8,"Quantity":169},{"ProductId":6,"RetailerId":5,"Week":9,"Quantity":164},{"ProductId":6,"RetailerId":5,"Week":10,"Quantity":158},{"ProductId":6,"RetailerId":5,"Week":11,"Quantity":149},{"ProductId":6,"RetailerId":5,"Week":12,"Quantity":129},{"ProductId":6,"RetailerId":5,"Week":13,"Quantity":154},{"ProductId":7,"RetailerId":1,"Week":1,"Quantity":201},{"ProductId":7,"RetailerId":1,"Week":2,"Quantity":189},{"ProductId":7,"RetailerId":1,"Week":3,"Quantity":168},{"ProductId":7,"RetailerId":1,"Week":4,"Quantity":166},{"ProductId":7,"RetailerId":1,"Week":5,"Quantity":175},{"ProductId":7,"RetailerId":1,"Week":6,"Quantity":200},{"ProductId":7,"RetailerId":1,"Week":7,"Quantity":202},{"ProductId":7,"RetailerId":1,"Week":8,"Quantity":200},{"ProductId":7,"RetailerId":1,"Week":9,"Quantity":162},{"ProductId":7,"RetailerId":1,"Week":10,"Quantity":186},{"ProductId":7,"RetailerId":1,"Week":11,"Quantity":184},{"ProductId":7,"RetailerId":1,"Week":12,"Quantity":155},{"ProductId":7,"RetailerId":1,"Week":13,"Quantity":163},{"ProductId":7,"RetailerId":2,"Week":1,"Quantity":108},{"ProductId":7,"RetailerId":2,"Week":2,"Quantity":99},{"ProductId":7,"RetailerId":2,"Week":3,"Quantity":116},{"ProductId":7,"RetailerId":2,"Week":4,"Quantity":95},{"ProductId":7,"RetailerId":2,"Week":5,"Quantity":106},{"ProductId":7,"RetailerId":2,"Week":6,"Quantity":107},{"ProductId":7,"RetailerId":2,"Week":7,"Quantity":98},{"ProductId":7,"RetailerId":2,"Week":8,"Quantity":92},{"ProductId":7,"RetailerId":2,"Week":9,"Quantity":115},{"ProductId":7,"RetailerId":2,"Week":10,"Quantity":98},{"ProductId":7,"RetailerId":2,"Week":11,"Quantity":109},{"ProductId":7,"RetailerId":2,"Week":12,"Quantity":103},{"ProductId":7,"RetailerId":2,"Week":13,"Quantity":112},{"ProductId":7,"RetailerId":3,"Week":1,"Quantity":81},{"ProductId":7,"RetailerId":3,"Week":2,"Quantity":66},{"ProductId":7,"RetailerId":3,"Week":3,"Quantity":68},{"ProductId":7,"RetailerId":3,"Week":4,"Quantity":71},{"ProductId":7,"RetailerId":3,"Week":5,"Quantity":70},{"ProductId":7,"RetailerId":3,"Week":6,"Quantity":64},{"ProductId":7,"RetailerId":3,"Week":7,"Quantity":77},{"ProductId":7,"RetailerId":3,"Week":8,"Quantity":70},{"ProductId":7,"RetailerId":3,"Week":9,"Quantity":71},{"ProductId":7,"RetailerId":3,"Week":10,"Quantity":68},{"ProductId":7,"RetailerId":3,"Week":11,"Quantity":67},{"ProductId":7,"RetailerId":3,"Week":12,"Quantity":68},{"ProductId":7,"RetailerId":3,"Week":13,"Quantity":62},{"ProductId":7,"RetailerId":4,"Week":1,"Quantity":196},{"ProductId":7,"RetailerId":4,"Week":2,"Quantity":201},{"ProductId":7,"RetailerId":4,"Week":3,"Quantity":213},{"ProductId":7,"RetailerId":4,"Week":4,"Quantity":205},{"ProductId":7,"RetailerId":4,"Week":5,"Quantity":166},{"ProductId":7,"RetailerId":4,"Week":6,"Quantity":169},{"ProductId":7,"RetailerId":4,"Week":7,"Quantity":192},{"ProductId":7,"RetailerId":4,"Week":8,"Quantity":214},{"ProductId":7,"RetailerId":4,"Week":9,"Quantity":169},{"ProductId":7,"RetailerId":4,"Week":10,"Quantity":199},{"ProductId":7,"RetailerId":4,"Week":11,"Quantity":176},{"ProductId":7,"RetailerId":4,"Week":12,"Quantity":180},{"ProductId":7,"RetailerId":4,"Week":13,"Quantity":158},{"ProductId":7,"RetailerId":5,"Week":1,"Quantity":117},{"ProductId":7,"RetailerId":5,"Week":2,"Quantity":113},{"ProductId":7,"RetailerId":5,"Week":3,"Quantity":137},{"ProductId":7,"RetailerId":5,"Week":4,"Quantity":133},{"ProductId":7,"RetailerId":5,"Week":5,"Quantity":118},{"ProductId":7,"RetailerId":5,"Week":6,"Quantity":128},{"ProductId":7,"RetailerId":5,"Week":7,"Quantity":118},{"ProductId":7,"RetailerId":5,"Week":8,"Quantity":116},{"ProductId":7,"RetailerId":5,"Week":9,"Quantity":118},{"ProductId":7,"RetailerId":5,"Week":10,"Quantity":128},{"ProductId":7,"RetailerId":5,"Week":11,"Quantity":124},{"ProductId":7,"RetailerId":5,"Week":12,"Quantity":134},{"ProductId":7,"RetailerId":5,"Week":13,"Quantity":133},{"ProductId":8,"RetailerId":1,"Week":1,"Quantity":148},{"ProductId":8,"RetailerId":1,"Week":2,"Quantity":156},{"ProductId":8,"RetailerId":1,"Week":3,"Quantity":169},{"ProductId":8,"RetailerId":1,"Week":4,"Quantity":139},{"ProductId":8,"RetailerId":1,"Week":5,"Quantity":131},{"ProductId":8,"RetailerId":1,"Week":6,"Quantity":156},{"ProductId":8,"RetailerId":1,"Week":7,"Quantity":138},{"ProductId":8,"RetailerId":1,"Week":8,"Quantity":140},{"ProductId":8,"RetailerId":1,"Week":9,"Quantity":152},{"ProductId":8,"RetailerId":1,"Week":10,"Quantity":148},{"ProductId":8,"RetailerId":1,"Week":11,"Quantity":154},{"ProductId":8,"RetailerId":1,"Week":12,"Quantity":145},{"ProductId":8,"RetailerId":1,"Week":13,"Quantity":129},{"ProductId":8,"RetailerId":2,"Week":1,"Quantity":109},{"ProductId":8,"RetailerId":2,"Week":2,"Quantity":104},{"ProductId":8,"RetailerId":2,"Week":3,"Quantity":83},{"ProductId":8,"RetailerId":2,"Week":4,"Quantity":96},{"ProductId":8,"RetailerId":2,"Week":5,"Quantity":96},{"ProductId":8,"RetailerId":2,"Week":6,"Quantity":103},{"ProductId":8,"RetailerId":2,"Week":7,"Quantity":82},{"ProductId":8,"RetailerId":2,"Week":8,"Quantity":98},{"ProductId":8,"RetailerId":2,"Week":9,"Quantity":90},{"ProductId":8,"RetailerId":2,"Week":10,"Quantity":97},{"ProductId":8,"RetailerId":2,"Week":11,"Quantity":77},{"ProductId":8,"RetailerId":2,"Week":12,"Quantity":87},{"ProductId":8,"RetailerId":2,"Week":13,"Quantity":85},{"ProductId":8,"RetailerId":3,"Week":1,"Quantity":58},{"ProductId":8,"RetailerId":3,"Week":2,"Quantity":49},{"ProductId":8,"RetailerId":3,"Week":3,"Quantity":48},{"ProductId":8,"RetailerId":3,"Week":4,"Quantity":53},{"ProductId":8,"RetailerId":3,"Week":5,"Quantity":51},{"ProductId":8,"RetailerId":3,"Week":6,"Quantity":56},{"ProductId":8,"RetailerId":3,"Week":7,"Quantity":55},{"ProductId":8,"RetailerId":3,"Week":8,"Quantity":50},{"ProductId":8,"RetailerId":3,"Week":9,"Quantity":54},{"ProductId":8,"RetailerId":3,"Week":10,"Quantity":52},{"ProductId":8,"RetailerId":3,"Week":11,"Quantity":53},{"ProductId":8,"RetailerId":3,"Week":12,"Quantity":48},{"ProductId":8,"RetailerId":3,"Week":13,"Quantity":48},{"ProductId":8,"RetailerId":4,"Week":1,"Quantity":203},{"ProductId":8,"RetailerId":4,"Week":2,"Quantity":203},{"ProductId":8,"RetailerId":4,"Week":3,"Quantity":157},{"ProductId":8,"RetailerId":4,"Week":4,"Quantity":162},{"ProductId":8,"RetailerId":4,"Week":5,"Quantity":161},{"ProductId":8,"RetailerId":4,"Week":6,"Quantity":175},{"ProductId":8,"RetailerId":4,"Week":7,"Quantity":162},{"ProductId":8,"RetailerId":4,"Week":8,"Quantity":187},{"ProductId":8,"RetailerId":4,"Week":9,"Quantity":143},{"ProductId":8,"RetailerId":4,"Week":10,"Quantity":171},{"ProductId":8,"RetailerId":4,"Week":11,"Quantity":150},{"ProductId":8,"RetailerId":4,"Week":12,"Quantity":135},{"ProductId":8,"RetailerId":4,"Week":13,"Quantity":156},{"ProductId":8,"RetailerId":5,"Week":1,"Quantity":115},{"ProductId":8,"RetailerId":5,"Week":2,"Quantity":97},{"ProductId":8,"RetailerId":5,"Week":3,"Quantity":104},{"ProductId":8,"RetailerId":5,"Week":4,"Quantity":95},{"ProductId":8,"RetailerId":5,"Week":5,"Quantity":100},{"ProductId":8,"RetailerId":5,"Week":6,"Quantity":102},{"ProductId":8,"RetailerId":5,"Week":7,"Quantity":111},{"ProductId":8,"RetailerId":5,"Week":8,"Quantity":98},{"ProductId":8,"RetailerId":5,"Week":9,"Quantity":105},{"ProductId":8,"RetailerId":5,"Week":10,"Quantity":81},{"ProductId":8,"RetailerId":5,"Week":11,"Quantity":101},{"ProductId":8,"RetailerId":5,"Week":12,"Quantity":105},{"ProductId":8,"RetailerId":5,"Week":13,"Quantity":102},{"ProductId":9,"RetailerId":1,"Week":1,"Quantity":163},{"ProductId":9,"RetailerId":1,"Week":2,"Quantity":199},{"ProductId":9,"RetailerId":1,"Week":3,"Quantity":158},{"ProductId":9,"RetailerId":1,"Week":4,"Quantity":162},{"ProductId":9,"RetailerId":1,"Week":5,"Quantity":183},{"ProductId":9,"RetailerId":1,"Week":6,"Quantity":173},{"ProductId":9,"RetailerId":1,"Week":7,"Quantity":147},{"ProductId":9,"RetailerId":1,"Week":8,"Quantity":146},{"ProductId":9,"RetailerId":1,"Week":9,"Quantity":153},{"ProductId":9,"RetailerId":1,"Week":10,"Quantity":158},{"ProductId":9,"RetailerId":1,"Week":11,"Quantity":139},{"ProductId":9,"RetailerId":1,"Week":12,"Quantity":158},{"ProductId":9,"RetailerId":1,"Week":13,"Quantity":177},{"ProductId":9,"RetailerId":2,"Week":1,"Quantity":91},{"ProductId":9,"RetailerId":2,"Week":2,"Quantity":99},{"ProductId":9,"RetailerId":2,"Week":3,"Quantity":105},{"ProductId":9,"RetailerId":2,"Week":4,"Quantity":112},{"ProductId":9,"RetailerId":2,"Week":5,"Quantity":110},{"ProductId":9,"RetailerId":2,"Week":6,"Quantity":105},{"ProductId":9,"RetailerId":2,"Week":7,"Quantity":104},{"ProductId":9,"RetailerId":2,"Week":8,"Quantity":89},{"ProductId":9,"RetailerId":2,"Week":9,"Quantity":99},{"ProductId":9,"RetailerId":2,"Week":10,"Quantity":101},{"ProductId":9,"RetailerId":2,"Week":11,"Quantity":85},{"ProductId":9,"RetailerId":2,"Week":12,"Quantity":97},{"ProductId":9,"RetailerId":2,"Week":13,"Quantity":102},{"ProductId":9,"RetailerId":3,"Week":1,"Quantity":74},{"ProductId":9,"RetailerId":3,"Week":2,"Quantity":81},{"ProductId":9,"RetailerId":3,"Week":3,"Quantity":78},{"ProductId":9,"RetailerId":3,"Week":4,"Quantity":72},{"ProductId":9,"RetailerId":3,"Week":5,"Quantity":70},{"ProductId":9,"RetailerId":3,"Week":6,"Quantity":77},{"ProductId":9,"RetailerId":3,"Week":7,"Quantity":76},{"ProductId":9,"RetailerId":3,"Week":8,"Quantity":71},{"ProductId":9,"RetailerId":3,"Week":9,"Quantity":72},{"ProductId":9,"RetailerId":3,"Week":10,"Quantity":67},{"ProductId":9,"RetailerId":3,"Week":11,"Quantity":75},{"ProductId":9,"RetailerId":3,"Week":12,"Quantity":65},{"ProductId":9,"RetailerId":3,"Week":13,"Quantity":64},{"ProductId":9,"RetailerId":4,"Week":1,"Quantity":170},{"ProductId":9,"RetailerId":4,"Week":2,"Quantity":212},{"ProductId":9,"RetailerId":4,"Week":3,"Quantity":185},{"ProductId":9,"RetailerId":4,"Week":4,"Quantity":180},{"ProductId":9,"RetailerId":4,"Week":5,"Quantity":211},{"ProductId":9,"RetailerId":4,"Week":6,"Quantity":177},{"ProductId":9,"RetailerId":4,"Week":7,"Quantity":175},{"ProductId":9,"RetailerId":4,"Week":8,"Quantity":186},{"ProductId":9,"RetailerId":4,"Week":9,"Quantity":164},{"ProductId":9,"RetailerId":4,"Week":10,"Quantity":208},{"ProductId":9,"RetailerId":4,"Week":11,"Quantity":192},{"ProductId":9,"RetailerId":4,"Week":12,"Quantity":179},{"ProductId":9,"RetailerId":4,"Week":13,"Quantity":157},{"ProductId":9,"RetailerId":5,"Week":1,"Quantity":109},{"ProductId":9,"RetailerId":5,"Week":2,"Quantity":135},{"ProductId":9,"RetailerId":5,"Week":3,"Quantity":119},{"ProductId":9,"RetailerId":5,"Week":4,"Quantity":101},{"ProductId":9,"RetailerId":5,"Week":5,"Quantity":106},{"ProductId":9,"RetailerId":5,"Week":6,"Quantity":111},{"ProductId":9,"RetailerId":5,"Week":7,"Quantity":131},{"ProductId":9,"RetailerId":5,"Week":8,"Quantity":96},{"ProductId":9,"RetailerId":5,"Week":9,"Quantity":108},{"ProductId":9,"RetailerId":5,"Week":10,"Quantity":119},{"ProductId":9,"RetailerId":5,"Week":11,"Quantity":114},{"ProductId":9,"RetailerId":5,"Week":12,"Quantity":107},{"ProductId":9,"RetailerId":5,"Week":13,"Quantity":115},{"ProductId":10,"RetailerId":1,"Week":1,"Quantity":202},{"ProductId":10,"RetailerId":1,"Week":2,"Quantity":220},{"ProductId":10,"RetailerId":1,"Week":3,"Quantity":226},{"ProductId":10,"RetailerId":1,"Week":4,"Quantity":183},{"ProductId":10,"RetailerId":1,"Week":5,"Quantity":219},{"ProductId":10,"RetailerId":1,"Week":6,"Quantity":196},{"ProductId":10,"RetailerId":1,"Week":7,"Quantity":226},{"ProductId":10,"RetailerId":1,"Week":8,"Quantity":229},{"ProductId":10,"RetailerId":1,"Week":9,"Quantity":196},{"ProductId":10,"RetailerId":1,"Week":10,"Quantity":216},{"ProductId":10,"RetailerId":1,"Week":11,"Quantity":215},{"ProductId":10,"RetailerId":1,"Week":12,"Quantity":193},{"ProductId":10,"RetailerId":1,"Week":13,"Quantity":191},{"ProductId":10,"RetailerId":2,"Week":1,"Quantity":173},{"ProductId":10,"RetailerId":2,"Week":2,"Quantity":165},{"ProductId":10,"RetailerId":2,"Week":3,"Quantity":144},{"ProductId":10,"RetailerId":2,"Week":4,"Quantity":166},{"ProductId":10,"RetailerId":2,"Week":5,"Quantity":165},{"ProductId":10,"RetailerId":2,"Week":6,"Quantity":143},{"ProductId":10,"RetailerId":2,"Week":7,"Quantity":172},{"ProductId":10,"RetailerId":2,"Week":8,"Quantity":157},{"ProductId":10,"RetailerId":2,"Week":9,"Quantity":140},{"ProductId":10,"RetailerId":2,"Week":10,"Quantity":173},{"ProductId":10,"RetailerId":2,"Week":11,"Quantity":176},{"ProductId":10,"RetailerId":2,"Week":12,"Quantity":165},{"ProductId":10,"RetailerId":2,"Week":13,"Quantity":151},{"ProductId":10,"RetailerId":3,"Week":1,"Quantity":92},{"ProductId":10,"RetailerId":3,"Week":2,"Quantity":89},{"ProductId":10,"RetailerId":3,"Week":3,"Quantity":80},{"ProductId":10,"RetailerId":3,"Week":4,"Quantity":90},{"ProductId":10,"RetailerId":3,"Week":5,"Quantity":94},{"ProductId":10,"RetailerId":3,"Week":6,"Quantity":86},{"ProductId":10,"RetailerId":3,"Week":7,"Quantity":94},{"ProductId":10,"RetailerId":3,"Week":8,"Quantity":80},{"ProductId":10,"RetailerId":3,"Week":9,"Quantity":84},{"ProductId":10,"RetailerId":3,"Week":10,"Quantity":81},{"ProductId":10,"RetailerId":3,"Week":11,"Quantity":92},{"ProductId":10,"RetailerId":3,"Week":12,"Quantity":94},{"ProductId":10,"RetailerId":3,"Week":13,"Quantity":95},{"ProductId":10,"RetailerId":4,"Week":1,"Quantity":322},{"ProductId":10,"RetailerId":4,"Week":2,"Quantity":269},{"ProductId":10,"RetailerId":4,"Week":3,"Quantity":291},{"ProductId":10,"RetailerId":4,"Week":4,"Quantity":308},{"ProductId":10,"RetailerId":4,"Week":5,"Quantity":298},{"ProductId":10,"RetailerId":4,"Week":6,"Quantity":255},{"ProductId":10,"RetailerId":4,"Week":7,"Quantity":273},{"ProductId":10,"RetailerId":4,"Week":8,"Quantity":260},{"ProductId":10,"RetailerId":4,"Week":9,"Quantity":283},{"ProductId":10,"RetailerId":4,"Week":10,"Quantity":260},{"ProductId":10,"RetailerId":4,"Week":11,"Quantity":318},{"ProductId":10,"RetailerId":4,"Week":12,"Quantity":328},{"ProductId":10,"RetailerId":4,"Week":13,"Quantity":333},{"ProductId":10,"RetailerId":5,"Week":1,"Quantity":151},{"ProductId":10,"RetailerId":5,"Week":2,"Quantity":131},{"ProductId":10,"RetailerId":5,"Week":3,"Quantity":152},{"ProductId":10,"RetailerId":5,"Week":4,"Quantity":137},{"ProductId":10,"RetailerId":5,"Week":5,"Quantity":170},{"ProductId":10,"RetailerId":5,"Week":6,"Quantity":174},{"ProductId":10,"RetailerId":5,"Week":7,"Quantity":151},{"ProductId":10,"RetailerId":5,"Week":8,"Quantity":144},{"ProductId":10,"RetailerId":5,"Week":9,"Quantity":152},{"ProductId":10,"RetailerId":5,"Week":10,"Quantity":158},{"ProductId":10,"RetailerId":5,"Week":11,"Quantity":144},{"ProductId":10,"RetailerId":5,"Week":12,"Quantity":167},{"ProductId":10,"RetailerId":5,"Week":13,"Quantity":147},{"ProductId":11,"RetailerId":1,"Week":1,"Quantity":119},{"ProductId":11,"RetailerId":1,"Week":2,"Quantity":126},{"ProductId":11,"RetailerId":1,"Week":3,"Quantity":115},{"ProductId":11,"RetailerId":1,"Week":4,"Quantity":133},{"ProductId":11,"RetailerId":1,"Week":5,"Quantity":119},{"ProductId":11,"RetailerId":1,"Week":6,"Quantity":142},{"ProductId":11,"RetailerId":1,"Week":7,"Quantity":108},{"ProductId":11,"RetailerId":1,"Week":8,"Quantity":124},{"ProductId":11,"RetailerId":1,"Week":9,"Quantity":115},{"ProductId":11,"RetailerId":1,"Week":10,"Quantity":125},{"ProductId":11,"RetailerId":1,"Week":11,"Quantity":105},{"ProductId":11,"RetailerId":1,"Week":12,"Quantity":119},{"ProductId":11,"RetailerId":1,"Week":13,"Quantity":111},{"ProductId":11,"RetailerId":2,"Week":1,"Quantity":89},{"ProductId":11,"RetailerId":2,"Week":2,"Quantity":84},{"ProductId":11,"RetailerId":2,"Week":3,"Quantity":81},{"ProductId":11,"RetailerId":2,"Week":4,"Quantity":71},{"ProductId":11,"RetailerId":2,"Week":5,"Quantity":80},{"ProductId":11,"RetailerId":2,"Week":6,"Quantity":70},{"ProductId":11,"RetailerId":2,"Week":7,"Quantity":78},{"ProductId":11,"RetailerId":2,"Week":8,"Quantity":75},{"ProductId":11,"RetailerId":2,"Week":9,"Quantity":72},{"ProductId":11,"RetailerId":2,"Week":10,"Quantity":75},{"ProductId":11,"RetailerId":2,"Week":11,"Quantity":70},{"ProductId":11,"RetailerId":2,"Week":12,"Quantity":70},{"ProductId":11,"RetailerId":2,"Week":13,"Quantity":78},{"ProductId":11,"RetailerId":3,"Week":1,"Quantity":62},{"ProductId":11,"RetailerId":3,"Week":2,"Quantity":55},{"ProductId":11,"RetailerId":3,"Week":3,"Quantity":60},{"ProductId":11,"RetailerId":3,"Week":4,"Quantity":58},{"ProductId":11,"RetailerId":3,"Week":5,"Quantity":51},{"ProductId":11,"RetailerId":3,"Week":6,"Quantity":55},{"ProductId":11,"RetailerId":3,"Week":7,"Quantity":58},{"ProductId":11,"RetailerId":3,"Week":8,"Quantity":49},{"ProductId":11,"RetailerId":3,"Week":9,"Quantity":51},{"ProductId":11,"RetailerId":3,"Week":10,"Quantity":61},{"ProductId":11,"RetailerId":3,"Week":11,"Quantity":60},{"ProductId":11,"RetailerId":3,"Week":12,"Quantity":59},{"ProductId":11,"RetailerId":3,"Week":13,"Quantity":45},{"ProductId":11,"RetailerId":4,"Week":1,"Quantity":165},{"ProductId":11,"RetailerId":4,"Week":2,"Quantity":154},{"ProductId":11,"RetailerId":4,"Week":3,"Quantity":144},{"ProductId":11,"RetailerId":4,"Week":4,"Quantity":164},{"ProductId":11,"RetailerId":4,"Week":5,"Quantity":168},{"ProductId":11,"RetailerId":4,"Week":6,"Quantity":159},{"ProductId":11,"RetailerId":4,"Week":7,"Quantity":170},{"ProductId":11,"RetailerId":4,"Week":8,"Quantity":178},{"ProductId":11,"RetailerId":4,"Week":9,"Quantity":147},{"ProductId":11,"RetailerId":4,"Week":10,"Quantity":142},{"ProductId":11,"RetailerId":4,"Week":11,"Quantity":147},{"ProductId":11,"RetailerId":4,"Week":12,"Quantity":179},{"ProductId":11,"RetailerId":4,"Week":13,"Quantity":138},{"ProductId":11,"RetailerId":5,"Week":1,"Quantity":116},{"ProductId":11,"RetailerId":5,"Week":2,"Quantity":129},{"ProductId":11,"RetailerId":5,"Week":3,"Quantity":120},{"ProductId":11,"RetailerId":5,"Week":4,"Quantity":107},{"ProductId":11,"RetailerId":5,"Week":5,"Quantity":122},{"ProductId":11,"RetailerId":5,"Week":6,"Quantity":120},{"ProductId":11,"RetailerId":5,"Week":7,"Quantity":110},{"ProductId":11,"RetailerId":5,"Week":8,"Quantity":123},{"ProductId":11,"RetailerId":5,"Week":9,"Quantity":102},{"ProductId":11,"RetailerId":5,"Week":10,"Quantity":105},{"ProductId":11,"RetailerId":5,"Week":11,"Quantity":91},{"ProductId":11,"RetailerId":5,"Week":12,"Quantity":122},{"ProductId":11,"RetailerId":5,"Week":13,"Quantity":97},{"ProductId":12,"RetailerId":1,"Week":1,"Quantity":121},{"ProductId":12,"RetailerId":1,"Week":2,"Quantity":143},{"ProductId":12,"RetailerId":1,"Week":3,"Quantity":129},{"ProductId":12,"RetailerId":1,"Week":4,"Quantity":154},{"ProductId":12,"RetailerId":1,"Week":5,"Quantity":116},{"ProductId":12,"RetailerId":1,"Week":6,"Quantity":117},{"ProductId":12,"RetailerId":1,"Week":7,"Quantity":126},{"ProductId":12,"RetailerId":1,"Week":8,"Quantity":132},{"ProductId":12,"RetailerId":1,"Week":9,"Quantity":135},{"ProductId":12,"RetailerId":1,"Week":10,"Quantity":146},{"ProductId":12,"RetailerId":1,"Week":11,"Quantity":164},{"ProductId":12,"RetailerId":1,"Week":12,"Quantity":158},{"ProductId":12,"RetailerId":1,"Week":13,"Quantity":169},{"ProductId":12,"RetailerId":2,"Week":1,"Quantity":71},{"ProductId":12,"RetailerId":2,"Week":2,"Quantity":76},{"ProductId":12,"RetailerId":2,"Week":3,"Quantity":69},{"ProductId":12,"RetailerId":2,"Week":4,"Quantity":78},{"ProductId":12,"RetailerId":2,"Week":5,"Quantity":84},{"ProductId":12,"RetailerId":2,"Week":6,"Quantity":89},{"ProductId":12,"RetailerId":2,"Week":7,"Quantity":77},{"ProductId":12,"RetailerId":2,"Week":8,"Quantity":86},{"ProductId":12,"RetailerId":2,"Week":9,"Quantity":96},{"ProductId":12,"RetailerId":2,"Week":10,"Quantity":90},{"ProductId":12,"RetailerId":2,"Week":11,"Quantity":88},{"ProductId":12,"RetailerId":2,"Week":12,"Quantity":81},{"ProductId":12,"RetailerId":2,"Week":13,"Quantity":95},{"ProductId":12,"RetailerId":3,"Week":1,"Quantity":52},{"ProductId":12,"RetailerId":3,"Week":2,"Quantity":66},{"ProductId":12,"RetailerId":3,"Week":3,"Quantity":70},{"ProductId":12,"RetailerId":3,"Week":4,"Quantity":68},{"ProductId":12,"RetailerId":3,"Week":5,"Quantity":55},{"ProductId":12,"RetailerId":3,"Week":6,"Quantity":70},{"ProductId":12,"RetailerId":3,"Week":7,"Quantity":72},{"ProductId":12,"RetailerId":3,"Week":8,"Quantity":71},{"ProductId":12,"RetailerId":3,"Week":9,"Quantity":70},{"ProductId":12,"RetailerId":3,"Week":10,"Quantity":64},{"ProductId":12,"RetailerId":3,"Week":11,"Quantity":65},{"ProductId":12,"RetailerId":3,"Week":12,"Quantity":77},{"ProductId":12,"RetailerId":3,"Week":13,"Quantity":65},{"ProductId":12,"RetailerId":4,"Week":1,"Quantity":155},{"ProductId":12,"RetailerId":4,"Week":2,"Quantity":170},{"ProductId":12,"RetailerId":4,"Week":3,"Quantity":190},{"ProductId":12,"RetailerId":4,"Week":4,"Quantity":163},{"ProductId":12,"RetailerId":4,"Week":5,"Quantity":189},{"ProductId":12,"RetailerId":4,"Week":6,"Quantity":206},{"ProductId":12,"RetailerId":4,"Week":7,"Quantity":183},{"ProductId":12,"RetailerId":4,"Week":8,"Quantity":206},{"ProductId":12,"RetailerId":4,"Week":9,"Quantity":189},{"ProductId":12,"RetailerId":4,"Week":10,"Quantity":193},{"ProductId":12,"RetailerId":4,"Week":11,"Quantity":197},{"ProductId":12,"RetailerId":4,"Week":12,"Quantity":192},{"ProductId":12,"RetailerId":4,"Week":13,"Quantity":190},{"ProductId":12,"RetailerId":5,"Week":1,"Quantity":90},{"ProductId":12,"RetailerId":5,"Week":2,"Quantity":106},{"ProductId":12,"RetailerId":5,"Week":3,"Quantity":109},{"ProductId":12,"RetailerId":5,"Week":4,"Quantity":106},{"ProductId":12,"RetailerId":5,"Week":5,"Quantity":103},{"ProductId":12,"RetailerId":5,"Week":6,"Quantity":106},{"ProductId":12,"RetailerId":5,"Week":7,"Quantity":106},{"ProductId":12,"RetailerId":5,"Week":8,"Quantity":120},{"ProductId":12,"RetailerId":5,"Week":9,"Quantity":119},{"ProductId":12,"RetailerId":5,"Week":10,"Quantity":124},{"ProductId":12,"RetailerId":5,"Week":11,"Quantity":110},{"ProductId":12,"RetailerId":5,"Week":12,"Quantity":110},{"ProductId":12,"RetailerId":5,"Week":13,"Quantity":123},{"ProductId":13,"RetailerId":1,"Week":1,"Quantity":234},{"ProductId":13,"RetailerId":1,"Week":2,"Quantity":217},{"ProductId":13,"RetailerId":1,"Week":3,"Quantity":218},{"ProductId":13,"RetailerId":1,"Week":4,"Quantity":216},{"ProductId":13,"RetailerId":1,"Week":5,"Quantity":240},{"ProductId":13,"RetailerId":1,"Week":6,"Quantity":269},{"ProductId":13,"RetailerId":1,"Week":7,"Quantity":249},{"ProductId":13,"RetailerId":1,"Week":8,"Quantity":307},{"ProductId":13,"RetailerId":1,"Week":9,"Quantity":275},{"ProductId":13,"RetailerId":1,"Week":10,"Quantity":271},{"ProductId":13,"RetailerId":1,"Week":11,"Quantity":333},{"ProductId":13,"RetailerId":1,"Week":12,"Quantity":275},{"ProductId":13,"RetailerId":1,"Week":13,"Quantity":340},{"ProductId":13,"RetailerId":2,"Week":1,"Quantity":150},{"ProductId":13,"RetailerId":2,"Week":2,"Quantity":175},{"ProductId":13,"RetailerId":2,"Week":3,"Quantity":192},{"ProductId":13,"RetailerId":2,"Week":4,"Quantity":171},{"ProductId":13,"RetailerId":2,"Week":5,"Quantity":190},{"ProductId":13,"RetailerId":2,"Week":6,"Quantity":186},{"ProductId":13,"RetailerId":2,"Week":7,"Quantity":190},{"ProductId":13,"RetailerId":2,"Week":8,"Quantity":212},{"ProductId":13,"RetailerId":2,"Week":9,"Quantity":213},{"ProductId":13,"RetailerId":2,"Week":10,"Quantity":195},{"ProductId":13,"RetailerId":2,"Week":11,"Quantity":226},{"ProductId":13,"RetailerId":2,"Week":12,"Quantity":199},{"ProductId":13,"RetailerId":2,"Week":13,"Quantity":193},{"ProductId":13,"RetailerId":3,"Week":1,"Quantity":79},{"ProductId":13,"RetailerId":3,"Week":2,"Quantity":76},{"ProductId":13,"RetailerId":3,"Week":3,"Quantity":76},{"ProductId":13,"RetailerId":3,"Week":4,"Quantity":77},{"ProductId":13,"RetailerId":3,"Week":5,"Quantity":76},{"ProductId":13,"RetailerId":3,"Week":6,"Quantity":86},{"ProductId":13,"RetailerId":3,"Week":7,"Quantity":100},{"ProductId":13,"RetailerId":3,"Week":8,"Quantity":106},{"ProductId":13,"RetailerId":3,"Week":9,"Quantity":104},{"ProductId":13,"RetailerId":3,"Week":10,"Quantity":93},{"ProductId":13,"RetailerId":3,"Week":11,"Quantity":91},{"ProductId":13,"RetailerId":3,"Week":12,"Quantity":104},{"ProductId":13,"RetailerId":3,"Week":13,"Quantity":101},{"ProductId":13,"RetailerId":4,"Week":1,"Quantity":303},{"ProductId":13,"RetailerId":4,"Week":2,"Quantity":281},{"ProductId":13,"RetailerId":4,"Week":3,"Quantity":315},{"ProductId":13,"RetailerId":4,"Week":4,"Quantity":275},{"ProductId":13,"RetailerId":4,"Week":5,"Quantity":343},{"ProductId":13,"RetailerId":4,"Week":6,"Quantity":284},{"ProductId":13,"RetailerId":4,"Week":7,"Quantity":283},{"ProductId":13,"RetailerId":4,"Week":8,"Quantity":300},{"ProductId":13,"RetailerId":4,"Week":9,"Quantity":324},{"ProductId":13,"RetailerId":4,"Week":10,"Quantity":306},{"ProductId":13,"RetailerId":4,"Week":11,"Quantity":371},{"ProductId":13,"RetailerId":4,"Week":12,"Quantity":372},{"ProductId":13,"RetailerId":4,"Week":13,"Quantity":356},{"ProductId":13,"RetailerId":5,"Week":1,"Quantity":130},{"ProductId":13,"RetailerId":5,"Week":2,"Quantity":134},{"ProductId":13,"RetailerId":5,"Week":3,"Quantity":164},{"ProductId":13,"RetailerId":5,"Week":4,"Quantity":125},{"ProductId":13,"RetailerId":5,"Week":5,"Quantity":163},{"ProductId":13,"RetailerId":5,"Week":6,"Quantity":176},{"ProductId":13,"RetailerId":5,"Week":7,"Quantity":174},{"ProductId":13,"RetailerId":5,"Week":8,"Quantity":173},{"ProductId":13,"RetailerId":5,"Week":9,"Quantity":158},{"ProductId":13,"RetailerId":5,"Week":10,"Quantity":152},{"ProductId":13,"RetailerId":5,"Week":11,"Quantity":195},{"ProductId":13,"RetailerId":5,"Week":12,"Quantity":148},{"ProductId":13,"RetailerId":5,"Week":13,"Quantity":173},{"ProductId":14,"RetailerId":1,"Week":1,"Quantity":196},{"ProductId":14,"RetailerId":1,"Week":2,"Quantity":203},{"ProductId":14,"RetailerId":1,"Week":3,"Quantity":234},{"ProductId":14,"RetailerId":1,"Week":4,"Quantity":233},{"ProductId":14,"RetailerId":1,"Week":5,"Quantity":214},{"ProductId":14,"RetailerId":1,"Week":6,"Quantity":232},{"ProductId":14,"RetailerId":1,"Week":7,"Quantity":183},{"ProductId":14,"RetailerId":1,"Week":8,"Quantity":198},{"ProductId":14,"RetailerId":1,"Week":9,"Quantity":218},{"ProductId":14,"RetailerId":1,"Week":10,"Quantity":183},{"ProductId":14,"RetailerId":1,"Week":11,"Quantity":179},{"ProductId":14,"RetailerId":1,"Week":12,"Quantity":215},{"ProductId":14,"RetailerId":1,"Week":13,"Quantity":173},{"ProductId":14,"RetailerId":2,"Week":1,"Quantity":143},{"ProductId":14,"RetailerId":2,"Week":2,"Quantity":140},{"ProductId":14,"RetailerId":2,"Week":3,"Quantity":142},{"ProductId":14,"RetailerId":2,"Week":4,"Quantity":134},{"ProductId":14,"RetailerId":2,"Week":5,"Quantity":137},{"ProductId":14,"RetailerId":2,"Week":6,"Quantity":114},{"ProductId":14,"RetailerId":2,"Week":7,"Quantity":105},{"ProductId":14,"RetailerId":2,"Week":8,"Quantity":123},{"ProductId":14,"RetailerId":2,"Week":9,"Quantity":119},{"ProductId":14,"RetailerId":2,"Week":10,"Quantity":109},{"ProductId":14,"RetailerId":2,"Week":11,"Quantity":116},{"ProductId":14,"RetailerId":2,"Week":12,"Quantity":128},{"ProductId":14,"RetailerId":2,"Week":13,"Quantity":109},{"ProductId":14,"RetailerId":3,"Week":1,"Quantity":86},{"ProductId":14,"RetailerId":3,"Week":2,"Quantity":79},{"ProductId":14,"RetailerId":3,"Week":3,"Quantity":79},{"ProductId":14,"RetailerId":3,"Week":4,"Quantity":84},{"ProductId":14,"RetailerId":3,"Week":5,"Quantity":80},{"ProductId":14,"RetailerId":3,"Week":6,"Quantity":82},{"ProductId":14,"RetailerId":3,"Week":7,"Quantity":87},{"ProductId":14,"RetailerId":3,"Week":8,"Quantity":71},{"ProductId":14,"RetailerId":3,"Week":9,"Quantity":72},{"ProductId":14,"RetailerId":3,"Week":10,"Quantity":79},{"ProductId":14,"RetailerId":3,"Week":11,"Quantity":74},{"ProductId":14,"RetailerId":3,"Week":12,"Quantity":66},{"ProductId":14,"RetailerId":3,"Week":13,"Quantity":77},{"ProductId":14,"RetailerId":4,"Week":1,"Quantity":275},{"ProductId":14,"RetailerId":4,"Week":2,"Quantity":253},{"ProductId":14,"RetailerId":4,"Week":3,"Quantity":299},{"ProductId":14,"RetailerId":4,"Week":4,"Quantity":287},{"ProductId":14,"RetailerId":4,"Week":5,"Quantity":260},{"ProductId":14,"RetailerId":4,"Week":6,"Quantity":251},{"ProductId":14,"RetailerId":4,"Week":7,"Quantity":223},{"ProductId":14,"RetailerId":4,"Week":8,"Quantity":279},{"ProductId":14,"RetailerId":4,"Week":9,"Quantity":248},{"ProductId":14,"RetailerId":4,"Week":10,"Quantity":245},{"ProductId":14,"RetailerId":4,"Week":11,"Quantity":242},{"ProductId":14,"RetailerId":4,"Week":12,"Quantity":256},{"ProductId":14,"RetailerId":4,"Week":13,"Quantity":238},{"ProductId":14,"RetailerId":5,"Week":1,"Quantity":126},{"ProductId":14,"RetailerId":5,"Week":2,"Quantity":157},{"ProductId":14,"RetailerId":5,"Week":3,"Quantity":157},{"ProductId":14,"RetailerId":5,"Week":4,"Quantity":126},{"ProductId":14,"RetailerId":5,"Week":5,"Quantity":150},{"ProductId":14,"RetailerId":5,"Week":6,"Quantity":131},{"ProductId":14,"RetailerId":5,"Week":7,"Quantity":148},{"ProductId":14,"RetailerId":5,"Week":8,"Quantity":116},{"ProductId":14,"RetailerId":5,"Week":9,"Quantity":124},{"ProductId":14,"RetailerId":5,"Week":10,"Quantity":114},{"ProductId":14,"RetailerId":5,"Week":11,"Quantity":121},{"ProductId":14,"RetailerId":5,"Week":12,"Quantity":113},{"ProductId":14,"RetailerId":5,"Week":13,"Quantity":133},{"ProductId":15,"RetailerId":1,"Week":1,"Quantity":117},{"ProductId":15,"RetailerId":1,"Week":2,"Quantity":138},{"ProductId":15,"RetailerId":1,"Week":3,"Quantity":144},{"ProductId":15,"RetailerId":1,"Week":4,"Quantity":132},{"ProductId":15,"RetailerId":1,"Week":5,"Quantity":165},{"ProductId":15,"RetailerId":1,"Week":6,"Quantity":163},{"ProductId":15,"RetailerId":1,"Week":7,"Quantity":155},{"ProductId":15,"RetailerId":1,"Week":8,"Quantity":163},{"ProductId":15,"RetailerId":1,"Week":9,"Quantity":143},{"ProductId":15,"RetailerId":1,"Week":10,"Quantity":172},{"ProductId":15,"RetailerId":1,"Week":11,"Quantity":158},{"ProductId":15,"RetailerId":1,"Week":12,"Quantity":181},{"ProductId":15,"RetailerId":1,"Week":13,"Quantity":173},{"ProductId":15,"RetailerId":2,"Week":1,"Quantity":89},{"ProductId":15,"RetailerId":2,"Week":2,"Quantity":81},{"ProductId":15,"RetailerId":2,"Week":3,"Quantity":78},{"ProductId":15,"RetailerId":2,"Week":4,"Quantity":81},{"ProductId":15,"RetailerId":2,"Week":5,"Quantity":92},{"ProductId":15,"RetailerId":2,"Week":6,"Quantity":100},{"ProductId":15,"RetailerId":2,"Week":7,"Quantity":87},{"ProductId":15,"RetailerId":2,"Week":8,"Quantity":92},{"ProductId":15,"RetailerId":2,"Week":9,"Quantity":100},{"ProductId":15,"RetailerId":2,"Week":10,"Quantity":103},{"ProductId":15,"RetailerId":2,"Week":11,"Quantity":105},{"ProductId":15,"RetailerId":2,"Week":12,"Quantity":98},{"ProductId":15,"RetailerId":2,"Week":13,"Quantity":117},{"ProductId":15,"RetailerId":3,"Week":1,"Quantity":46},{"ProductId":15,"RetailerId":3,"Week":2,"Quantity":49},{"ProductId":15,"RetailerId":3,"Week":3,"Quantity":54},{"ProductId":15,"RetailerId":3,"Week":4,"Quantity":50},{"ProductId":15,"RetailerId":3,"Week":5,"Quantity":55},{"ProductId":15,"RetailerId":3,"Week":6,"Quantity":49},{"ProductId":15,"RetailerId":3,"Week":7,"Quantity":47},{"ProductId":15,"RetailerId":3,"Week":8,"Quantity":47},{"ProductId":15,"RetailerId":3,"Week":9,"Quantity":49},{"ProductId":15,"RetailerId":3,"Week":10,"Quantity":55},{"ProductId":15,"RetailerId":3,"Week":11,"Quantity":64},{"ProductId":15,"RetailerId":3,"Week":12,"Quantity":49},{"ProductId":15,"RetailerId":3,"Week":13,"Quantity":62},{"ProductId":15,"RetailerId":4,"Week":1,"Quantity":143},{"ProductId":15,"RetailerId":4,"Week":2,"Quantity":144},{"ProductId":15,"RetailerId":4,"Week":3,"Quantity":145},{"ProductId":15,"RetailerId":4,"Week":4,"Quantity":140},{"ProductId":15,"RetailerId":4,"Week":5,"Quantity":143},{"ProductId":15,"RetailerId":4,"Week":6,"Quantity":148},{"ProductId":15,"RetailerId":4,"Week":7,"Quantity":161},{"ProductId":15,"RetailerId":4,"Week":8,"Quantity":187},{"ProductId":15,"RetailerId":4,"Week":9,"Quantity":204},{"ProductId":15,"RetailerId":4,"Week":10,"Quantity":168},{"ProductId":15,"RetailerId":4,"Week":11,"Quantity":181},{"ProductId":15,"RetailerId":4,"Week":12,"Quantity":192},{"ProductId":15,"RetailerId":4,"Week":13,"Quantity":200},{"ProductId":15,"RetailerId":5,"Week":1,"Quantity":83},{"ProductId":15,"RetailerId":5,"Week":2,"Quantity":89},{"ProductId":15,"RetailerId":5,"Week":3,"Quantity":86},{"ProductId":15,"RetailerId":5,"Week":4,"Quantity":81},{"ProductId":15,"RetailerId":5,"Week":5,"Quantity":79},{"ProductId":15,"RetailerId":5,"Week":6,"Quantity":82},{"ProductId":15,"RetailerId":5,"Week":7,"Quantity":104},{"ProductId":15,"RetailerId":5,"Week":8,"Quantity":94},{"ProductId":15,"RetailerId":5,"Week":9,"Quantity":95},{"ProductId":15,"RetailerId":5,"Week":10,"Quantity":112},{"ProductId":15,"RetailerId":5,"Week":11,"Quantity":109},{"ProductId":15,"RetailerId":5,"Week":12,"Quantity":98},{"ProductId":15,"RetailerId":5,"Week":13,"Quantity":107},{"ProductId":16,"RetailerId":1,"Week":1,"Quantity":129},{"ProductId":16,"RetailerId":1,"Week":2,"Quantity":129},{"ProductId":16,"RetailerId":1,"Week":3,"Quantity":119},{"ProductId":16,"RetailerId":1,"Week":4,"Quantity":139},{"ProductId":16,"RetailerId":1,"Week":5,"Quantity":144},{"ProductId":16,"RetailerId":1,"Week":6,"Quantity":160},{"ProductId":16,"RetailerId":1,"Week":7,"Quantity":159},{"ProductId":16,"RetailerId":1,"Week":8,"Quantity":146},{"ProductId":16,"RetailerId":1,"Week":9,"Quantity":132},{"ProductId":16,"RetailerId":1,"Week":10,"Quantity":141},{"ProductId":16,"RetailerId":1,"Week":11,"Quantity":175},{"ProductId":16,"RetailerId":1,"Week":12,"Quantity":136},{"ProductId":16,"RetailerId":1,"Week":13,"Quantity":181},{"ProductId":16,"RetailerId":2,"Week":1,"Quantity":87},{"ProductId":16,"RetailerId":2,"Week":2,"Quantity":78},{"ProductId":16,"RetailerId":2,"Week":3,"Quantity":89},{"ProductId":16,"RetailerId":2,"Week":4,"Quantity":90},{"ProductId":16,"RetailerId":2,"Week":5,"Quantity":97},{"ProductId":16,"RetailerId":2,"Week":6,"Quantity":91},{"ProductId":16,"RetailerId":2,"Week":7,"Quantity":82},{"ProductId":16,"RetailerId":2,"Week":8,"Quantity":95},{"ProductId":16,"RetailerId":2,"Week":9,"Quantity":100},{"ProductId":16,"RetailerId":2,"Week":10,"Quantity":103},{"ProductId":16,"RetailerId":2,"Week":11,"Quantity":108},{"ProductId":16,"RetailerId":2,"Week":12,"Quantity":87},{"ProductId":16,"RetailerId":2,"Week":13,"Quantity":92},{"ProductId":16,"RetailerId":3,"Week":1,"Quantity":62},{"ProductId":16,"RetailerId":3,"Week":2,"Quantity":64},{"ProductId":16,"RetailerId":3,"Week":3,"Quantity":57},{"ProductId":16,"RetailerId":3,"Week":4,"Quantity":64},{"ProductId":16,"RetailerId":3,"Week":5,"Quantity":57},{"ProductId":16,"RetailerId":3,"Week":6,"Quantity":72},{"ProductId":16,"RetailerId":3,"Week":7,"Quantity":62},{"ProductId":16,"RetailerId":3,"Week":8,"Quantity":60},{"ProductId":16,"RetailerId":3,"Week":9,"Quantity":60},{"ProductId":16,"RetailerId":3,"Week":10,"Quantity":70},{"ProductId":16,"RetailerId":3,"Week":11,"Quantity":80},{"ProductId":16,"RetailerId":3,"Week":12,"Quantity":82},{"ProductId":16,"RetailerId":3,"Week":13,"Quantity":65},{"ProductId":16,"RetailerId":4,"Week":1,"Quantity":180},{"ProductId":16,"RetailerId":4,"Week":2,"Quantity":143},{"ProductId":16,"RetailerId":4,"Week":3,"Quantity":153},{"ProductId":16,"RetailerId":4,"Week":4,"Quantity":181},{"ProductId":16,"RetailerId":4,"Week":5,"Quantity":178},{"ProductId":16,"RetailerId":4,"Week":6,"Quantity":160},{"ProductId":16,"RetailerId":4,"Week":7,"Quantity":188},{"ProductId":16,"RetailerId":4,"Week":8,"Quantity":191},{"ProductId":16,"RetailerId":4,"Week":9,"Quantity":202},{"ProductId":16,"RetailerId":4,"Week":10,"Quantity":202},{"ProductId":16,"RetailerId":4,"Week":11,"Quantity":205},{"ProductId":16,"RetailerId":4,"Week":12,"Quantity":195},{"ProductId":16,"RetailerId":4,"Week":13,"Quantity":175},{"ProductId":16,"RetailerId":5,"Week":1,"Quantity":110},{"ProductId":16,"RetailerId":5,"Week":2,"Quantity":100},{"ProductId":16,"RetailerId":5,"Week":3,"Quantity":109},{"ProductId":16,"RetailerId":5,"Week":4,"Quantity":116},{"ProductId":16,"RetailerId":5,"Week":5,"Quantity":88},{"ProductId":16,"RetailerId":5,"Week":6,"Quantity":103},{"ProductId":16,"RetailerId":5,"Week":7,"Quantity":111},{"ProductId":16,"RetailerId":5,"Week":8,"Quantity":113},{"ProductId":16,"RetailerId":5,"Week":9,"Quantity":110},{"ProductId":16,"RetailerId":5,"Week":10,"Quantity":103},{"ProductId":16,"RetailerId":5,"Week":11,"Quantity":107},{"ProductId":16,"RetailerId":5,"Week":12,"Quantity":104},{"ProductId":16,"RetailerId":5,"Week":13,"Quantity":125},{"ProductId":17,"RetailerId":1,"Week":1,"Quantity":221},{"ProductId":17,"RetailerId":1,"Week":2,"Quantity":223},{"ProductId":17,"RetailerId":1,"Week":3,"Quantity":172},{"ProductId":17,"RetailerId":1,"Week":4,"Quantity":207},{"ProductId":17,"RetailerId":1,"Week":5,"Quantity":216},{"ProductId":17,"RetailerId":1,"Week":6,"Quantity":224},{"ProductId":17,"RetailerId":1,"Week":7,"Quantity":178},{"ProductId":17,"RetailerId":1,"Week":8,"Quantity":171},{"ProductId":17,"RetailerId":1,"Week":9,"Quantity":211},{"ProductId":17,"RetailerId":1,"Week":10,"Quantity":223},{"ProductId":17,"RetailerId":1,"Week":11,"Quantity":228},{"ProductId":17,"RetailerId":1,"Week":12,"Quantity":208},{"ProductId":17,"RetailerId":1,"Week":13,"Quantity":214},{"ProductId":17,"RetailerId":2,"Week":1,"Quantity":125},{"ProductId":17,"RetailerId":2,"Week":2,"Quantity":117},{"ProductId":17,"RetailerId":2,"Week":3,"Quantity":119},{"ProductId":17,"RetailerId":2,"Week":4,"Quantity":133},{"ProductId":17,"RetailerId":2,"Week":5,"Quantity":123},{"ProductId":17,"RetailerId":2,"Week":6,"Quantity":119},{"ProductId":17,"RetailerId":2,"Week":7,"Quantity":133},{"ProductId":17,"RetailerId":2,"Week":8,"Quantity":132},{"ProductId":17,"RetailerId":2,"Week":9,"Quantity":107},{"ProductId":17,"RetailerId":2,"Week":10,"Quantity":117},{"ProductId":17,"RetailerId":2,"Week":11,"Quantity":114},{"ProductId":17,"RetailerId":2,"Week":12,"Quantity":122},{"ProductId":17,"RetailerId":2,"Week":13,"Quantity":122},{"ProductId":17,"RetailerId":3,"Week":1,"Quantity":68},{"ProductId":17,"RetailerId":3,"Week":2,"Quantity":58},{"ProductId":17,"RetailerId":3,"Week":3,"Quantity":71},{"ProductId":17,"RetailerId":3,"Week":4,"Quantity":72},{"ProductId":17,"RetailerId":3,"Week":5,"Quantity":76},{"ProductId":17,"RetailerId":3,"Week":6,"Quantity":69},{"ProductId":17,"RetailerId":3,"Week":7,"Quantity":59},{"ProductId":17,"RetailerId":3,"Week":8,"Quantity":69},{"ProductId":17,"RetailerId":3,"Week":9,"Quantity":71},{"ProductId":17,"RetailerId":3,"Week":10,"Quantity":61},{"ProductId":17,"RetailerId":3,"Week":11,"Quantity":73},{"ProductId":17,"RetailerId":3,"Week":12,"Quantity":77},{"ProductId":17,"RetailerId":3,"Week":13,"Quantity":62},{"ProductId":17,"RetailerId":4,"Week":1,"Quantity":207},{"ProductId":17,"RetailerId":4,"Week":2,"Quantity":175},{"ProductId":17,"RetailerId":4,"Week":3,"Quantity":219},{"ProductId":17,"RetailerId":4,"Week":4,"Quantity":211},{"ProductId":17,"RetailerId":4,"Week":5,"Quantity":209},{"ProductId":17,"RetailerId":4,"Week":6,"Quantity":208},{"ProductId":17,"RetailerId":4,"Week":7,"Quantity":193},{"ProductId":17,"RetailerId":4,"Week":8,"Quantity":183},{"ProductId":17,"RetailerId":4,"Week":9,"Quantity":180},{"ProductId":17,"RetailerId":4,"Week":10,"Quantity":203},{"ProductId":17,"RetailerId":4,"Week":11,"Quantity":176},{"ProductId":17,"RetailerId":4,"Week":12,"Quantity":219},{"ProductId":17,"RetailerId":4,"Week":13,"Quantity":206},{"ProductId":17,"RetailerId":5,"Week":1,"Quantity":115},{"ProductId":17,"RetailerId":5,"Week":2,"Quantity":113},{"ProductId":17,"RetailerId":5,"Week":3,"Quantity":114},{"ProductId":17,"RetailerId":5,"Week":4,"Quantity":128},{"ProductId":17,"RetailerId":5,"Week":5,"Quantity":116},{"ProductId":17,"RetailerId":5,"Week":6,"Quantity":132},{"ProductId":17,"RetailerId":5,"Week":7,"Quantity":149},{"ProductId":17,"RetailerId":5,"Week":8,"Quantity":146},{"ProductId":17,"RetailerId":5,"Week":9,"Quantity":130},{"ProductId":17,"RetailerId":5,"Week":10,"Quantity":142},{"ProductId":17,"RetailerId":5,"Week":11,"Quantity":138},{"ProductId":17,"RetailerId":5,"Week":12,"Quantity":135},{"ProductId":17,"RetailerId":5,"Week":13,"Quantity":136},{"ProductId":18,"RetailerId":1,"Week":1,"Quantity":262},{"ProductId":18,"RetailerId":1,"Week":2,"Quantity":232},{"ProductId":18,"RetailerId":1,"Week":3,"Quantity":219},{"ProductId":18,"RetailerId":1,"Week":4,"Quantity":208},{"ProductId":18,"RetailerId":1,"Week":5,"Quantity":198},{"ProductId":18,"RetailerId":1,"Week":6,"Quantity":200},{"ProductId":18,"RetailerId":1,"Week":7,"Quantity":207},{"ProductId":18,"RetailerId":1,"Week":8,"Quantity":233},{"ProductId":18,"RetailerId":1,"Week":9,"Quantity":208},{"ProductId":18,"RetailerId":1,"Week":10,"Quantity":193},{"ProductId":18,"RetailerId":1,"Week":11,"Quantity":226},{"ProductId":18,"RetailerId":1,"Week":12,"Quantity":254},{"ProductId":18,"RetailerId":1,"Week":13,"Quantity":203},{"ProductId":18,"RetailerId":2,"Week":1,"Quantity":171},{"ProductId":18,"RetailerId":2,"Week":2,"Quantity":181},{"ProductId":18,"RetailerId":2,"Week":3,"Quantity":180},{"ProductId":18,"RetailerId":2,"Week":4,"Quantity":159},{"ProductId":18,"RetailerId":2,"Week":5,"Quantity":179},{"ProductId":18,"RetailerId":2,"Week":6,"Quantity":199},{"ProductId":18,"RetailerId":2,"Week":7,"Quantity":168},{"ProductId":18,"RetailerId":2,"Week":8,"Quantity":195},{"ProductId":18,"RetailerId":2,"Week":9,"Quantity":183},{"ProductId":18,"RetailerId":2,"Week":10,"Quantity":149},{"ProductId":18,"RetailerId":2,"Week":11,"Quantity":179},{"ProductId":18,"RetailerId":2,"Week":12,"Quantity":152},{"ProductId":18,"RetailerId":2,"Week":13,"Quantity":176},{"ProductId":18,"RetailerId":3,"Week":1,"Quantity":102},{"ProductId":18,"RetailerId":3,"Week":2,"Quantity":91},{"ProductId":18,"RetailerId":3,"Week":3,"Quantity":99},{"ProductId":18,"RetailerId":3,"Week":4,"Quantity":103},{"ProductId":18,"RetailerId":3,"Week":5,"Quantity":97},{"ProductId":18,"RetailerId":3,"Week":6,"Quantity":99},{"ProductId":18,"RetailerId":3,"Week":7,"Quantity":91},{"ProductId":18,"RetailerId":3,"Week":8,"Quantity":110},{"ProductId":18,"RetailerId":3,"Week":9,"Quantity":100},{"ProductId":18,"RetailerId":3,"Week":10,"Quantity":106},{"ProductId":18,"RetailerId":3,"Week":11,"Quantity":98},{"ProductId":18,"RetailerId":3,"Week":12,"Quantity":103},{"ProductId":18,"RetailerId":3,"Week":13,"Quantity":111},{"ProductId":18,"RetailerId":4,"Week":1,"Quantity":265},{"ProductId":18,"RetailerId":4,"Week":2,"Quantity":245},{"ProductId":18,"RetailerId":4,"Week":3,"Quantity":228},{"ProductId":18,"RetailerId":4,"Week":4,"Quantity":271},{"ProductId":18,"RetailerId":4,"Week":5,"Quantity":245},{"ProductId":18,"RetailerId":4,"Week":6,"Quantity":228},{"ProductId":18,"RetailerId":4,"Week":7,"Quantity":254},{"ProductId":18,"RetailerId":4,"Week":8,"Quantity":241},{"ProductId":18,"RetailerId":4,"Week":9,"Quantity":264},{"ProductId":18,"RetailerId":4,"Week":10,"Quantity":234},{"ProductId":18,"RetailerId":4,"Week":11,"Quantity":243},{"ProductId":18,"RetailerId":4,"Week":12,"Quantity":279},{"ProductId":18,"RetailerId":4,"Week":13,"Quantity":251},{"ProductId":18,"RetailerId":5,"Week":1,"Quantity":166},{"ProductId":18,"RetailerId":5,"Week":2,"Quantity":164},{"ProductId":18,"RetailerId":5,"Week":3,"Quantity":172},{"ProductId":18,"RetailerId":5,"Week":4,"Quantity":157},{"ProductId":18,"RetailerId":5,"Week":5,"Quantity":182},{"ProductId":18,"RetailerId":5,"Week":6,"Quantity":154},{"ProductId":18,"RetailerId":5,"Week":7,"Quantity":188},{"ProductId":18,"RetailerId":5,"Week":8,"Quantity":144},{"ProductId":18,"RetailerId":5,"Week":9,"Quantity":148},{"ProductId":18,"RetailerId":5,"Week":10,"Quantity":142},{"ProductId":18,"RetailerId":5,"Week":11,"Quantity":182},{"ProductId":18,"RetailerId":5,"Week":12,"Quantity":174},{"ProductId":18,"RetailerId":5,"Week":13,"Quantity":181},{"ProductId":19,"RetailerId":1,"Week":1,"Quantity":116},{"ProductId":19,"RetailerId":1,"Week":2,"Quantity":117},{"ProductId":19,"RetailerId":1,"Week":3,"Quantity":127},{"ProductId":19,"RetailerId":1,"Week":4,"Quantity":114},{"ProductId":19,"RetailerId":1,"Week":5,"Quantity":107},{"ProductId":19,"RetailerId":1,"Week":6,"Quantity":108},{"ProductId":19,"RetailerId":1,"Week":7,"Quantity":105},{"ProductId":19,"RetailerId":1,"Week":8,"Quantity":131},{"ProductId":19,"RetailerId":1,"Week":9,"Quantity":121},{"ProductId":19,"RetailerId":1,"Week":10,"Quantity":122},{"ProductId":19,"RetailerId":1,"Week":11,"Quantity":124},{"ProductId":19,"RetailerId":1,"Week":12,"Quantity":110},{"ProductId":19,"RetailerId":1,"Week":13,"Quantity":98},{"ProductId":19,"RetailerId":2,"Week":1,"Quantity":102},{"ProductId":19,"RetailerId":2,"Week":2,"Quantity":77},{"ProductId":19,"RetailerId":2,"Week":3,"Quantity":82},{"ProductId":19,"RetailerId":2,"Week":4,"Quantity":83},{"ProductId":19,"RetailerId":2,"Week":5,"Quantity":75},{"ProductId":19,"RetailerId":2,"Week":6,"Quantity":84},{"ProductId":19,"RetailerId":2,"Week":7,"Quantity":94},{"ProductId":19,"RetailerId":2,"Week":8,"Quantity":71},{"ProductId":19,"RetailerId":2,"Week":9,"Quantity":86},{"ProductId":19,"RetailerId":2,"Week":10,"Quantity":71},{"ProductId":19,"RetailerId":2,"Week":11,"Quantity":84},{"ProductId":19,"RetailerId":2,"Week":12,"Quantity":74},{"ProductId":19,"RetailerId":2,"Week":13,"Quantity":88},{"ProductId":19,"RetailerId":3,"Week":1,"Quantity":49},{"ProductId":19,"RetailerId":3,"Week":2,"Quantity":55},{"ProductId":19,"RetailerId":3,"Week":3,"Quantity":43},{"ProductId":19,"RetailerId":3,"Week":4,"Quantity":44},{"ProductId":19,"RetailerId":3,"Week":5,"Quantity":48},{"ProductId":19,"RetailerId":3,"Week":6,"Quantity":48},{"ProductId":19,"RetailerId":3,"Week":7,"Quantity":49},{"ProductId":19,"RetailerId":3,"Week":8,"Quantity":51},{"ProductId":19,"RetailerId":3,"Week":9,"Quantity":42},{"ProductId":19,"RetailerId":3,"Week":10,"Quantity":41},{"ProductId":19,"RetailerId":3,"Week":11,"Quantity":37},{"ProductId":19,"RetailerId":3,"Week":12,"Quantity":42},{"ProductId":19,"RetailerId":3,"Week":13,"Quantity":44},{"ProductId":19,"RetailerId":4,"Week":1,"Quantity":163},{"ProductId":19,"RetailerId":4,"Week":2,"Quantity":156},{"ProductId":19,"RetailerId":4,"Week":3,"Quantity":143},{"ProductId":19,"RetailerId":4,"Week":4,"Quantity":164},{"ProductId":19,"RetailerId":4,"Week":5,"Quantity":155},{"ProductId":19,"RetailerId":4,"Week":6,"Quantity":133},{"ProductId":19,"RetailerId":4,"Week":7,"Quantity":141},{"ProductId":19,"RetailerId":4,"Week":8,"Quantity":143},{"ProductId":19,"RetailerId":4,"Week":9,"Quantity":134},{"ProductId":19,"RetailerId":4,"Week":10,"Quantity":155},{"ProductId":19,"RetailerId":4,"Week":11,"Quantity":127},{"ProductId":19,"RetailerId":4,"Week":12,"Quantity":125},{"ProductId":19,"RetailerId":4,"Week":13,"Quantity":129},{"ProductId":19,"RetailerId":5,"Week":1,"Quantity":92},{"ProductId":19,"RetailerId":5,"Week":2,"Quantity":95},{"ProductId":19,"RetailerId":5,"Week":3,"Quantity":95},{"ProductId":19,"RetailerId":5,"Week":4,"Quantity":103},{"ProductId":19,"RetailerId":5,"Week":5,"Quantity":101},{"ProductId":19,"RetailerId":5,"Week":6,"Quantity":105},{"ProductId":19,"RetailerId":5,"Week":7,"Quantity":104},{"ProductId":19,"RetailerId":5,"Week":8,"Quantity":81},{"ProductId":19,"RetailerId":5,"Week":9,"Quantity":82},{"ProductId":19,"RetailerId":5,"Week":10,"Quantity":103},{"ProductId":19,"RetailerId":5,"Week":11,"Quantity":88},{"ProductId":19,"RetailerId":5,"Week":12,"Quantity":102},{"ProductId":19,"RetailerId":5,"Week":13,"Quantity":100},{"ProductId":20,"RetailerId":1,"Week":1,"Quantity":269},{"ProductId":20,"RetailerId":1,"Week":2,"Quantity":257},{"ProductId":20,"RetailerId":1,"Week":3,"Quantity":259},{"ProductId":20,"RetailerId":1,"Week":4,"Quantity":308},{"ProductId":20,"RetailerId":1,"Week":5,"Quantity":264},{"ProductId":20,"RetailerId":1,"Week":6,"Quantity":241},{"ProductId":20,"RetailerId":1,"Week":7,"Quantity":256},{"ProductId":20,"RetailerId":1,"Week":8,"Quantity":311},{"ProductId":20,"RetailerId":1,"Week":9,"Quantity":241},{"ProductId":20,"RetailerId":1,"Week":10,"Quantity":286},{"ProductId":20,"RetailerId":1,"Week":11,"Quantity":239},{"ProductId":20,"RetailerId":1,"Week":12,"Quantity":287},{"ProductId":20,"RetailerId":1,"Week":13,"Quantity":265},{"ProductId":20,"RetailerId":2,"Week":1,"Quantity":145},{"ProductId":20,"RetailerId":2,"Week":2,"Quantity":151},{"ProductId":20,"RetailerId":2,"Week":3,"Quantity":158},{"ProductId":20,"RetailerId":2,"Week":4,"Quantity":178},{"ProductId":20,"RetailerId":2,"Week":5,"Quantity":139},{"ProductId":20,"RetailerId":2,"Week":6,"Quantity":154},{"ProductId":20,"RetailerId":2,"Week":7,"Quantity":144},{"ProductId":20,"RetailerId":2,"Week":8,"Quantity":134},{"ProductId":20,"RetailerId":2,"Week":9,"Quantity":134},{"ProductId":20,"RetailerId":2,"Week":10,"Quantity":146},{"ProductId":20,"RetailerId":2,"Week":11,"Quantity":149},{"ProductId":20,"RetailerId":2,"Week":12,"Quantity":161},{"ProductId":20,"RetailerId":2,"Week":13,"Quantity":168},{"ProductId":20,"RetailerId":3,"Week":1,"Quantity":105},{"ProductId":20,"RetailerId":3,"Week":2,"Quantity":113},{"ProductId":20,"RetailerId":3,"Week":3,"Quantity":106},{"ProductId":20,"RetailerId":3,"Week":4,"Quantity":111},{"ProductId":20,"RetailerId":3,"Week":5,"Quantity":100},{"ProductId":20,"RetailerId":3,"Week":6,"Quantity":91},{"ProductId":20,"RetailerId":3,"Week":7,"Quantity":101},{"ProductId":20,"RetailerId":3,"Week":8,"Quantity":92},{"ProductId":20,"RetailerId":3,"Week":9,"Quantity":92},{"ProductId":20,"RetailerId":3,"Week":10,"Quantity":89},{"ProductId":20,"RetailerId":3,"Week":11,"Quantity":109},{"ProductId":20,"RetailerId":3,"Week":12,"Quantity":85},{"ProductId":20,"RetailerId":3,"Week":13,"Quantity":105},{"ProductId":20,"RetailerId":4,"Week":1,"Quantity":341},{"ProductId":20,"RetailerId":4,"Week":2,"Quantity":347},{"ProductId":20,"RetailerId":4,"Week":3,"Quantity":338},{"ProductId":20,"RetailerId":4,"Week":4,"Quantity":269},{"ProductId":20,"RetailerId":4,"Week":5,"Quantity":275},{"ProductId":20,"RetailerId":4,"Week":6,"Quantity":259},{"ProductId":20,"RetailerId":4,"Week":7,"Quantity":255},{"ProductId":20,"RetailerId":4,"Week":8,"Quantity":297},{"ProductId":20,"RetailerId":4,"Week":9,"Quantity":295},{"ProductId":20,"RetailerId":4,"Week":10,"Quantity":292},{"ProductId":20,"RetailerId":4,"Week":11,"Quantity":305},{"ProductId":20,"RetailerId":4,"Week":12,"Quantity":298},{"ProductId":20,"RetailerId":4,"Week":13,"Quantity":304},{"ProductId":20,"RetailerId":5,"Week":1,"Quantity":198},{"ProductId":20,"RetailerId":5,"Week":2,"Quantity":189},{"ProductId":20,"RetailerId":5,"Week":3,"Quantity":178},{"ProductId":20,"RetailerId":5,"Week":4,"Quantity":173},{"ProductId":20,"RetailerId":5,"Week":5,"Quantity":183},{"ProductId":20,"RetailerId":5,"Week":6,"Quantity":163},{"ProductId":20,"RetailerId":5,"Week":7,"Quantity":184},{"ProductId":20,"RetailerId":5,"Week":8,"Quantity":156},{"ProductId":20,"RetailerId":5,"Week":9,"Quantity":149},{"ProductId":20,"RetailerId":5,"Week":10,"Quantity":178},{"ProductId":20,"RetailerId":5,"Week":11,"Quantity":158},{"ProductId":20,"RetailerId":5,"Week":12,"Quantity":170},{"ProductId":20,"RetailerId":5,"Week":13,"Quantity":163},{"ProductId":21,"RetailerId":1,"Week":1,"Quantity":295},{"ProductId":21,"RetailerId":1,"Week":2,"Quantity":295},{"ProductId":21,"RetailerId":1,"Week":3,"Quantity":328},{"ProductId":21,"RetailerId":1,"Week":4,"Quantity":282},{"ProductId":21,"RetailerId":1,"Week":5,"Quantity":312},{"ProductId":21,"RetailerId":1,"Week":6,"Quantity":261},{"ProductId":21,"RetailerId":1,"Week":7,"Quantity":262},{"ProductId":21,"RetailerId":1,"Week":8,"Quantity":266},{"ProductId":21,"RetailerId":1,"Week":9,"Quantity":305},{"ProductId":21,"RetailerId":1,"Week":10,"Quantity":300},{"ProductId":21,"RetailerId":1,"Week":11,"Quantity":269},{"ProductId":21,"RetailerId":1,"Week":12,"Quantity":288},{"ProductId":21,"RetailerId":1,"Week":13,"Quantity":271},{"ProductId":21,"RetailerId":2,"Week":1,"Quantity":139},{"ProductId":21,"RetailerId":2,"Week":2,"Quantity":165},{"ProductId":21,"RetailerId":2,"Week":3,"Quantity":168},{"ProductId":21,"RetailerId":2,"Week":4,"Quantity":167},{"ProductId":21,"RetailerId":2,"Week":5,"Quantity":154},{"ProductId":21,"RetailerId":2,"Week":6,"Quantity":137},{"ProductId":21,"RetailerId":2,"Week":7,"Quantity":151},{"ProductId":21,"RetailerId":2,"Week":8,"Quantity":141},{"ProductId":21,"RetailerId":2,"Week":9,"Quantity":158},{"ProductId":21,"RetailerId":2,"Week":10,"Quantity":139},{"ProductId":21,"RetailerId":2,"Week":11,"Quantity":174},{"ProductId":21,"RetailerId":2,"Week":12,"Quantity":146},{"ProductId":21,"RetailerId":2,"Week":13,"Quantity":157},{"ProductId":21,"RetailerId":3,"Week":1,"Quantity":93},{"ProductId":21,"RetailerId":3,"Week":2,"Quantity":98},{"ProductId":21,"RetailerId":3,"Week":3,"Quantity":100},{"ProductId":21,"RetailerId":3,"Week":4,"Quantity":97},{"ProductId":21,"RetailerId":3,"Week":5,"Quantity":87},{"ProductId":21,"RetailerId":3,"Week":6,"Quantity":101},{"ProductId":21,"RetailerId":3,"Week":7,"Quantity":91},{"ProductId":21,"RetailerId":3,"Week":8,"Quantity":103},{"ProductId":21,"RetailerId":3,"Week":9,"Quantity":88},{"ProductId":21,"RetailerId":3,"Week":10,"Quantity":85},{"ProductId":21,"RetailerId":3,"Week":11,"Quantity":95},{"ProductId":21,"RetailerId":3,"Week":12,"Quantity":87},{"ProductId":21,"RetailerId":3,"Week":13,"Quantity":104},{"ProductId":21,"RetailerId":4,"Week":1,"Quantity":400},{"ProductId":21,"RetailerId":4,"Week":2,"Quantity":376},{"ProductId":21,"RetailerId":4,"Week":3,"Quantity":326},{"ProductId":21,"RetailerId":4,"Week":4,"Quantity":325},{"ProductId":21,"RetailerId":4,"Week":5,"Quantity":371},{"ProductId":21,"RetailerId":4,"Week":6,"Quantity":382},{"ProductId":21,"RetailerId":4,"Week":7,"Quantity":407},{"ProductId":21,"RetailerId":4,"Week":8,"Quantity":408},{"ProductId":21,"RetailerId":4,"Week":9,"Quantity":373},{"ProductId":21,"RetailerId":4,"Week":10,"Quantity":400},{"ProductId":21,"RetailerId":4,"Week":11,"Quantity":390},{"ProductId":21,"RetailerId":4,"Week":12,"Quantity":392},{"ProductId":21,"RetailerId":4,"Week":13,"Quantity":389},{"ProductId":21,"RetailerId":5,"Week":1,"Quantity":151},{"ProductId":21,"RetailerId":5,"Week":2,"Quantity":184},{"ProductId":21,"RetailerId":5,"Week":3,"Quantity":162},{"ProductId":21,"RetailerId":5,"Week":4,"Quantity":187},{"ProductId":21,"RetailerId":5,"Week":5,"Quantity":147},{"ProductId":21,"RetailerId":5,"Week":6,"Quantity":143},{"ProductId":21,"RetailerId":5,"Week":7,"Quantity":145},{"ProductId":21,"RetailerId":5,"Week":8,"Quantity":159},{"ProductId":21,"RetailerId":5,"Week":9,"Quantity":182},{"ProductId":21,"RetailerId":5,"Week":10,"Quantity":156},{"ProductId":21,"RetailerId":5,"Week":11,"Quantity":182},{"ProductId":21,"RetailerId":5,"Week":12,"Quantity":190},{"ProductId":21,"RetailerId":5,"Week":13,"Quantity":181},{"ProductId":22,"RetailerId":1,"Week":1,"Quantity":375},{"ProductId":22,"RetailerId":1,"Week":2,"Quantity":392},{"ProductId":22,"RetailerId":1,"Week":3,"Quantity":425},{"ProductId":22,"RetailerId":1,"Week":4,"Quantity":325},{"ProductId":22,"RetailerId":1,"Week":5,"Quantity":378},{"ProductId":22,"RetailerId":1,"Week":6,"Quantity":344},{"ProductId":22,"RetailerId":1,"Week":7,"Quantity":415},{"ProductId":22,"RetailerId":1,"Week":8,"Quantity":334},{"ProductId":22,"RetailerId":1,"Week":9,"Quantity":369},{"ProductId":22,"RetailerId":1,"Week":10,"Quantity":378},{"ProductId":22,"RetailerId":1,"Week":11,"Quantity":324},{"ProductId":22,"RetailerId":1,"Week":12,"Quantity":381},{"ProductId":22,"RetailerId":1,"Week":13,"Quantity":309},{"ProductId":22,"RetailerId":2,"Week":1,"Quantity":228},{"ProductId":22,"RetailerId":2,"Week":2,"Quantity":209},{"ProductId":22,"RetailerId":2,"Week":3,"Quantity":254},{"ProductId":22,"RetailerId":2,"Week":4,"Quantity":217},{"ProductId":22,"RetailerId":2,"Week":5,"Quantity":259},{"ProductId":22,"RetailerId":2,"Week":6,"Quantity":232},{"ProductId":22,"RetailerId":2,"Week":7,"Quantity":220},{"ProductId":22,"RetailerId":2,"Week":8,"Quantity":249},{"ProductId":22,"RetailerId":2,"Week":9,"Quantity":234},{"ProductId":22,"RetailerId":2,"Week":10,"Quantity":256},{"ProductId":22,"RetailerId":2,"Week":11,"Quantity":193},{"ProductId":22,"RetailerId":2,"Week":12,"Quantity":244},{"ProductId":22,"RetailerId":2,"Week":13,"Quantity":242},{"ProductId":22,"RetailerId":3,"Week":1,"Quantity":134},{"ProductId":22,"RetailerId":3,"Week":2,"Quantity":140},{"ProductId":22,"RetailerId":3,"Week":3,"Quantity":141},{"ProductId":22,"RetailerId":3,"Week":4,"Quantity":120},{"ProductId":22,"RetailerId":3,"Week":5,"Quantity":155},{"ProductId":22,"RetailerId":3,"Week":6,"Quantity":153},{"ProductId":22,"RetailerId":3,"Week":7,"Quantity":124},{"ProductId":22,"RetailerId":3,"Week":8,"Quantity":122},{"ProductId":22,"RetailerId":3,"Week":9,"Quantity":141},{"ProductId":22,"RetailerId":3,"Week":10,"Quantity":143},{"ProductId":22,"RetailerId":3,"Week":11,"Quantity":114},{"ProductId":22,"RetailerId":3,"Week":12,"Quantity":118},{"ProductId":22,"RetailerId":3,"Week":13,"Quantity":127},{"ProductId":22,"RetailerId":4,"Week":1,"Quantity":369},{"ProductId":22,"RetailerId":4,"Week":2,"Quantity":453},{"ProductId":22,"RetailerId":4,"Week":3,"Quantity":433},{"ProductId":22,"RetailerId":4,"Week":4,"Quantity":400},{"ProductId":22,"RetailerId":4,"Week":5,"Quantity":424},{"ProductId":22,"RetailerId":4,"Week":6,"Quantity":409},{"ProductId":22,"RetailerId":4,"Week":7,"Quantity":437},{"ProductId":22,"RetailerId":4,"Week":8,"Quantity":406},{"ProductId":22,"RetailerId":4,"Week":9,"Quantity":362},{"ProductId":22,"RetailerId":4,"Week":10,"Quantity":393},{"ProductId":22,"RetailerId":4,"Week":11,"Quantity":462},{"ProductId":22,"RetailerId":4,"Week":12,"Quantity":420},{"ProductId":22,"RetailerId":4,"Week":13,"Quantity":385},{"ProductId":22,"RetailerId":5,"Week":1,"Quantity":240},{"ProductId":22,"RetailerId":5,"Week":2,"Quantity":214},{"ProductId":22,"RetailerId":5,"Week":3,"Quantity":194},{"ProductId":22,"RetailerId":5,"Week":4,"Quantity":241},{"ProductId":22,"RetailerId":5,"Week":5,"Quantity":234},{"ProductId":22,"RetailerId":5,"Week":6,"Quantity":256},{"ProductId":22,"RetailerId":5,"Week":7,"Quantity":244},{"ProductId":22,"RetailerId":5,"Week":8,"Quantity":251},{"ProductId":22,"RetailerId":5,"Week":9,"Quantity":223},{"ProductId":22,"RetailerId":5,"Week":10,"Quantity":197},{"ProductId":22,"RetailerId":5,"Week":11,"Quantity":242},{"ProductId":22,"RetailerId":5,"Week":12,"Quantity":217},{"ProductId":22,"RetailerId":5,"Week":13,"Quantity":224},{"ProductId":23,"RetailerId":1,"Week":1,"Quantity":144},{"ProductId":23,"RetailerId":1,"Week":2,"Quantity":117},{"ProductId":23,"RetailerId":1,"Week":3,"Quantity":112},{"ProductId":23,"RetailerId":1,"Week":4,"Quantity":129},{"ProductId":23,"RetailerId":1,"Week":5,"Quantity":126},{"ProductId":23,"RetailerId":1,"Week":6,"Quantity":140},{"ProductId":23,"RetailerId":1,"Week":7,"Quantity":109},{"ProductId":23,"RetailerId":1,"Week":8,"Quantity":116},{"ProductId":23,"RetailerId":1,"Week":9,"Quantity":140},{"ProductId":23,"RetailerId":1,"Week":10,"Quantity":123},{"ProductId":23,"RetailerId":1,"Week":11,"Quantity":139},{"ProductId":23,"RetailerId":1,"Week":12,"Quantity":130},{"ProductId":23,"RetailerId":1,"Week":13,"Quantity":146},{"ProductId":23,"RetailerId":2,"Week":1,"Quantity":73},{"ProductId":23,"RetailerId":2,"Week":2,"Quantity":82},{"ProductId":23,"RetailerId":2,"Week":3,"Quantity":78},{"ProductId":23,"RetailerId":2,"Week":4,"Quantity":80},{"ProductId":23,"RetailerId":2,"Week":5,"Quantity":90},{"ProductId":23,"RetailerId":2,"Week":6,"Quantity":79},{"ProductId":23,"RetailerId":2,"Week":7,"Quantity":89},{"ProductId":23,"RetailerId":2,"Week":8,"Quantity":81},{"ProductId":23,"RetailerId":2,"Week":9,"Quantity":73},{"ProductId":23,"RetailerId":2,"Week":10,"Quantity":84},{"ProductId":23,"RetailerId":2,"Week":11,"Quantity":69},{"ProductId":23,"RetailerId":2,"Week":12,"Quantity":85},{"ProductId":23,"RetailerId":2,"Week":13,"Quantity":69},{"ProductId":23,"RetailerId":3,"Week":1,"Quantity":52},{"ProductId":23,"RetailerId":3,"Week":2,"Quantity":50},{"ProductId":23,"RetailerId":3,"Week":3,"Quantity":45},{"ProductId":23,"RetailerId":3,"Week":4,"Quantity":49},{"ProductId":23,"RetailerId":3,"Week":5,"Quantity":42},{"ProductId":23,"RetailerId":3,"Week":6,"Quantity":53},{"ProductId":23,"RetailerId":3,"Week":7,"Quantity":53},{"ProductId":23,"RetailerId":3,"Week":8,"Quantity":47},{"ProductId":23,"RetailerId":3,"Week":9,"Quantity":52},{"ProductId":23,"RetailerId":3,"Week":10,"Quantity":57},{"ProductId":23,"RetailerId":3,"Week":11,"Quantity":46},{"ProductId":23,"RetailerId":3,"Week":12,"Quantity":50},{"ProductId":23,"RetailerId":3,"Week":13,"Quantity":48},{"ProductId":23,"RetailerId":4,"Week":1,"Quantity":180},{"ProductId":23,"RetailerId":4,"Week":2,"Quantity":171},{"ProductId":23,"RetailerId":4,"Week":3,"Quantity":148},{"ProductId":23,"RetailerId":4,"Week":4,"Quantity":145},{"ProductId":23,"RetailerId":4,"Week":5,"Quantity":145},{"ProductId":23,"RetailerId":4,"Week":6,"Quantity":187},{"ProductId":23,"RetailerId":4,"Week":7,"Quantity":141},{"ProductId":23,"RetailerId":4,"Week":8,"Quantity":146},{"ProductId":23,"RetailerId":4,"Week":9,"Quantity":149},{"ProductId":23,"RetailerId":4,"Week":10,"Quantity":142},{"ProductId":23,"RetailerId":4,"Week":11,"Quantity":167},{"ProductId":23,"RetailerId":4,"Week":12,"Quantity":174},{"ProductId":23,"RetailerId":4,"Week":13,"Quantity":154},{"ProductId":23,"RetailerId":5,"Week":1,"Quantity":84},{"ProductId":23,"RetailerId":5,"Week":2,"Quantity":92},{"ProductId":23,"RetailerId":5,"Week":3,"Quantity":87},{"ProductId":23,"RetailerId":5,"Week":4,"Quantity":97},{"ProductId":23,"RetailerId":5,"Week":5,"Quantity":75},{"ProductId":23,"RetailerId":5,"Week":6,"Quantity":91},{"ProductId":23,"RetailerId":5,"Week":7,"Quantity":82},{"ProductId":23,"RetailerId":5,"Week":8,"Quantity":79},{"ProductId":23,"RetailerId":5,"Week":9,"Quantity":84},{"ProductId":23,"RetailerId":5,"Week":10,"Quantity":82},{"ProductId":23,"RetailerId":5,"Week":11,"Quantity":82},{"ProductId":23,"RetailerId":5,"Week":12,"Quantity":96},{"ProductId":23,"RetailerId":5,"Week":13,"Quantity":95},{"ProductId":24,"RetailerId":1,"Week":1,"Quantity":87},{"ProductId":24,"RetailerId":1,"Week":2,"Quantity":116},{"ProductId":24,"RetailerId":1,"Week":3,"Quantity":115},{"ProductId":24,"RetailerId":1,"Week":4,"Quantity":90},{"ProductId":24,"RetailerId":1,"Week":5,"Quantity":92},{"ProductId":24,"RetailerId":1,"Week":6,"Quantity":102},{"ProductId":24,"RetailerId":1,"Week":7,"Quantity":108},{"ProductId":24,"RetailerId":1,"Week":8,"Quantity":108},{"ProductId":24,"RetailerId":1,"Week":9,"Quantity":95},{"ProductId":24,"RetailerId":1,"Week":10,"Quantity":91},{"ProductId":24,"RetailerId":1,"Week":11,"Quantity":97},{"ProductId":24,"RetailerId":1,"Week":12,"Quantity":111},{"ProductId":24,"RetailerId":1,"Week":13,"Quantity":118},{"ProductId":24,"RetailerId":2,"Week":1,"Quantity":79},{"ProductId":24,"RetailerId":2,"Week":2,"Quantity":75},{"ProductId":24,"RetailerId":2,"Week":3,"Quantity":66},{"ProductId":24,"RetailerId":2,"Week":4,"Quantity":70},{"ProductId":24,"RetailerId":2,"Week":5,"Quantity":77},{"ProductId":24,"RetailerId":2,"Week":6,"Quantity":75},{"ProductId":24,"RetailerId":2,"Week":7,"Quantity":64},{"ProductId":24,"RetailerId":2,"Week":8,"Quantity":76},{"ProductId":24,"RetailerId":2,"Week":9,"Quantity":69},{"ProductId":24,"RetailerId":2,"Week":10,"Quantity":86},{"ProductId":24,"RetailerId":2,"Week":11,"Quantity":78},{"ProductId":24,"RetailerId":2,"Week":12,"Quantity":74},{"ProductId":24,"RetailerId":2,"Week":13,"Quantity":83},{"ProductId":24,"RetailerId":3,"Week":1,"Quantity":43},{"ProductId":24,"RetailerId":3,"Week":2,"Quantity":48},{"ProductId":24,"RetailerId":3,"Week":3,"Quantity":41},{"ProductId":24,"RetailerId":3,"Week":4,"Quantity":44},{"ProductId":24,"RetailerId":3,"Week":5,"Quantity":44},{"ProductId":24,"RetailerId":3,"Week":6,"Quantity":48},{"ProductId":24,"RetailerId":3,"Week":7,"Quantity":41},{"ProductId":24,"RetailerId":3,"Week":8,"Quantity":45},{"ProductId":24,"RetailerId":3,"Week":9,"Quantity":46},{"ProductId":24,"RetailerId":3,"Week":10,"Quantity":48},{"ProductId":24,"RetailerId":3,"Week":11,"Quantity":54},{"ProductId":24,"RetailerId":3,"Week":12,"Quantity":53},{"ProductId":24,"RetailerId":3,"Week":13,"Quantity":46},{"ProductId":24,"RetailerId":4,"Week":1,"Quantity":146},{"ProductId":24,"RetailerId":4,"Week":2,"Quantity":142},{"ProductId":24,"RetailerId":4,"Week":3,"Quantity":130},{"ProductId":24,"RetailerId":4,"Week":4,"Quantity":146},{"ProductId":24,"RetailerId":4,"Week":5,"Quantity":173},{"ProductId":24,"RetailerId":4,"Week":6,"Quantity":150},{"ProductId":24,"RetailerId":4,"Week":7,"Quantity":174},{"ProductId":24,"RetailerId":4,"Week":8,"Quantity":142},{"ProductId":24,"RetailerId":4,"Week":9,"Quantity":134},{"ProductId":24,"RetailerId":4,"Week":10,"Quantity":153},{"ProductId":24,"RetailerId":4,"Week":11,"Quantity":177},{"ProductId":24,"RetailerId":4,"Week":12,"Quantity":178},{"ProductId":24,"RetailerId":4,"Week":13,"Quantity":177},{"ProductId":24,"RetailerId":5,"Week":1,"Quantity":84},{"ProductId":24,"RetailerId":5,"Week":2,"Quantity":73},{"ProductId":24,"RetailerId":5,"Week":3,"Quantity":74},{"ProductId":24,"RetailerId":5,"Week":4,"Quantity":80},{"ProductId":24,"RetailerId":5,"Week":5,"Quantity":74},{"ProductId":24,"RetailerId":5,"Week":6,"Quantity":89},{"ProductId":24,"RetailerId":5,"Week":7,"Quantity":87},{"ProductId":24,"RetailerId":5,"Week":8,"Quantity":84},{"ProductId":24,"RetailerId":5,"Week":9,"Quantity":94},{"ProductId":24,"RetailerId":5,"Week":10,"Quantity":82},{"ProductId":24,"RetailerId":5,"Week":11,"Quantity":93},{"ProductId":24,"RetailerId":5,"Week":12,"Quantity":86},{"ProductId":24,"RetailerId":5,"Week":13,"Quantity":77},{"ProductId":25,"RetailerId":1,"Week":1,"Quantity":473},{"ProductId":25,"RetailerId":1,"Week":2,"Quantity":455},{"ProductId":25,"RetailerId":1,"Week":3,"Quantity":431},{"ProductId":25,"RetailerId":1,"Week":4,"Quantity":412},{"ProductId":25,"RetailerId":1,"Week":5,"Quantity":356},{"ProductId":25,"RetailerId":1,"Week":6,"Quantity":329},{"ProductId":25,"RetailerId":1,"Week":7,"Quantity":323},{"ProductId":25,"RetailerId":1,"Week":8,"Quantity":338},{"ProductId":25,"RetailerId":1,"Week":9,"Quantity":364},{"ProductId":25,"RetailerId":1,"Week":10,"Quantity":299},{"ProductId":25,"RetailerId":1,"Week":11,"Quantity":308},{"ProductId":25,"RetailerId":1,"Week":12,"Quantity":325},{"ProductId":25,"RetailerId":1,"Week":13,"Quantity":324},{"ProductId":25,"RetailerId":2,"Week":1,"Quantity":217},{"ProductId":25,"RetailerId":2,"Week":2,"Quantity":243},{"ProductId":25,"RetailerId":2,"Week":3,"Quantity":240},{"ProductId":25,"RetailerId":2,"Week":4,"Quantity":194},{"ProductId":25,"RetailerId":2,"Week":5,"Quantity":216},{"ProductId":25,"RetailerId":2,"Week":6,"Quantity":185},{"ProductId":25,"RetailerId":2,"Week":7,"Quantity":224},{"ProductId":25,"RetailerId":2,"Week":8,"Quantity":173},{"ProductId":25,"RetailerId":2,"Week":9,"Quantity":171},{"ProductId":25,"RetailerId":2,"Week":10,"Quantity":212},{"ProductId":25,"RetailerId":2,"Week":11,"Quantity":198},{"ProductId":25,"RetailerId":2,"Week":12,"Quantity":198},{"ProductId":25,"RetailerId":2,"Week":13,"Quantity":173},{"ProductId":25,"RetailerId":3,"Week":1,"Quantity":155},{"ProductId":25,"RetailerId":3,"Week":2,"Quantity":153},{"ProductId":25,"RetailerId":3,"Week":3,"Quantity":143},{"ProductId":25,"RetailerId":3,"Week":4,"Quantity":140},{"ProductId":25,"RetailerId":3,"Week":5,"Quantity":158},{"ProductId":25,"RetailerId":3,"Week":6,"Quantity":154},{"ProductId":25,"RetailerId":3,"Week":7,"Quantity":137},{"ProductId":25,"RetailerId":3,"Week":8,"Quantity":150},{"ProductId":25,"RetailerId":3,"Week":9,"Quantity":140},{"ProductId":25,"RetailerId":3,"Week":10,"Quantity":132},{"ProductId":25,"RetailerId":3,"Week":11,"Quantity":110},{"ProductId":25,"RetailerId":3,"Week":12,"Quantity":137},{"ProductId":25,"RetailerId":3,"Week":13,"Quantity":117},{"ProductId":25,"RetailerId":4,"Week":1,"Quantity":485},{"ProductId":25,"RetailerId":4,"Week":2,"Quantity":598},{"ProductId":25,"RetailerId":4,"Week":3,"Quantity":532},{"ProductId":25,"RetailerId":4,"Week":4,"Quantity":445},{"ProductId":25,"RetailerId":4,"Week":5,"Quantity":426},{"ProductId":25,"RetailerId":4,"Week":6,"Quantity":535},{"ProductId":25,"RetailerId":4,"Week":7,"Quantity":443},{"ProductId":25,"RetailerId":4,"Week":8,"Quantity":411},{"ProductId":25,"RetailerId":4,"Week":9,"Quantity":445},{"ProductId":25,"RetailerId":4,"Week":10,"Quantity":398},{"ProductId":25,"RetailerId":4,"Week":11,"Quantity":472},{"ProductId":25,"RetailerId":4,"Week":12,"Quantity":468},{"ProductId":25,"RetailerId":4,"Week":13,"Quantity":382},{"ProductId":25,"RetailerId":5,"Week":1,"Quantity":335},{"ProductId":25,"RetailerId":5,"Week":2,"Quantity":298},{"ProductId":25,"RetailerId":5,"Week":3,"Quantity":268},{"ProductId":25,"RetailerId":5,"Week":4,"Quantity":279},{"ProductId":25,"RetailerId":5,"Week":5,"Quantity":309},{"ProductId":25,"RetailerId":5,"Week":6,"Quantity":265},{"ProductId":25,"RetailerId":5,"Week":7,"Quantity":243},{"ProductId":25,"RetailerId":5,"Week":8,"Quantity":270},{"ProductId":25,"RetailerId":5,"Week":9,"Quantity":231},{"ProductId":25,"RetailerId":5,"Week":10,"Quantity":276},{"ProductId":25,"RetailerId":5,"Week":11,"Quantity":244},{"ProductId":25,"RetailerId":5,"Week":12,"Quantity":241},{"ProductId":25,"RetailerId":5,"Week":13,"Quantity":235},{"ProductId":26,"RetailerId":1,"Week":1,"Quantity":105},{"ProductId":26,"RetailerId":1,"Week":2,"Quantity":87},{"ProductId":26,"RetailerId":1,"Week":3,"Quantity":94},{"ProductId":26,"RetailerId":1,"Week":4,"Quantity":107},{"ProductId":26,"RetailerId":1,"Week":5,"Quantity":100},{"ProductId":26,"RetailerId":1,"Week":6,"Quantity":102},{"ProductId":26,"RetailerId":1,"Week":7,"Quantity":98},{"ProductId":26,"RetailerId":1,"Week":8,"Quantity":96},{"ProductId":26,"RetailerId":1,"Week":9,"Quantity":108},{"ProductId":26,"RetailerId":1,"Week":10,"Quantity":128},{"ProductId":26,"RetailerId":1,"Week":11,"Quantity":114},{"ProductId":26,"RetailerId":1,"Week":12,"Quantity":119},{"ProductId":26,"RetailerId":1,"Week":13,"Quantity":121},{"ProductId":26,"RetailerId":2,"Week":1,"Quantity":57},{"ProductId":26,"RetailerId":2,"Week":2,"Quantity":62},{"ProductId":26,"RetailerId":2,"Week":3,"Quantity":59},{"ProductId":26,"RetailerId":2,"Week":4,"Quantity":63},{"ProductId":26,"RetailerId":2,"Week":5,"Quantity":57},{"ProductId":26,"RetailerId":2,"Week":6,"Quantity":55},{"ProductId":26,"RetailerId":2,"Week":7,"Quantity":55},{"ProductId":26,"RetailerId":2,"Week":8,"Quantity":61},{"ProductId":26,"RetailerId":2,"Week":9,"Quantity":64},{"ProductId":26,"RetailerId":2,"Week":10,"Quantity":71},{"ProductId":26,"RetailerId":2,"Week":11,"Quantity":57},{"ProductId":26,"RetailerId":2,"Week":12,"Quantity":59},{"ProductId":26,"RetailerId":2,"Week":13,"Quantity":65},{"ProductId":26,"RetailerId":3,"Week":1,"Quantity":37},{"ProductId":26,"RetailerId":3,"Week":2,"Quantity":34},{"ProductId":26,"RetailerId":3,"Week":3,"Quantity":40},{"ProductId":26,"RetailerId":3,"Week":4,"Quantity":33},{"ProductId":26,"RetailerId":3,"Week":5,"Quantity":37},{"ProductId":26,"RetailerId":3,"Week":6,"Quantity":39},{"ProductId":26,"RetailerId":3,"Week":7,"Quantity":41},{"ProductId":26,"RetailerId":3,"Week":8,"Quantity":44},{"ProductId":26,"RetailerId":3,"Week":9,"Quantity":37},{"ProductId":26,"RetailerId":3,"Week":10,"Quantity":34},{"ProductId":26,"RetailerId":3,"Week":11,"Quantity":39},{"ProductId":26,"RetailerId":3,"Week":12,"Quantity":45},{"ProductId":26,"RetailerId":3,"Week":13,"Quantity":42},{"ProductId":26,"RetailerId":4,"Week":1,"Quantity":110},{"ProductId":26,"RetailerId":4,"Week":2,"Quantity":104},{"ProductId":26,"RetailerId":4,"Week":3,"Quantity":121},{"ProductId":26,"RetailerId":4,"Week":4,"Quantity":108},{"ProductId":26,"RetailerId":4,"Week":5,"Quantity":108},{"ProductId":26,"RetailerId":4,"Week":6,"Quantity":102},{"ProductId":26,"RetailerId":4,"Week":7,"Quantity":102},{"ProductId":26,"RetailerId":4,"Week":8,"Quantity":130},{"ProductId":26,"RetailerId":4,"Week":9,"Quantity":126},{"ProductId":26,"RetailerId":4,"Week":10,"Quantity":117},{"ProductId":26,"RetailerId":4,"Week":11,"Quantity":123},{"ProductId":26,"RetailerId":4,"Week":12,"Quantity":131},{"ProductId":26,"RetailerId":4,"Week":13,"Quantity":114},{"ProductId":26,"RetailerId":5,"Week":1,"Quantity":78},{"ProductId":26,"RetailerId":5,"Week":2,"Quantity":73},{"ProductId":26,"RetailerId":5,"Week":3,"Quantity":71},{"ProductId":26,"RetailerId":5,"Week":4,"Quantity":91},{"ProductId":26,"RetailerId":5,"Week":5,"Quantity":84},{"ProductId":26,"RetailerId":5,"Week":6,"Quantity":85},{"ProductId":26,"RetailerId":5,"Week":7,"Quantity":85},{"ProductId":26,"RetailerId":5,"Week":8,"Quantity":86},{"ProductId":26,"RetailerId":5,"Week":9,"Quantity":93},{"ProductId":26,"RetailerId":5,"Week":10,"Quantity":77},{"ProductId":26,"RetailerId":5,"Week":11,"Quantity":81},{"ProductId":26,"RetailerId":5,"Week":12,"Quantity":97},{"ProductId":26,"RetailerId":5,"Week":13,"Quantity":98},{"ProductId":27,"RetailerId":1,"Week":1,"Quantity":217},{"ProductId":27,"RetailerId":1,"Week":2,"Quantity":241},{"ProductId":27,"RetailerId":1,"Week":3,"Quantity":238},{"ProductId":27,"RetailerId":1,"Week":4,"Quantity":266},{"ProductId":27,"RetailerId":1,"Week":5,"Quantity":269},{"ProductId":27,"RetailerId":1,"Week":6,"Quantity":217},{"ProductId":27,"RetailerId":1,"Week":7,"Quantity":226},{"ProductId":27,"RetailerId":1,"Week":8,"Quantity":213},{"ProductId":27,"RetailerId":1,"Week":9,"Quantity":281},{"ProductId":27,"RetailerId":1,"Week":10,"Quantity":246},{"ProductId":27,"RetailerId":1,"Week":11,"Quantity":262},{"ProductId":27,"RetailerId":1,"Week":12,"Quantity":234},{"ProductId":27,"RetailerId":1,"Week":13,"Quantity":224},{"ProductId":27,"RetailerId":2,"Week":1,"Quantity":125},{"ProductId":27,"RetailerId":2,"Week":2,"Quantity":122},{"ProductId":27,"RetailerId":2,"Week":3,"Quantity":121},{"ProductId":27,"RetailerId":2,"Week":4,"Quantity":135},{"ProductId":27,"RetailerId":2,"Week":5,"Quantity":137},{"ProductId":27,"RetailerId":2,"Week":6,"Quantity":157},{"ProductId":27,"RetailerId":2,"Week":7,"Quantity":134},{"ProductId":27,"RetailerId":2,"Week":8,"Quantity":128},{"ProductId":27,"RetailerId":2,"Week":9,"Quantity":154},{"ProductId":27,"RetailerId":2,"Week":10,"Quantity":130},{"ProductId":27,"RetailerId":2,"Week":11,"Quantity":133},{"ProductId":27,"RetailerId":2,"Week":12,"Quantity":118},{"ProductId":27,"RetailerId":2,"Week":13,"Quantity":152},{"ProductId":27,"RetailerId":3,"Week":1,"Quantity":85},{"ProductId":27,"RetailerId":3,"Week":2,"Quantity":88},{"ProductId":27,"RetailerId":3,"Week":3,"Quantity":79},{"ProductId":27,"RetailerId":3,"Week":4,"Quantity":68},{"ProductId":27,"RetailerId":3,"Week":5,"Quantity":74},{"ProductId":27,"RetailerId":3,"Week":6,"Quantity":76},{"ProductId":27,"RetailerId":3,"Week":7,"Quantity":78},{"ProductId":27,"RetailerId":3,"Week":8,"Quantity":83},{"ProductId":27,"RetailerId":3,"Week":9,"Quantity":67},{"ProductId":27,"RetailerId":3,"Week":10,"Quantity":75},{"ProductId":27,"RetailerId":3,"Week":11,"Quantity":81},{"ProductId":27,"RetailerId":3,"Week":12,"Quantity":79},{"ProductId":27,"RetailerId":3,"Week":13,"Quantity":88},{"ProductId":27,"RetailerId":4,"Week":1,"Quantity":287},{"ProductId":27,"RetailerId":4,"Week":2,"Quantity":285},{"ProductId":27,"RetailerId":4,"Week":3,"Quantity":281},{"ProductId":27,"RetailerId":4,"Week":4,"Quantity":273},{"ProductId":27,"RetailerId":4,"Week":5,"Quantity":247},{"ProductId":27,"RetailerId":4,"Week":6,"Quantity":248},{"ProductId":27,"RetailerId":4,"Week":7,"Quantity":245},{"ProductId":27,"RetailerId":4,"Week":8,"Quantity":284},{"ProductId":27,"RetailerId":4,"Week":9,"Quantity":234},{"ProductId":27,"RetailerId":4,"Week":10,"Quantity":309},{"ProductId":27,"RetailerId":4,"Week":11,"Quantity":269},{"ProductId":27,"RetailerId":4,"Week":12,"Quantity":260},{"ProductId":27,"RetailerId":4,"Week":13,"Quantity":310},{"ProductId":27,"RetailerId":5,"Week":1,"Quantity":150},{"ProductId":27,"RetailerId":5,"Week":2,"Quantity":146},{"ProductId":27,"RetailerId":5,"Week":3,"Quantity":164},{"ProductId":27,"RetailerId":5,"Week":4,"Quantity":126},{"ProductId":27,"RetailerId":5,"Week":5,"Quantity":123},{"ProductId":27,"RetailerId":5,"Week":6,"Quantity":160},{"ProductId":27,"RetailerId":5,"Week":7,"Quantity":154},{"ProductId":27,"RetailerId":5,"Week":8,"Quantity":134},{"ProductId":27,"RetailerId":5,"Week":9,"Quantity":129},{"ProductId":27,"RetailerId":5,"Week":10,"Quantity":152},{"ProductId":27,"RetailerId":5,"Week":11,"Quantity":160},{"ProductId":27,"RetailerId":5,"Week":12,"Quantity":146},{"ProductId":27,"RetailerId":5,"Week":13,"Quantity":142},{"ProductId":28,"RetailerId":1,"Week":1,"Quantity":116},{"ProductId":28,"RetailerId":1,"Week":2,"Quantity":102},{"ProductId":28,"RetailerId":1,"Week":3,"Quantity":118},{"ProductId":28,"RetailerId":1,"Week":4,"Quantity":105},{"ProductId":28,"RetailerId":1,"Week":5,"Quantity":106},{"ProductId":28,"RetailerId":1,"Week":6,"Quantity":107},{"ProductId":28,"RetailerId":1,"Week":7,"Quantity":114},{"ProductId":28,"RetailerId":1,"Week":8,"Quantity":100},{"ProductId":28,"RetailerId":1,"Week":9,"Quantity":95},{"ProductId":28,"RetailerId":1,"Week":10,"Quantity":99},{"ProductId":28,"RetailerId":1,"Week":11,"Quantity":123},{"ProductId":28,"RetailerId":1,"Week":12,"Quantity":112},{"ProductId":28,"RetailerId":1,"Week":13,"Quantity":116},{"ProductId":28,"RetailerId":2,"Week":1,"Quantity":67},{"ProductId":28,"RetailerId":2,"Week":2,"Quantity":57},{"ProductId":28,"RetailerId":2,"Week":3,"Quantity":55},{"ProductId":28,"RetailerId":2,"Week":4,"Quantity":70},{"ProductId":28,"RetailerId":2,"Week":5,"Quantity":72},{"ProductId":28,"RetailerId":2,"Week":6,"Quantity":61},{"ProductId":28,"RetailerId":2,"Week":7,"Quantity":72},{"ProductId":28,"RetailerId":2,"Week":8,"Quantity":74},{"ProductId":28,"RetailerId":2,"Week":9,"Quantity":69},{"ProductId":28,"RetailerId":2,"Week":10,"Quantity":69},{"ProductId":28,"RetailerId":2,"Week":11,"Quantity":76},{"ProductId":28,"RetailerId":2,"Week":12,"Quantity":76},{"ProductId":28,"RetailerId":2,"Week":13,"Quantity":67},{"ProductId":28,"RetailerId":3,"Week":1,"Quantity":48},{"ProductId":28,"RetailerId":3,"Week":2,"Quantity":50},{"ProductId":28,"RetailerId":3,"Week":3,"Quantity":51},{"ProductId":28,"RetailerId":3,"Week":4,"Quantity":52},{"ProductId":28,"RetailerId":3,"Week":5,"Quantity":45},{"ProductId":28,"RetailerId":3,"Week":6,"Quantity":49},{"ProductId":28,"RetailerId":3,"Week":7,"Quantity":41},{"ProductId":28,"RetailerId":3,"Week":8,"Quantity":50},{"ProductId":28,"RetailerId":3,"Week":9,"Quantity":41},{"ProductId":28,"RetailerId":3,"Week":10,"Quantity":55},{"ProductId":28,"RetailerId":3,"Week":11,"Quantity":44},{"ProductId":28,"RetailerId":3,"Week":12,"Quantity":51},{"ProductId":28,"RetailerId":3,"Week":13,"Quantity":51},{"ProductId":28,"RetailerId":4,"Week":1,"Quantity":146},{"ProductId":28,"RetailerId":4,"Week":2,"Quantity":134},{"ProductId":28,"RetailerId":4,"Week":3,"Quantity":158},{"ProductId":28,"RetailerId":4,"Week":4,"Quantity":129},{"ProductId":28,"RetailerId":4,"Week":5,"Quantity":170},{"ProductId":28,"RetailerId":4,"Week":6,"Quantity":160},{"ProductId":28,"RetailerId":4,"Week":7,"Quantity":138},{"ProductId":28,"RetailerId":4,"Week":8,"Quantity":149},{"ProductId":28,"RetailerId":4,"Week":9,"Quantity":132},{"ProductId":28,"RetailerId":4,"Week":10,"Quantity":138},{"ProductId":28,"RetailerId":4,"Week":11,"Quantity":170},{"ProductId":28,"RetailerId":4,"Week":12,"Quantity":142},{"ProductId":28,"RetailerId":4,"Week":13,"Quantity":139},{"ProductId":28,"RetailerId":5,"Week":1,"Quantity":72},{"ProductId":28,"RetailerId":5,"Week":2,"Quantity":75},{"ProductId":28,"RetailerId":5,"Week":3,"Quantity":70},{"ProductId":28,"RetailerId":5,"Week":4,"Quantity":78},{"ProductId":28,"RetailerId":5,"Week":5,"Quantity":69},{"ProductId":28,"RetailerId":5,"Week":6,"Quantity":83},{"ProductId":28,"RetailerId":5,"Week":7,"Quantity":73},{"ProductId":28,"RetailerId":5,"Week":8,"Quantity":84},{"ProductId":28,"RetailerId":5,"Week":9,"Quantity":83},{"ProductId":28,"RetailerId":5,"Week":10,"Quantity":77},{"ProductId":28,"RetailerId":5,"Week":11,"Quantity":85},{"ProductId":28,"RetailerId":5,"Week":12,"Quantity":76},{"ProductId":28,"RetailerId":5,"Week":13,"Quantity":94},{"ProductId":29,"RetailerId":1,"Week":1,"Quantity":85},{"ProductId":29,"RetailerId":1,"Week":2,"Quantity":82},{"ProductId":29,"RetailerId":1,"Week":3,"Quantity":90},{"ProductId":29,"RetailerId":1,"Week":4,"Quantity":86},{"ProductId":29,"RetailerId":1,"Week":5,"Quantity":97},{"ProductId":29,"RetailerId":1,"Week":6,"Quantity":93},{"ProductId":29,"RetailerId":1,"Week":7,"Quantity":90},{"ProductId":29,"RetailerId":1,"Week":8,"Quantity":100},{"ProductId":29,"RetailerId":1,"Week":9,"Quantity":94},{"ProductId":29,"RetailerId":1,"Week":10,"Quantity":83},{"ProductId":29,"RetailerId":1,"Week":11,"Quantity":93},{"ProductId":29,"RetailerId":1,"Week":12,"Quantity":88},{"ProductId":29,"RetailerId":1,"Week":13,"Quantity":92},{"ProductId":29,"RetailerId":2,"Week":1,"Quantity":52},{"ProductId":29,"RetailerId":2,"Week":2,"Quantity":56},{"ProductId":29,"RetailerId":2,"Week":3,"Quantity":63},{"ProductId":29,"RetailerId":2,"Week":4,"Quantity":59},{"ProductId":29,"RetailerId":2,"Week":5,"Quantity":67},{"ProductId":29,"RetailerId":2,"Week":6,"Quantity":61},{"ProductId":29,"RetailerId":2,"Week":7,"Quantity":59},{"ProductId":29,"RetailerId":2,"Week":8,"Quantity":55},{"ProductId":29,"RetailerId":2,"Week":9,"Quantity":60},{"ProductId":29,"RetailerId":2,"Week":10,"Quantity":73},{"ProductId":29,"RetailerId":2,"Week":11,"Quantity":59},{"ProductId":29,"RetailerId":2,"Week":12,"Quantity":58},{"ProductId":29,"RetailerId":2,"Week":13,"Quantity":68},{"ProductId":29,"RetailerId":3,"Week":1,"Quantity":29},{"ProductId":29,"RetailerId":3,"Week":2,"Quantity":30},{"ProductId":29,"RetailerId":3,"Week":3,"Quantity":29},{"ProductId":29,"RetailerId":3,"Week":4,"Quantity":36},{"ProductId":29,"RetailerId":3,"Week":5,"Quantity":32},{"ProductId":29,"RetailerId":3,"Week":6,"Quantity":32},{"ProductId":29,"RetailerId":3,"Week":7,"Quantity":33},{"ProductId":29,"RetailerId":3,"Week":8,"Quantity":31},{"ProductId":29,"RetailerId":3,"Week":9,"Quantity":35},{"ProductId":29,"RetailerId":3,"Week":10,"Quantity":37},{"ProductId":29,"RetailerId":3,"Week":11,"Quantity":33},{"ProductId":29,"RetailerId":3,"Week":12,"Quantity":33},{"ProductId":29,"RetailerId":3,"Week":13,"Quantity":31},{"ProductId":29,"RetailerId":4,"Week":1,"Quantity":95},{"ProductId":29,"RetailerId":4,"Week":2,"Quantity":101},{"ProductId":29,"RetailerId":4,"Week":3,"Quantity":104},{"ProductId":29,"RetailerId":4,"Week":4,"Quantity":104},{"ProductId":29,"RetailerId":4,"Week":5,"Quantity":123},{"ProductId":29,"RetailerId":4,"Week":6,"Quantity":98},{"ProductId":29,"RetailerId":4,"Week":7,"Quantity":99},{"ProductId":29,"RetailerId":4,"Week":8,"Quantity":106},{"ProductId":29,"RetailerId":4,"Week":9,"Quantity":122},{"ProductId":29,"RetailerId":4,"Week":10,"Quantity":129},{"ProductId":29,"RetailerId":4,"Week":11,"Quantity":110},{"ProductId":29,"RetailerId":4,"Week":12,"Quantity":117},{"ProductId":29,"RetailerId":4,"Week":13,"Quantity":137},{"ProductId":29,"RetailerId":5,"Week":1,"Quantity":71},{"ProductId":29,"RetailerId":5,"Week":2,"Quantity":69},{"ProductId":29,"RetailerId":5,"Week":3,"Quantity":64},{"ProductId":29,"RetailerId":5,"Week":4,"Quantity":71},{"ProductId":29,"RetailerId":5,"Week":5,"Quantity":68},{"ProductId":29,"RetailerId":5,"Week":6,"Quantity":62},{"ProductId":29,"RetailerId":5,"Week":7,"Quantity":61},{"ProductId":29,"RetailerId":5,"Week":8,"Quantity":65},{"ProductId":29,"RetailerId":5,"Week":9,"Quantity":75},{"ProductId":29,"RetailerId":5,"Week":10,"Quantity":63},{"ProductId":29,"RetailerId":5,"Week":11,"Quantity":82},{"ProductId":29,"RetailerId":5,"Week":12,"Quantity":68},{"ProductId":29,"RetailerId":5,"Week":13,"Quantity":65},{"ProductId":30,"RetailerId":1,"Week":1,"Quantity":152},{"ProductId":30,"RetailerId":1,"Week":2,"Quantity":171},{"ProductId":30,"RetailerId":1,"Week":3,"Quantity":183},{"ProductId":30,"RetailerId":1,"Week":4,"Quantity":157},{"ProductId":30,"RetailerId":1,"Week":5,"Quantity":159},{"ProductId":30,"RetailerId":1,"Week":6,"Quantity":215},{"ProductId":30,"RetailerId":1,"Week":7,"Quantity":202},{"ProductId":30,"RetailerId":1,"Week":8,"Quantity":189},{"ProductId":30,"RetailerId":1,"Week":9,"Quantity":206},{"ProductId":30,"RetailerId":1,"Week":10,"Quantity":217},{"ProductId":30,"RetailerId":1,"Week":11,"Quantity":193},{"ProductId":30,"RetailerId":1,"Week":12,"Quantity":186},{"ProductId":30,"RetailerId":1,"Week":13,"Quantity":186},{"ProductId":30,"RetailerId":2,"Week":1,"Quantity":99},{"ProductId":30,"RetailerId":2,"Week":2,"Quantity":120},{"ProductId":30,"RetailerId":2,"Week":3,"Quantity":104},{"ProductId":30,"RetailerId":2,"Week":4,"Quantity":100},{"ProductId":30,"RetailerId":2,"Week":5,"Quantity":98},{"ProductId":30,"RetailerId":2,"Week":6,"Quantity":124},{"ProductId":30,"RetailerId":2,"Week":7,"Quantity":114},{"ProductId":30,"RetailerId":2,"Week":8,"Quantity":111},{"ProductId":30,"RetailerId":2,"Week":9,"Quantity":106},{"ProductId":30,"RetailerId":2,"Week":10,"Quantity":115},{"ProductId":30,"RetailerId":2,"Week":11,"Quantity":129},{"ProductId":30,"RetailerId":2,"Week":12,"Quantity":135},{"ProductId":30,"RetailerId":2,"Week":13,"Quantity":131},{"ProductId":30,"RetailerId":3,"Week":1,"Quantity":57},{"ProductId":30,"RetailerId":3,"Week":2,"Quantity":64},{"ProductId":30,"RetailerId":3,"Week":3,"Quantity":56},{"ProductId":30,"RetailerId":3,"Week":4,"Quantity":60},{"ProductId":30,"RetailerId":3,"Week":5,"Quantity":59},{"ProductId":30,"RetailerId":3,"Week":6,"Quantity":57},{"ProductId":30,"RetailerId":3,"Week":7,"Quantity":67},{"ProductId":30,"RetailerId":3,"Week":8,"Quantity":63},{"ProductId":30,"RetailerId":3,"Week":9,"Quantity":69},{"ProductId":30,"RetailerId":3,"Week":10,"Quantity":55},{"ProductId":30,"RetailerId":3,"Week":11,"Quantity":74},{"ProductId":30,"RetailerId":3,"Week":12,"Quantity":61},{"ProductId":30,"RetailerId":3,"Week":13,"Quantity":59},{"ProductId":30,"RetailerId":4,"Week":1,"Quantity":220},{"ProductId":30,"RetailerId":4,"Week":2,"Quantity":227},{"ProductId":30,"RetailerId":4,"Week":3,"Quantity":212},{"ProductId":30,"RetailerId":4,"Week":4,"Quantity":235},{"ProductId":30,"RetailerId":4,"Week":5,"Quantity":235},{"ProductId":30,"RetailerId":4,"Week":6,"Quantity":191},{"ProductId":30,"RetailerId":4,"Week":7,"Quantity":207},{"ProductId":30,"RetailerId":4,"Week":8,"Quantity":206},{"ProductId":30,"RetailerId":4,"Week":9,"Quantity":229},{"ProductId":30,"RetailerId":4,"Week":10,"Quantity":210},{"ProductId":30,"RetailerId":4,"Week":11,"Quantity":221},{"ProductId":30,"RetailerId":4,"Week":12,"Quantity":211},{"ProductId":30,"RetailerId":4,"Week":13,"Quantity":255},{"ProductId":30,"RetailerId":5,"Week":1,"Quantity":116},{"ProductId":30,"RetailerId":5,"Week":2,"Quantity":119},{"ProductId":30,"RetailerId":5,"Week":3,"Quantity":114},{"ProductId":30,"RetailerId":5,"Week":4,"Quantity":109},{"ProductId":30,"RetailerId":5,"Week":5,"Quantity":115},{"ProductId":30,"RetailerId":5,"Week":6,"Quantity":140},{"ProductId":30,"RetailerId":5,"Week":7,"Quantity":144},{"ProductId":30,"RetailerId":5,"Week":8,"Quantity":119},{"ProductId":30,"RetailerId":5,"Week":9,"Quantity":122},{"ProductId":30,"RetailerId":5,"Week":10,"Quantity":146},{"ProductId":30,"RetailerId":5,"Week":11,"Quantity":134},{"ProductId":30,"RetailerId":5,"Week":12,"Quantity":139},{"ProductId":30,"RetailerId":5,"Week":13,"Quantity":143}]},"Product":{"columns":["Id","SKU","Name","Category","ShelfLifeDays","StorageCost","ShortageCost"],"rows":[{"Id":1,"SKU":"SNK-001","Name":"Coconut Chips 100 g","Category":"Snacks","ShelfLifeDays":270,"StorageCost":0.019,"ShortageCost":2.98},{"Id":2,"SKU":"SNK-002","Name":"Mango Chips 80 g","Category":"Snacks","ShelfLifeDays":270,"StorageCost":0.021,"ShortageCost":4.17},{"Id":3,"SKU":"SNK-003","Name":"Rice Crackers 150 g","Category":"Snacks","ShelfLifeDays":270,"StorageCost":0.014,"ShortageCost":2.21},{"Id":4,"SKU":"SNK-004","Name":"Cashew Mix 200 g","Category":"Snacks","ShelfLifeDays":270,"StorageCost":0.041,"ShortageCost":6.96},{"Id":5,"SKU":"SNK-005","Name":"Banana Chips 120 g","Category":"Snacks","ShelfLifeDays":270,"StorageCost":0.013,"ShortageCost":2.41},{"Id":6,"SKU":"SNK-006","Name":"Seaweed Snack 40 g","Category":"Snacks","ShelfLifeDays":270,"StorageCost":0.016,"ShortageCost":2.48},{"Id":7,"SKU":"DRK-001","Name":"Coconut Water 500 ml","Category":"Drinks","ShelfLifeDays":240,"StorageCost":0.017,"ShortageCost":3.07},{"Id":8,"SKU":"DRK-002","Name":"Ginger Shot 60 ml","Category":"Drinks","ShelfLifeDays":240,"StorageCost":0.014,"ShortageCost":2.48},{"Id":9,"SKU":"DRK-003","Name":"Iced Green Tea 500 ml","Category":"Drinks","ShelfLifeDays":240,"StorageCost":0.011,"ShortageCost":2.12},{"Id":10,"SKU":"DRK-004","Name":"Oat Drink 1 l","Category":"Drinks","ShelfLifeDays":240,"StorageCost":0.015,"ShortageCost":2.75},{"Id":11,"SKU":"DRK-005","Name":"Lime Soda 330 ml","Category":"Drinks","ShelfLifeDays":240,"StorageCost":0.01,"ShortageCost":1.48},{"Id":12,"SKU":"DRK-006","Name":"Cold Brew Coffee 250 ml","Category":"Drinks","ShelfLifeDays":240,"StorageCost":0.018,"ShortageCost":3.09},{"Id":13,"SKU":"PAN-001","Name":"Jasmine Rice 1 kg","Category":"Pantry","ShelfLifeDays":540,"StorageCost":0.025,"ShortageCost":4.95},{"Id":14,"SKU":"PAN-002","Name":"Coconut Milk 400 ml","Category":"Pantry","ShelfLifeDays":540,"StorageCost":0.016,"ShortageCost":2.54},{"Id":15,"SKU":"PAN-003","Name":"Red Curry Paste 200 g","Category":"Pantry","ShelfLifeDays":540,"StorageCost":0.023,"ShortageCost":4.44},{"Id":16,"SKU":"PAN-004","Name":"Peanut Butter 350 g","Category":"Pantry","ShelfLifeDays":540,"StorageCost":0.028,"ShortageCost":5.18},{"Id":17,"SKU":"PAN-005","Name":"Olive Oil 500 ml","Category":"Pantry","ShelfLifeDays":540,"StorageCost":0.055,"ShortageCost":9.66},{"Id":18,"SKU":"PAN-006","Name":"Tomato Passata 700 g","Category":"Pantry","ShelfLifeDays":540,"StorageCost":0.013,"ShortageCost":2.07},{"Id":19,"SKU":"CAR-001","Name":"Shampoo 300 ml","Category":"Personal Care","ShelfLifeDays":900,"StorageCost":0.026,"ShortageCost":5.23},{"Id":20,"SKU":"CAR-002","Name":"Conditioner 300 ml","Category":"Personal Care","ShelfLifeDays":900,"StorageCost":0.028,"ShortageCost":5.51},{"Id":21,"SKU":"CAR-003","Name":"Body Lotion 250 ml","Category":"Personal Care","ShelfLifeDays":900,"StorageCost":0.031,"ShortageCost":5.11},{"Id":22,"SKU":"CAR-004","Name":"Hand Soap 300 ml","Category":"Personal Care","ShelfLifeDays":900,"StorageCost":0.017,"ShortageCost":3.29},{"Id":23,"SKU":"CAR-005","Name":"Toothpaste 75 ml","Category":"Personal Care","ShelfLifeDays":900,"StorageCost":0.015,"ShortageCost":2.89},{"Id":24,"SKU":"CAR-006","Name":"Deodorant 50 ml","Category":"Personal Care","ShelfLifeDays":900,"StorageCost":0.023,"ShortageCost":3.89},{"Id":25,"SKU":"HOM-001","Name":"Dish Soap 500 ml","Category":"Household","ShelfLifeDays":1080,"StorageCost":0.016,"ShortageCost":3.08},{"Id":26,"SKU":"HOM-002","Name":"Laundry Detergent 1 l","Category":"Household","ShelfLifeDays":1080,"StorageCost":0.046,"ShortageCost":8.29},{"Id":27,"SKU":"HOM-003","Name":"Surface Cleaner 750 ml","Category":"Household","ShelfLifeDays":1080,"StorageCost":0.02,"ShortageCost":3.44},{"Id":28,"SKU":"HOM-004","Name":"Cleaning Sponges 5-pack","Category":"Household","ShelfLifeDays":1080,"StorageCost":0.014,"ShortageCost":2.76},{"Id":29,"SKU":"HOM-005","Name":"Kitchen Roll 4-pack","Category":"Household","ShelfLifeDays":0,"StorageCost":0.025,"ShortageCost":4.56},{"Id":30,"SKU":"HOM-006","Name":"Waste Bags 30-pack","Category":"Household","ShelfLifeDays":1080,"StorageCost":0.019,"ShortageCost":2.9}]},"Purchase_Order":{"columns":["Id","OrderNumber","SupplierId","ProductId","WarehouseId","Quantity","OrderDate","DeliveryDate","Status"],"rows":[{"Id":1,"OrderNumber":"PO-0001","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":3000,"OrderDate":"2024-12-02","DeliveryDate":"2025-01-07","Status":"received"},{"Id":2,"OrderNumber":"PO-0002","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3200,"OrderDate":"2024-12-02","DeliveryDate":"2024-12-23","Status":"received"},{"Id":3,"OrderNumber":"PO-0003","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":4300,"OrderDate":"2024-12-09","DeliveryDate":"2025-01-20","Status":"received"},{"Id":4,"OrderNumber":"PO-0003","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":2200,"OrderDate":"2024-12-09","DeliveryDate":"2025-01-20","Status":"received"},{"Id":5,"OrderNumber":"PO-0004","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":3100,"OrderDate":"2024-12-09","DeliveryDate":"2025-01-22","Status":"received"},{"Id":6,"OrderNumber":"PO-0004","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3150,"OrderDate":"2024-12-09","DeliveryDate":"2025-01-20","Status":"received"},{"Id":7,"OrderNumber":"PO-0005","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":3900,"OrderDate":"2024-12-09","DeliveryDate":"2025-01-20","Status":"received"},{"Id":8,"OrderNumber":"PO-0006","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":2250,"OrderDate":"2024-12-16","DeliveryDate":"2024-12-30","Status":"received"},{"Id":9,"OrderNumber":"PO-0006","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":4250,"OrderDate":"2024-12-16","DeliveryDate":"2024-12-30","Status":"received"},{"Id":10,"OrderNumber":"PO-0006","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":2650,"OrderDate":"2024-12-16","DeliveryDate":"2024-12-30","Status":"received"},{"Id":11,"OrderNumber":"PO-0006","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":4450,"OrderDate":"2024-12-16","DeliveryDate":"2024-12-30","Status":"received"},{"Id":12,"OrderNumber":"PO-0006","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":2300,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-01","Status":"received"},{"Id":13,"OrderNumber":"PO-0007","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2250,"OrderDate":"2024-12-16","DeliveryDate":"2024-12-30","Status":"received"},{"Id":14,"OrderNumber":"PO-0007","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":5400,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-01","Status":"received"},{"Id":15,"OrderNumber":"PO-0007","SupplierId":2,"ProductId":24,"WarehouseId":2,"Quantity":1900,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-01","Status":"received"},{"Id":16,"OrderNumber":"PO-0007","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":1650,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-01","Status":"received"},{"Id":17,"OrderNumber":"PO-0008","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":3000,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-07","Status":"received"},{"Id":18,"OrderNumber":"PO-0008","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":6800,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-06","Status":"received"},{"Id":19,"OrderNumber":"PO-0008","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":4150,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-07","Status":"received"},{"Id":20,"OrderNumber":"PO-0009","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":2300,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-06","Status":"received"},{"Id":21,"OrderNumber":"PO-0009","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":5300,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-06","Status":"received"},{"Id":22,"OrderNumber":"PO-0009","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":3350,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-06","Status":"received"},{"Id":23,"OrderNumber":"PO-0009","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":1700,"OrderDate":"2024-12-16","DeliveryDate":"2025-01-06","Status":"received"},{"Id":24,"OrderNumber":"PO-0010","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":3500,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-28","Status":"received"},{"Id":25,"OrderNumber":"PO-0010","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":2500,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-28","Status":"received"},{"Id":26,"OrderNumber":"PO-0010","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":3500,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-27","Status":"received"},{"Id":27,"OrderNumber":"PO-0011","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":3500,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-31","Status":"received"},{"Id":28,"OrderNumber":"PO-0011","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":3000,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-28","Status":"received"},{"Id":29,"OrderNumber":"PO-0011","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":2500,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-27","Status":"received"},{"Id":30,"OrderNumber":"PO-0012","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":4000,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-15","Status":"received"},{"Id":31,"OrderNumber":"PO-0013","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2550,"OrderDate":"2024-12-23","DeliveryDate":"2025-01-13","Status":"received"},{"Id":32,"OrderNumber":"PO-0014","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":3150,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-11","Status":"received"},{"Id":33,"OrderNumber":"PO-0015","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":3000,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-10","Status":"received"},{"Id":34,"OrderNumber":"PO-0015","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":3450,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-10","Status":"received"},{"Id":35,"OrderNumber":"PO-0015","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2650,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-10","Status":"received"},{"Id":36,"OrderNumber":"PO-0016","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":4150,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-12","Status":"received"},{"Id":37,"OrderNumber":"PO-0016","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2150,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-10","Status":"received"},{"Id":38,"OrderNumber":"PO-0016","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":4400,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-12","Status":"received"},{"Id":39,"OrderNumber":"PO-0017","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":3000,"OrderDate":"2024-12-30","DeliveryDate":"2025-02-14","Status":"received"},{"Id":40,"OrderNumber":"PO-0018","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":2850,"OrderDate":"2025-01-06","DeliveryDate":"2025-01-24","Status":"received"},{"Id":41,"OrderNumber":"PO-0018","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1850,"OrderDate":"2025-01-06","DeliveryDate":"2025-01-21","Status":"received"},{"Id":42,"OrderNumber":"PO-0019","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":3700,"OrderDate":"2025-01-06","DeliveryDate":"2025-01-20","Status":"received"},{"Id":43,"OrderNumber":"PO-0019","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2250,"OrderDate":"2025-01-06","DeliveryDate":"2025-01-21","Status":"received"},{"Id":44,"OrderNumber":"PO-0020","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":6050,"OrderDate":"2025-01-06","DeliveryDate":"2025-01-27","Status":"received"},{"Id":45,"OrderNumber":"PO-0020","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":1700,"OrderDate":"2025-01-06","DeliveryDate":"2025-01-29","Status":"received"},{"Id":46,"OrderNumber":"PO-0021","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":6700,"OrderDate":"2025-01-06","DeliveryDate":"2025-01-27","Status":"received"},{"Id":47,"OrderNumber":"PO-0022","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2000,"OrderDate":"2025-01-13","DeliveryDate":"2025-02-19","Status":"received"},{"Id":48,"OrderNumber":"PO-0023","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2200,"OrderDate":"2025-01-13","DeliveryDate":"2025-02-03","Status":"received"},{"Id":49,"OrderNumber":"PO-0023","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3550,"OrderDate":"2025-01-13","DeliveryDate":"2025-02-03","Status":"received"},{"Id":50,"OrderNumber":"PO-0024","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":3300,"OrderDate":"2025-01-13","DeliveryDate":"2025-02-07","Status":"received"},{"Id":51,"OrderNumber":"PO-0025","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":4300,"OrderDate":"2025-01-20","DeliveryDate":"2025-03-03","Status":"received"},{"Id":52,"OrderNumber":"PO-0025","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":3250,"OrderDate":"2025-01-20","DeliveryDate":"2025-03-03","Status":"received"},{"Id":53,"OrderNumber":"PO-0026","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":4150,"OrderDate":"2025-01-20","DeliveryDate":"2025-03-03","Status":"received"},{"Id":54,"OrderNumber":"PO-0027","SupplierId":4,"ProductId":3,"WarehouseId":1,"Quantity":3150,"OrderDate":"2025-01-20","DeliveryDate":"2025-03-03","Status":"received"},{"Id":55,"OrderNumber":"PO-0028","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":4150,"OrderDate":"2025-01-20","DeliveryDate":"2025-03-03","Status":"received"},{"Id":56,"OrderNumber":"PO-0028","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":2050,"OrderDate":"2025-01-20","DeliveryDate":"2025-03-04","Status":"received"},{"Id":57,"OrderNumber":"PO-0029","SupplierId":2,"ProductId":24,"WarehouseId":1,"Quantity":2050,"OrderDate":"2025-01-27","DeliveryDate":"2025-02-12","Status":"received"},{"Id":58,"OrderNumber":"PO-0030","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2550,"OrderDate":"2025-01-27","DeliveryDate":"2025-02-12","Status":"received"},{"Id":59,"OrderNumber":"PO-0031","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-02-03","DeliveryDate":"2025-03-10","Status":"received"},{"Id":60,"OrderNumber":"PO-0032","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3100,"OrderDate":"2025-02-03","DeliveryDate":"2025-02-24","Status":"received"},{"Id":61,"OrderNumber":"PO-0033","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":2850,"OrderDate":"2025-02-10","DeliveryDate":"2025-03-24","Status":"received"},{"Id":62,"OrderNumber":"PO-0033","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3150,"OrderDate":"2025-02-10","DeliveryDate":"2025-03-25","Status":"received"},{"Id":63,"OrderNumber":"PO-0034","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":2450,"OrderDate":"2025-02-17","DeliveryDate":"2025-03-03","Status":"received"},{"Id":64,"OrderNumber":"PO-0035","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2450,"OrderDate":"2025-02-17","DeliveryDate":"2025-03-07","Status":"received"},{"Id":65,"OrderNumber":"PO-0035","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":4250,"OrderDate":"2025-02-17","DeliveryDate":"2025-03-03","Status":"received"},{"Id":66,"OrderNumber":"PO-0035","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":1700,"OrderDate":"2025-02-17","DeliveryDate":"2025-03-04","Status":"received"},{"Id":67,"OrderNumber":"PO-0036","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-02-24","DeliveryDate":"2025-04-01","Status":"received"},{"Id":68,"OrderNumber":"PO-0037","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":3500,"OrderDate":"2025-02-24","DeliveryDate":"2025-04-04","Status":"received"},{"Id":69,"OrderNumber":"PO-0038","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":3850,"OrderDate":"2025-02-24","DeliveryDate":"2025-03-17","Status":"received"},{"Id":70,"OrderNumber":"PO-0039","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2300,"OrderDate":"2025-02-24","DeliveryDate":"2025-03-21","Status":"received"},{"Id":71,"OrderNumber":"PO-0039","SupplierId":6,"ProductId":27,"WarehouseId":2,"Quantity":3600,"OrderDate":"2025-02-24","DeliveryDate":"2025-03-17","Status":"received"},{"Id":72,"OrderNumber":"PO-0040","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":5050,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-15","Status":"received"},{"Id":73,"OrderNumber":"PO-0040","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":6050,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-14","Status":"received"},{"Id":74,"OrderNumber":"PO-0040","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":3300,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-16","Status":"received"},{"Id":75,"OrderNumber":"PO-0041","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":2300,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-14","Status":"received"},{"Id":76,"OrderNumber":"PO-0041","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2250,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-18","Status":"received"},{"Id":77,"OrderNumber":"PO-0042","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":3550,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-14","Status":"received"},{"Id":78,"OrderNumber":"PO-0042","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":3800,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-16","Status":"received"},{"Id":79,"OrderNumber":"PO-0043","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":4850,"OrderDate":"2025-03-03","DeliveryDate":"2025-04-16","Status":"received"},{"Id":80,"OrderNumber":"PO-0044","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":2800,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-25","Status":"received"},{"Id":81,"OrderNumber":"PO-0044","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":5250,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-24","Status":"received"},{"Id":82,"OrderNumber":"PO-0044","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3000,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-28","Status":"received"},{"Id":83,"OrderNumber":"PO-0044","SupplierId":2,"ProductId":19,"WarehouseId":1,"Quantity":2050,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-24","Status":"received"},{"Id":84,"OrderNumber":"PO-0044","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":6000,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-28","Status":"received"},{"Id":85,"OrderNumber":"PO-0044","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":2900,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-24","Status":"received"},{"Id":86,"OrderNumber":"PO-0044","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1650,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-26","Status":"received"},{"Id":87,"OrderNumber":"PO-0045","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":3450,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-28","Status":"received"},{"Id":88,"OrderNumber":"PO-0045","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2550,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-25","Status":"received"},{"Id":89,"OrderNumber":"PO-0046","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":3350,"OrderDate":"2025-03-10","DeliveryDate":"2025-04-02","Status":"received"},{"Id":90,"OrderNumber":"PO-0046","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":5950,"OrderDate":"2025-03-10","DeliveryDate":"2025-04-02","Status":"received"},{"Id":91,"OrderNumber":"PO-0046","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":7650,"OrderDate":"2025-03-10","DeliveryDate":"2025-04-02","Status":"received"},{"Id":92,"OrderNumber":"PO-0046","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":4400,"OrderDate":"2025-03-10","DeliveryDate":"2025-04-02","Status":"received"},{"Id":93,"OrderNumber":"PO-0047","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":3300,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-31","Status":"received"},{"Id":94,"OrderNumber":"PO-0047","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":5850,"OrderDate":"2025-03-10","DeliveryDate":"2025-04-04","Status":"received"},{"Id":95,"OrderNumber":"PO-0047","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":2000,"OrderDate":"2025-03-10","DeliveryDate":"2025-03-31","Status":"received"},{"Id":96,"OrderNumber":"PO-0048","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-03-17","DeliveryDate":"2025-04-21","Status":"received"},{"Id":97,"OrderNumber":"PO-0048","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-03-17","DeliveryDate":"2025-04-23","Status":"received"},{"Id":98,"OrderNumber":"PO-0049","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-03-17","DeliveryDate":"2025-04-22","Status":"received"},{"Id":99,"OrderNumber":"PO-0049","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":2500,"OrderDate":"2025-03-17","DeliveryDate":"2025-04-21","Status":"received"},{"Id":100,"OrderNumber":"PO-0050","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2050,"OrderDate":"2025-03-17","DeliveryDate":"2025-04-07","Status":"received"},{"Id":101,"OrderNumber":"PO-0050","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3550,"OrderDate":"2025-03-17","DeliveryDate":"2025-04-09","Status":"received"},{"Id":102,"OrderNumber":"PO-0051","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":2750,"OrderDate":"2025-03-17","DeliveryDate":"2025-04-11","Status":"received"},{"Id":103,"OrderNumber":"PO-0052","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":3050,"OrderDate":"2025-03-24","DeliveryDate":"2025-05-09","Status":"received"},{"Id":104,"OrderNumber":"PO-0052","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":4600,"OrderDate":"2025-03-24","DeliveryDate":"2025-05-05","Status":"received"},{"Id":105,"OrderNumber":"PO-0053","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":3500,"OrderDate":"2025-03-24","DeliveryDate":"2025-05-09","Status":"received"},{"Id":106,"OrderNumber":"PO-0053","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":4850,"OrderDate":"2025-03-24","DeliveryDate":"2025-05-06","Status":"received"},{"Id":107,"OrderNumber":"PO-0054","SupplierId":4,"ProductId":3,"WarehouseId":1,"Quantity":2650,"OrderDate":"2025-03-24","DeliveryDate":"2025-05-05","Status":"received"},{"Id":108,"OrderNumber":"PO-0055","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-03-24","DeliveryDate":"2025-05-09","Status":"received"},{"Id":109,"OrderNumber":"PO-0055","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-03-24","DeliveryDate":"2025-05-09","Status":"received"},{"Id":110,"OrderNumber":"PO-0056","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":3300,"OrderDate":"2025-03-31","DeliveryDate":"2025-04-14","Status":"received"},{"Id":111,"OrderNumber":"PO-0056","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2000,"OrderDate":"2025-03-31","DeliveryDate":"2025-04-18","Status":"received"},{"Id":112,"OrderNumber":"PO-0057","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":1850,"OrderDate":"2025-03-31","DeliveryDate":"2025-04-25","Status":"received"},{"Id":113,"OrderNumber":"PO-0058","SupplierId":3,"ProductId":1,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-04-07","DeliveryDate":"2025-05-14","Status":"received"},{"Id":114,"OrderNumber":"PO-0058","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2500,"OrderDate":"2025-04-07","DeliveryDate":"2025-05-12","Status":"received"},{"Id":115,"OrderNumber":"PO-0059","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":2250,"OrderDate":"2025-04-21","DeliveryDate":"2025-05-05","Status":"received"},{"Id":116,"OrderNumber":"PO-0060","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2300,"OrderDate":"2025-04-21","DeliveryDate":"2025-05-05","Status":"received"},{"Id":117,"OrderNumber":"PO-0060","SupplierId":2,"ProductId":14,"WarehouseId":2,"Quantity":3550,"OrderDate":"2025-04-21","DeliveryDate":"2025-05-05","Status":"received"},{"Id":118,"OrderNumber":"PO-0060","SupplierId":2,"ProductId":19,"WarehouseId":2,"Quantity":2950,"OrderDate":"2025-04-21","DeliveryDate":"2025-05-09","Status":"received"},{"Id":119,"OrderNumber":"PO-0061","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":2250,"OrderDate":"2025-04-21","DeliveryDate":"2025-05-13","Status":"received"},{"Id":120,"OrderNumber":"PO-0062","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":3500,"OrderDate":"2025-04-28","DeliveryDate":"2025-06-02","Status":"received"},{"Id":121,"OrderNumber":"PO-0062","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":3500,"OrderDate":"2025-04-28","DeliveryDate":"2025-06-04","Status":"received"},{"Id":122,"OrderNumber":"PO-0063","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2100,"OrderDate":"2025-04-28","DeliveryDate":"2025-05-19","Status":"received"},{"Id":123,"OrderNumber":"PO-0063","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":4650,"OrderDate":"2025-04-28","DeliveryDate":"2025-05-19","Status":"received"},{"Id":124,"OrderNumber":"PO-0064","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":3650,"OrderDate":"2025-05-05","DeliveryDate":"2025-06-16","Status":"received"},{"Id":125,"OrderNumber":"PO-0065","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":3650,"OrderDate":"2025-05-05","DeliveryDate":"2025-06-16","Status":"received"},{"Id":126,"OrderNumber":"PO-0065","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-05-05","DeliveryDate":"2025-06-16","Status":"received"},{"Id":127,"OrderNumber":"PO-0065","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2150,"OrderDate":"2025-05-05","DeliveryDate":"2025-06-18","Status":"received"},{"Id":128,"OrderNumber":"PO-0066","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":3200,"OrderDate":"2025-05-12","DeliveryDate":"2025-05-26","Status":"received"},{"Id":129,"OrderNumber":"PO-0066","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":4400,"OrderDate":"2025-05-12","DeliveryDate":"2025-05-30","Status":"received"},{"Id":130,"OrderNumber":"PO-0066","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":4250,"OrderDate":"2025-05-12","DeliveryDate":"2025-05-26","Status":"received"},{"Id":131,"OrderNumber":"PO-0066","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1700,"OrderDate":"2025-05-12","DeliveryDate":"2025-05-26","Status":"received"},{"Id":132,"OrderNumber":"PO-0067","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2900,"OrderDate":"2025-05-12","DeliveryDate":"2025-05-26","Status":"received"},{"Id":133,"OrderNumber":"PO-0067","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":5300,"OrderDate":"2025-05-12","DeliveryDate":"2025-05-30","Status":"received"},{"Id":134,"OrderNumber":"PO-0067","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":2100,"OrderDate":"2025-05-12","DeliveryDate":"2025-05-28","Status":"received"},{"Id":135,"OrderNumber":"PO-0068","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":6150,"OrderDate":"2025-05-12","DeliveryDate":"2025-06-02","Status":"received"},{"Id":136,"OrderNumber":"PO-0068","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":5650,"OrderDate":"2025-05-12","DeliveryDate":"2025-06-04","Status":"received"},{"Id":137,"OrderNumber":"PO-0068","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-05-12","DeliveryDate":"2025-06-02","Status":"received"},{"Id":138,"OrderNumber":"PO-0069","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":6850,"OrderDate":"2025-05-12","DeliveryDate":"2025-06-02","Status":"received"},{"Id":139,"OrderNumber":"PO-0069","SupplierId":5,"ProductId":24,"WarehouseId":2,"Quantity":2650,"OrderDate":"2025-05-12","DeliveryDate":"2025-06-06","Status":"received"},{"Id":140,"OrderNumber":"PO-0069","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":4250,"OrderDate":"2025-05-12","DeliveryDate":"2025-06-02","Status":"received"},{"Id":141,"OrderNumber":"PO-0070","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":5000,"OrderDate":"2025-05-19","DeliveryDate":"2025-06-24","Status":"received"},{"Id":142,"OrderNumber":"PO-0070","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":2500,"OrderDate":"2025-05-19","DeliveryDate":"2025-06-25","Status":"received"},{"Id":143,"OrderNumber":"PO-0070","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":3000,"OrderDate":"2025-05-19","DeliveryDate":"2025-06-25","Status":"received"},{"Id":144,"OrderNumber":"PO-0071","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2300,"OrderDate":"2025-05-19","DeliveryDate":"2025-06-11","Status":"received"},{"Id":145,"OrderNumber":"PO-0071","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":5250,"OrderDate":"2025-05-19","DeliveryDate":"2025-06-09","Status":"received"},{"Id":146,"OrderNumber":"PO-0072","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":3400,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-07","Status":"received"},{"Id":147,"OrderNumber":"PO-0072","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":5600,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-07","Status":"received"},{"Id":148,"OrderNumber":"PO-0072","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":3300,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-07","Status":"received"},{"Id":149,"OrderNumber":"PO-0073","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":3650,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-08","Status":"received"},{"Id":150,"OrderNumber":"PO-0073","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":3900,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-11","Status":"received"},{"Id":151,"OrderNumber":"PO-0074","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":4150,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-07","Status":"received"},{"Id":152,"OrderNumber":"PO-0074","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2300,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-07","Status":"received"},{"Id":153,"OrderNumber":"PO-0074","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":5350,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-07","Status":"received"},{"Id":154,"OrderNumber":"PO-0075","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":5250,"OrderDate":"2025-05-26","DeliveryDate":"2025-07-07","Status":"received"},{"Id":155,"OrderNumber":"PO-0076","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3550,"OrderDate":"2025-06-02","DeliveryDate":"2025-06-16","Status":"received"},{"Id":156,"OrderNumber":"PO-0076","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":2950,"OrderDate":"2025-06-02","DeliveryDate":"2025-06-16","Status":"received"},{"Id":157,"OrderNumber":"PO-0077","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":2900,"OrderDate":"2025-06-02","DeliveryDate":"2025-06-16","Status":"received"},{"Id":158,"OrderNumber":"PO-0077","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":5450,"OrderDate":"2025-06-02","DeliveryDate":"2025-06-17","Status":"received"},{"Id":159,"OrderNumber":"PO-0077","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":1900,"OrderDate":"2025-06-02","DeliveryDate":"2025-06-20","Status":"received"},{"Id":160,"OrderNumber":"PO-0078","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":7300,"OrderDate":"2025-06-02","DeliveryDate":"2025-06-23","Status":"received"},{"Id":161,"OrderNumber":"PO-0078","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":2000,"OrderDate":"2025-06-02","DeliveryDate":"2025-06-23","Status":"received"},{"Id":162,"OrderNumber":"PO-0079","SupplierId":3,"ProductId":3,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-06-09","DeliveryDate":"2025-07-16","Status":"received"},{"Id":163,"OrderNumber":"PO-0079","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2000,"OrderDate":"2025-06-09","DeliveryDate":"2025-07-15","Status":"received"},{"Id":164,"OrderNumber":"PO-0080","SupplierId":3,"ProductId":3,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-06-09","DeliveryDate":"2025-07-18","Status":"received"},{"Id":165,"OrderNumber":"PO-0080","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-06-09","DeliveryDate":"2025-07-14","Status":"received"},{"Id":166,"OrderNumber":"PO-0080","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":2500,"OrderDate":"2025-06-09","DeliveryDate":"2025-07-14","Status":"received"},{"Id":167,"OrderNumber":"PO-0081","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":4100,"OrderDate":"2025-06-09","DeliveryDate":"2025-07-04","Status":"received"},{"Id":168,"OrderNumber":"PO-0082","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":3250,"OrderDate":"2025-06-09","DeliveryDate":"2025-06-30","Status":"received"},{"Id":169,"OrderNumber":"PO-0083","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":3900,"OrderDate":"2025-06-16","DeliveryDate":"2025-07-30","Status":"received"},{"Id":170,"OrderNumber":"PO-0083","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-06-16","DeliveryDate":"2025-07-29","Status":"received"},{"Id":171,"OrderNumber":"PO-0084","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":4550,"OrderDate":"2025-06-16","DeliveryDate":"2025-07-28","Status":"received"},{"Id":172,"OrderNumber":"PO-0085","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2550,"OrderDate":"2025-06-23","DeliveryDate":"2025-07-08","Status":"received"},{"Id":173,"OrderNumber":"PO-0085","SupplierId":2,"ProductId":14,"WarehouseId":2,"Quantity":3250,"OrderDate":"2025-06-23","DeliveryDate":"2025-07-11","Status":"received"},{"Id":174,"OrderNumber":"PO-0086","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":2050,"OrderDate":"2025-06-23","DeliveryDate":"2025-07-14","Status":"received"},{"Id":175,"OrderNumber":"PO-0087","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":3500,"OrderDate":"2025-06-30","DeliveryDate":"2025-08-05","Status":"received"},{"Id":176,"OrderNumber":"PO-0087","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-06-30","DeliveryDate":"2025-08-04","Status":"received"},{"Id":177,"OrderNumber":"PO-0088","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2600,"OrderDate":"2025-06-30","DeliveryDate":"2025-07-21","Status":"received"},{"Id":178,"OrderNumber":"PO-0088","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3300,"OrderDate":"2025-06-30","DeliveryDate":"2025-07-21","Status":"received"},{"Id":179,"OrderNumber":"PO-0089","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":3700,"OrderDate":"2025-07-07","DeliveryDate":"2025-08-18","Status":"received"},{"Id":180,"OrderNumber":"PO-0090","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":2950,"OrderDate":"2025-07-07","DeliveryDate":"2025-08-18","Status":"received"},{"Id":181,"OrderNumber":"PO-0090","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":3050,"OrderDate":"2025-07-07","DeliveryDate":"2025-08-18","Status":"received"},{"Id":182,"OrderNumber":"PO-0090","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":1900,"OrderDate":"2025-07-07","DeliveryDate":"2025-08-18","Status":"received"},{"Id":183,"OrderNumber":"PO-0091","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":2300,"OrderDate":"2025-07-07","DeliveryDate":"2025-08-18","Status":"received"},{"Id":184,"OrderNumber":"PO-0092","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":3450,"OrderDate":"2025-07-14","DeliveryDate":"2025-08-01","Status":"received"},{"Id":185,"OrderNumber":"PO-0092","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":3050,"OrderDate":"2025-07-14","DeliveryDate":"2025-07-30","Status":"received"},{"Id":186,"OrderNumber":"PO-0092","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":3950,"OrderDate":"2025-07-14","DeliveryDate":"2025-07-29","Status":"received"},{"Id":187,"OrderNumber":"PO-0092","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":4300,"OrderDate":"2025-07-14","DeliveryDate":"2025-07-30","Status":"received"},{"Id":188,"OrderNumber":"PO-0093","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2850,"OrderDate":"2025-07-14","DeliveryDate":"2025-07-28","Status":"received"},{"Id":189,"OrderNumber":"PO-0093","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":1600,"OrderDate":"2025-07-14","DeliveryDate":"2025-07-30","Status":"received"},{"Id":190,"OrderNumber":"PO-0094","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":2350,"OrderDate":"2025-07-14","DeliveryDate":"2025-08-04","Status":"received"},{"Id":191,"OrderNumber":"PO-0094","SupplierId":5,"ProductId":26,"WarehouseId":1,"Quantity":1750,"OrderDate":"2025-07-14","DeliveryDate":"2025-08-04","Status":"received"},{"Id":192,"OrderNumber":"PO-0094","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":3750,"OrderDate":"2025-07-14","DeliveryDate":"2025-08-05","Status":"received"},{"Id":193,"OrderNumber":"PO-0095","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":5650,"OrderDate":"2025-07-14","DeliveryDate":"2025-08-04","Status":"received"},{"Id":194,"OrderNumber":"PO-0096","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-07-21","DeliveryDate":"2025-08-25","Status":"received"},{"Id":195,"OrderNumber":"PO-0097","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2500,"OrderDate":"2025-07-21","DeliveryDate":"2025-08-15","Status":"received"},{"Id":196,"OrderNumber":"PO-0097","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":4200,"OrderDate":"2025-07-21","DeliveryDate":"2025-08-11","Status":"received"},{"Id":197,"OrderNumber":"PO-0098","SupplierId":6,"ProductId":27,"WarehouseId":2,"Quantity":3800,"OrderDate":"2025-07-21","DeliveryDate":"2025-08-13","Status":"received"},{"Id":198,"OrderNumber":"PO-0099","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":2400,"OrderDate":"2025-07-28","DeliveryDate":"2025-09-10","Status":"received"},{"Id":199,"OrderNumber":"PO-0100","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":3750,"OrderDate":"2025-07-28","DeliveryDate":"2025-09-10","Status":"received"},{"Id":200,"OrderNumber":"PO-0100","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":3950,"OrderDate":"2025-07-28","DeliveryDate":"2025-09-08","Status":"received"},{"Id":201,"OrderNumber":"PO-0101","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":3000,"OrderDate":"2025-07-28","DeliveryDate":"2025-09-12","Status":"received"},{"Id":202,"OrderNumber":"PO-0101","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":4350,"OrderDate":"2025-07-28","DeliveryDate":"2025-09-09","Status":"received"},{"Id":203,"OrderNumber":"PO-0102","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":6050,"OrderDate":"2025-08-04","DeliveryDate":"2025-08-19","Status":"received"},{"Id":204,"OrderNumber":"PO-0103","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":2500,"OrderDate":"2025-08-04","DeliveryDate":"2025-08-25","Status":"received"},{"Id":205,"OrderNumber":"PO-0103","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":8000,"OrderDate":"2025-08-04","DeliveryDate":"2025-08-29","Status":"received"},{"Id":206,"OrderNumber":"PO-0103","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":7900,"OrderDate":"2025-08-04","DeliveryDate":"2025-08-25","Status":"received"},{"Id":207,"OrderNumber":"PO-0104","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":2350,"OrderDate":"2025-08-04","DeliveryDate":"2025-08-26","Status":"received"},{"Id":208,"OrderNumber":"PO-0104","SupplierId":5,"ProductId":24,"WarehouseId":2,"Quantity":2400,"OrderDate":"2025-08-04","DeliveryDate":"2025-08-25","Status":"received"},{"Id":209,"OrderNumber":"PO-0104","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":6150,"OrderDate":"2025-08-04","DeliveryDate":"2025-08-26","Status":"received"},{"Id":210,"OrderNumber":"PO-0105","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-08-11","DeliveryDate":"2025-09-15","Status":"received"},{"Id":211,"OrderNumber":"PO-0105","SupplierId":3,"ProductId":13,"WarehouseId":1,"Quantity":5500,"OrderDate":"2025-08-11","DeliveryDate":"2025-09-15","Status":"received"},{"Id":212,"OrderNumber":"PO-0105","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2000,"OrderDate":"2025-08-11","DeliveryDate":"2025-09-15","Status":"received"},{"Id":213,"OrderNumber":"PO-0105","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-08-11","DeliveryDate":"2025-09-17","Status":"received"},{"Id":214,"OrderNumber":"PO-0106","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":2500,"OrderDate":"2025-08-11","DeliveryDate":"2025-09-15","Status":"received"},{"Id":215,"OrderNumber":"PO-0106","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":2000,"OrderDate":"2025-08-11","DeliveryDate":"2025-09-15","Status":"received"},{"Id":216,"OrderNumber":"PO-0107","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2400,"OrderDate":"2025-08-18","DeliveryDate":"2025-10-01","Status":"received"},{"Id":217,"OrderNumber":"PO-0108","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":2550,"OrderDate":"2025-08-18","DeliveryDate":"2025-10-03","Status":"received"},{"Id":218,"OrderNumber":"PO-0108","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":3400,"OrderDate":"2025-08-18","DeliveryDate":"2025-09-29","Status":"received"},{"Id":219,"OrderNumber":"PO-0108","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":5150,"OrderDate":"2025-08-18","DeliveryDate":"2025-09-30","Status":"received"},{"Id":220,"OrderNumber":"PO-0109","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3000,"OrderDate":"2025-08-25","DeliveryDate":"2025-09-08","Status":"received"},{"Id":221,"OrderNumber":"PO-0109","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":2500,"OrderDate":"2025-08-25","DeliveryDate":"2025-09-12","Status":"received"},{"Id":222,"OrderNumber":"PO-0110","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":3150,"OrderDate":"2025-08-25","DeliveryDate":"2025-09-12","Status":"received"},{"Id":223,"OrderNumber":"PO-0110","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":4650,"OrderDate":"2025-08-25","DeliveryDate":"2025-09-12","Status":"received"},{"Id":224,"OrderNumber":"PO-0110","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2500,"OrderDate":"2025-08-25","DeliveryDate":"2025-09-12","Status":"received"},{"Id":225,"OrderNumber":"PO-0111","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":1900,"OrderDate":"2025-08-25","DeliveryDate":"2025-09-16","Status":"received"},{"Id":226,"OrderNumber":"PO-0112","SupplierId":3,"ProductId":1,"WarehouseId":1,"Quantity":4500,"OrderDate":"2025-09-01","DeliveryDate":"2025-10-08","Status":"received"},{"Id":227,"OrderNumber":"PO-0113","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3950,"OrderDate":"2025-09-01","DeliveryDate":"2025-09-26","Status":"received"},{"Id":228,"OrderNumber":"PO-0114","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":3600,"OrderDate":"2025-09-01","DeliveryDate":"2025-09-22","Status":"received"},{"Id":229,"OrderNumber":"PO-0115","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":4200,"OrderDate":"2025-09-08","DeliveryDate":"2025-10-20","Status":"received"},{"Id":230,"OrderNumber":"PO-0116","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":2450,"OrderDate":"2025-09-08","DeliveryDate":"2025-10-22","Status":"received"},{"Id":231,"OrderNumber":"PO-0116","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3850,"OrderDate":"2025-09-08","DeliveryDate":"2025-10-22","Status":"received"},{"Id":232,"OrderNumber":"PO-0117","SupplierId":4,"ProductId":3,"WarehouseId":1,"Quantity":4150,"OrderDate":"2025-09-08","DeliveryDate":"2025-10-22","Status":"received"},{"Id":233,"OrderNumber":"PO-0118","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":1850,"OrderDate":"2025-09-08","DeliveryDate":"2025-10-20","Status":"received"},{"Id":234,"OrderNumber":"PO-0119","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":3850,"OrderDate":"2025-09-15","DeliveryDate":"2025-09-29","Status":"received"},{"Id":235,"OrderNumber":"PO-0119","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":4150,"OrderDate":"2025-09-15","DeliveryDate":"2025-09-29","Status":"received"},{"Id":236,"OrderNumber":"PO-0119","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1650,"OrderDate":"2025-09-15","DeliveryDate":"2025-09-29","Status":"received"},{"Id":237,"OrderNumber":"PO-0120","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2750,"OrderDate":"2025-09-15","DeliveryDate":"2025-09-30","Status":"received"},{"Id":238,"OrderNumber":"PO-0120","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2150,"OrderDate":"2025-09-15","DeliveryDate":"2025-09-29","Status":"received"},{"Id":239,"OrderNumber":"PO-0121","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":1650,"OrderDate":"2025-09-15","DeliveryDate":"2025-10-06","Status":"received"},{"Id":240,"OrderNumber":"PO-0121","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":1800,"OrderDate":"2025-09-15","DeliveryDate":"2025-10-06","Status":"received"},{"Id":241,"OrderNumber":"PO-0122","SupplierId":5,"ProductId":18,"WarehouseId":2,"Quantity":3950,"OrderDate":"2025-09-15","DeliveryDate":"2025-10-07","Status":"received"},{"Id":242,"OrderNumber":"PO-0123","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-09-22","DeliveryDate":"2025-10-27","Status":"received"},{"Id":243,"OrderNumber":"PO-0124","SupplierId":3,"ProductId":1,"WarehouseId":2,"Quantity":3500,"OrderDate":"2025-09-22","DeliveryDate":"2025-10-28","Status":"received"},{"Id":244,"OrderNumber":"PO-0124","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":4500,"OrderDate":"2025-09-22","DeliveryDate":"2025-10-27","Status":"received"},{"Id":245,"OrderNumber":"PO-0124","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":4000,"OrderDate":"2025-09-22","DeliveryDate":"2025-10-27","Status":"received"},{"Id":246,"OrderNumber":"PO-0125","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2950,"OrderDate":"2025-09-22","DeliveryDate":"2025-10-13","Status":"received"},{"Id":247,"OrderNumber":"PO-0126","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":4900,"OrderDate":"2025-09-29","DeliveryDate":"2025-11-14","Status":"received"},{"Id":248,"OrderNumber":"PO-0127","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":4000,"OrderDate":"2025-09-29","DeliveryDate":"2025-11-10","Status":"received"},{"Id":249,"OrderNumber":"PO-0127","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2850,"OrderDate":"2025-09-29","DeliveryDate":"2025-11-14","Status":"received"},{"Id":250,"OrderNumber":"PO-0128","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":4350,"OrderDate":"2025-09-29","DeliveryDate":"2025-11-10","Status":"received"},{"Id":251,"OrderNumber":"PO-0129","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":3000,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-22","Status":"received"},{"Id":252,"OrderNumber":"PO-0129","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":3700,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-20","Status":"received"},{"Id":253,"OrderNumber":"PO-0130","SupplierId":2,"ProductId":24,"WarehouseId":2,"Quantity":1900,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-22","Status":"received"},{"Id":254,"OrderNumber":"PO-0130","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":2250,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-24","Status":"received"},{"Id":255,"OrderNumber":"PO-0131","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":5650,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-28","Status":"received"},{"Id":256,"OrderNumber":"PO-0131","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":4650,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-27","Status":"received"},{"Id":257,"OrderNumber":"PO-0132","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":2350,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-31","Status":"received"},{"Id":258,"OrderNumber":"PO-0132","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":6300,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-27","Status":"received"},{"Id":259,"OrderNumber":"PO-0132","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":6000,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-27","Status":"received"},{"Id":260,"OrderNumber":"PO-0132","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":3900,"OrderDate":"2025-10-06","DeliveryDate":"2025-10-27","Status":"received"},{"Id":261,"OrderNumber":"PO-0133","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2000,"OrderDate":"2025-10-13","DeliveryDate":"2025-11-17","Status":"received"},{"Id":262,"OrderNumber":"PO-0134","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2600,"OrderDate":"2025-10-13","DeliveryDate":"2025-11-05","Status":"received"},{"Id":263,"OrderNumber":"PO-0134","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":5400,"OrderDate":"2025-10-13","DeliveryDate":"2025-11-03","Status":"received"},{"Id":264,"OrderNumber":"PO-0135","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":3400,"OrderDate":"2025-10-20","DeliveryDate":"2025-12-01","Status":"received"},{"Id":265,"OrderNumber":"PO-0136","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":5100,"OrderDate":"2025-10-20","DeliveryDate":"2025-12-01","Status":"received"},{"Id":266,"OrderNumber":"PO-0136","SupplierId":1,"ProductId":5,"WarehouseId":2,"Quantity":2750,"OrderDate":"2025-10-20","DeliveryDate":"2025-12-01","Status":"received"},{"Id":267,"OrderNumber":"PO-0137","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":4150,"OrderDate":"2025-10-20","DeliveryDate":"2025-12-02","Status":"received"},{"Id":268,"OrderNumber":"PO-0138","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":2150,"OrderDate":"2025-10-20","DeliveryDate":"2025-12-01","Status":"received"},{"Id":269,"OrderNumber":"PO-0138","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":3400,"OrderDate":"2025-10-20","DeliveryDate":"2025-12-03","Status":"received"},{"Id":270,"OrderNumber":"PO-0138","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":3450,"OrderDate":"2025-10-20","DeliveryDate":"2025-12-03","Status":"received"},{"Id":271,"OrderNumber":"PO-0139","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":2050,"OrderDate":"2025-10-27","DeliveryDate":"2025-11-10","Status":"received"},{"Id":272,"OrderNumber":"PO-0140","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":5550,"OrderDate":"2025-10-27","DeliveryDate":"2025-11-11","Status":"received"},{"Id":273,"OrderNumber":"PO-0140","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":1950,"OrderDate":"2025-10-27","DeliveryDate":"2025-11-10","Status":"received"},{"Id":274,"OrderNumber":"PO-0141","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":3400,"OrderDate":"2025-10-27","DeliveryDate":"2025-11-18","Status":"received"},{"Id":275,"OrderNumber":"PO-0141","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":7900,"OrderDate":"2025-10-27","DeliveryDate":"2025-11-21","Status":"received"},{"Id":276,"OrderNumber":"PO-0142","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":1400,"OrderDate":"2025-10-27","DeliveryDate":"2025-11-17","Status":"received"},{"Id":277,"OrderNumber":"PO-0143","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-11-03","DeliveryDate":"2025-12-09","Status":"received"},{"Id":278,"OrderNumber":"PO-0143","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-11-03","DeliveryDate":"2025-12-09","Status":"received"},{"Id":279,"OrderNumber":"PO-0144","SupplierId":3,"ProductId":9,"WarehouseId":2,"Quantity":2500,"OrderDate":"2025-11-03","DeliveryDate":"2025-12-08","Status":"received"},{"Id":280,"OrderNumber":"PO-0144","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":2500,"OrderDate":"2025-11-03","DeliveryDate":"2025-12-08","Status":"received"},{"Id":281,"OrderNumber":"PO-0145","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3300,"OrderDate":"2025-11-03","DeliveryDate":"2025-11-28","Status":"received"},{"Id":282,"OrderNumber":"PO-0146","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":3350,"OrderDate":"2025-11-10","DeliveryDate":"2025-12-22","Status":"received"},{"Id":283,"OrderNumber":"PO-0146","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":3950,"OrderDate":"2025-11-10","DeliveryDate":"2025-12-24","Status":"received"},{"Id":284,"OrderNumber":"PO-0146","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":6750,"OrderDate":"2025-11-10","DeliveryDate":"2025-12-22","Status":"received"},{"Id":285,"OrderNumber":"PO-0147","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3300,"OrderDate":"2025-11-10","DeliveryDate":"2025-12-26","Status":"received"},{"Id":286,"OrderNumber":"PO-0148","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2650,"OrderDate":"2025-11-10","DeliveryDate":"2025-12-23","Status":"received"},{"Id":287,"OrderNumber":"PO-0149","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3250,"OrderDate":"2025-11-17","DeliveryDate":"2025-12-01","Status":"received"},{"Id":288,"OrderNumber":"PO-0149","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1800,"OrderDate":"2025-11-17","DeliveryDate":"2025-12-01","Status":"received"},{"Id":289,"OrderNumber":"PO-0150","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":4450,"OrderDate":"2025-11-17","DeliveryDate":"2025-12-01","Status":"received"},{"Id":290,"OrderNumber":"PO-0150","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2450,"OrderDate":"2025-11-17","DeliveryDate":"2025-12-01","Status":"received"},{"Id":291,"OrderNumber":"PO-0151","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":1550,"OrderDate":"2025-11-17","DeliveryDate":"2025-12-08","Status":"received"},{"Id":292,"OrderNumber":"PO-0152","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2250,"OrderDate":"2025-11-24","DeliveryDate":"2025-12-17","Status":"received"},{"Id":293,"OrderNumber":"PO-0152","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":3350,"OrderDate":"2025-11-24","DeliveryDate":"2025-12-15","Status":"received"},{"Id":294,"OrderNumber":"PO-0152","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3450,"OrderDate":"2025-11-24","DeliveryDate":"2025-12-15","Status":"received"},{"Id":295,"OrderNumber":"PO-0153","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":4000,"OrderDate":"2025-12-01","DeliveryDate":"2026-01-09","Status":"received"},{"Id":296,"OrderNumber":"PO-0153","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-12-01","DeliveryDate":"2026-01-09","Status":"received"},{"Id":297,"OrderNumber":"PO-0154","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":3050,"OrderDate":"2025-12-01","DeliveryDate":"2025-12-22","Status":"received"},{"Id":298,"OrderNumber":"PO-0155","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":2950,"OrderDate":"2025-12-08","DeliveryDate":"2026-01-19","Status":"received"},{"Id":299,"OrderNumber":"PO-0155","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":4200,"OrderDate":"2025-12-08","DeliveryDate":"2026-01-21","Status":"received"},{"Id":300,"OrderNumber":"PO-0156","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2500,"OrderDate":"2025-12-08","DeliveryDate":"2026-01-23","Status":"received"},{"Id":301,"OrderNumber":"PO-0157","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":3800,"OrderDate":"2025-12-08","DeliveryDate":"2026-01-19","Status":"received"},{"Id":302,"OrderNumber":"PO-0157","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":4600,"OrderDate":"2025-12-08","DeliveryDate":"2026-01-20","Status":"received"},{"Id":303,"OrderNumber":"PO-0158","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":2750,"OrderDate":"2025-12-08","DeliveryDate":"2026-01-19","Status":"received"},{"Id":304,"OrderNumber":"PO-0159","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":2700,"OrderDate":"2025-12-15","DeliveryDate":"2025-12-30","Status":"received"},{"Id":305,"OrderNumber":"PO-0159","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":2800,"OrderDate":"2025-12-15","DeliveryDate":"2025-12-29","Status":"received"},{"Id":306,"OrderNumber":"PO-0159","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":2650,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-02","Status":"received"},{"Id":307,"OrderNumber":"PO-0159","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":2850,"OrderDate":"2025-12-15","DeliveryDate":"2025-12-31","Status":"received"},{"Id":308,"OrderNumber":"PO-0160","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":3100,"OrderDate":"2025-12-15","DeliveryDate":"2025-12-29","Status":"received"},{"Id":309,"OrderNumber":"PO-0160","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2300,"OrderDate":"2025-12-15","DeliveryDate":"2025-12-29","Status":"received"},{"Id":310,"OrderNumber":"PO-0161","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":8450,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-09","Status":"received"},{"Id":311,"OrderNumber":"PO-0161","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":4200,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-05","Status":"received"},{"Id":312,"OrderNumber":"PO-0161","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":1550,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-06","Status":"received"},{"Id":313,"OrderNumber":"PO-0162","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":7350,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-05","Status":"received"},{"Id":314,"OrderNumber":"PO-0162","SupplierId":5,"ProductId":24,"WarehouseId":2,"Quantity":2650,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-06","Status":"received"},{"Id":315,"OrderNumber":"PO-0162","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":3850,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-05","Status":"received"},{"Id":316,"OrderNumber":"PO-0162","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":1550,"OrderDate":"2025-12-15","DeliveryDate":"2026-01-06","Status":"received"},{"Id":317,"OrderNumber":"PO-0163","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":3500,"OrderDate":"2025-12-22","DeliveryDate":"2026-01-28","Status":"received"},{"Id":318,"OrderNumber":"PO-0163","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2500,"OrderDate":"2025-12-22","DeliveryDate":"2026-01-26","Status":"received"},{"Id":319,"OrderNumber":"PO-0164","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":3500,"OrderDate":"2025-12-22","DeliveryDate":"2026-01-26","Status":"received"},{"Id":320,"OrderNumber":"PO-0164","SupplierId":3,"ProductId":9,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-12-22","DeliveryDate":"2026-01-28","Status":"received"},{"Id":321,"OrderNumber":"PO-0164","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":3000,"OrderDate":"2025-12-22","DeliveryDate":"2026-01-30","Status":"received"},{"Id":322,"OrderNumber":"PO-0165","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2250,"OrderDate":"2025-12-22","DeliveryDate":"2026-01-16","Status":"received"},{"Id":323,"OrderNumber":"PO-0166","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3850,"OrderDate":"2025-12-22","DeliveryDate":"2026-01-13","Status":"received"},{"Id":324,"OrderNumber":"PO-0167","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":4150,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-09","Status":"received"},{"Id":325,"OrderNumber":"PO-0167","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":4500,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-09","Status":"received"},{"Id":326,"OrderNumber":"PO-0167","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":2750,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-10","Status":"received"},{"Id":327,"OrderNumber":"PO-0168","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":3450,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-10","Status":"received"},{"Id":328,"OrderNumber":"PO-0168","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":4200,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-10","Status":"received"},{"Id":329,"OrderNumber":"PO-0168","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":4250,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-10","Status":"received"},{"Id":330,"OrderNumber":"PO-0168","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":4550,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-09","Status":"received"},{"Id":331,"OrderNumber":"PO-0169","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2050,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-09","Status":"received"},{"Id":332,"OrderNumber":"PO-0170","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":4400,"OrderDate":"2025-12-29","DeliveryDate":"2026-02-09","Status":"received"},{"Id":333,"OrderNumber":"PO-0171","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":5750,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-23","Status":"received"},{"Id":334,"OrderNumber":"PO-0171","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1900,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-19","Status":"received"},{"Id":335,"OrderNumber":"PO-0172","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":4400,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-19","Status":"received"},{"Id":336,"OrderNumber":"PO-0172","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2950,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-20","Status":"received"},{"Id":337,"OrderNumber":"PO-0172","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":5350,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-20","Status":"received"},{"Id":338,"OrderNumber":"PO-0173","SupplierId":5,"ProductId":18,"WarehouseId":1,"Quantity":5300,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-26","Status":"received"},{"Id":339,"OrderNumber":"PO-0173","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":7950,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-26","Status":"received"},{"Id":340,"OrderNumber":"PO-0174","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":2350,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-26","Status":"received"},{"Id":341,"OrderNumber":"PO-0174","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":7500,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-26","Status":"received"},{"Id":342,"OrderNumber":"PO-0174","SupplierId":5,"ProductId":30,"WarehouseId":2,"Quantity":3150,"OrderDate":"2026-01-05","DeliveryDate":"2026-01-26","Status":"received"},{"Id":343,"OrderNumber":"PO-0175","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":4000,"OrderDate":"2026-01-12","DeliveryDate":"2026-02-16","Status":"received"},{"Id":344,"OrderNumber":"PO-0176","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3850,"OrderDate":"2026-01-12","DeliveryDate":"2026-02-06","Status":"received"},{"Id":345,"OrderNumber":"PO-0177","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2650,"OrderDate":"2026-01-12","DeliveryDate":"2026-02-04","Status":"received"},{"Id":346,"OrderNumber":"PO-0178","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":5700,"OrderDate":"2026-01-19","DeliveryDate":"2026-03-02","Status":"received"},{"Id":347,"OrderNumber":"PO-0179","SupplierId":4,"ProductId":3,"WarehouseId":1,"Quantity":3750,"OrderDate":"2026-01-19","DeliveryDate":"2026-03-02","Status":"received"},{"Id":348,"OrderNumber":"PO-0180","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":4550,"OrderDate":"2026-01-19","DeliveryDate":"2026-03-02","Status":"received"},{"Id":349,"OrderNumber":"PO-0180","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":2500,"OrderDate":"2026-01-19","DeliveryDate":"2026-03-02","Status":"received"},{"Id":350,"OrderNumber":"PO-0181","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":2150,"OrderDate":"2026-01-26","DeliveryDate":"2026-02-11","Status":"received"},{"Id":351,"OrderNumber":"PO-0182","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":3250,"OrderDate":"2026-01-26","DeliveryDate":"2026-02-20","Status":"received"},{"Id":352,"OrderNumber":"PO-0183","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-02-02","DeliveryDate":"2026-03-09","Status":"received"},{"Id":353,"OrderNumber":"PO-0183","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":3500,"OrderDate":"2026-02-02","DeliveryDate":"2026-03-09","Status":"received"},{"Id":354,"OrderNumber":"PO-0184","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":3100,"OrderDate":"2026-02-09","DeliveryDate":"2026-03-24","Status":"received"},{"Id":355,"OrderNumber":"PO-0184","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":3350,"OrderDate":"2026-02-09","DeliveryDate":"2026-03-24","Status":"received"},{"Id":356,"OrderNumber":"PO-0185","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2450,"OrderDate":"2026-02-09","DeliveryDate":"2026-03-23","Status":"received"},{"Id":357,"OrderNumber":"PO-0186","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":3750,"OrderDate":"2026-02-09","DeliveryDate":"2026-03-23","Status":"received"},{"Id":358,"OrderNumber":"PO-0187","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":2750,"OrderDate":"2026-02-16","DeliveryDate":"2026-03-02","Status":"received"},{"Id":359,"OrderNumber":"PO-0188","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2300,"OrderDate":"2026-02-16","DeliveryDate":"2026-03-04","Status":"received"},{"Id":360,"OrderNumber":"PO-0189","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2000,"OrderDate":"2026-02-23","DeliveryDate":"2026-03-31","Status":"received"},{"Id":361,"OrderNumber":"PO-0190","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":3600,"OrderDate":"2026-02-23","DeliveryDate":"2026-03-16","Status":"received"},{"Id":362,"OrderNumber":"PO-0190","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3450,"OrderDate":"2026-02-23","DeliveryDate":"2026-03-16","Status":"received"},{"Id":363,"OrderNumber":"PO-0191","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":3800,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-15","Status":"received"},{"Id":364,"OrderNumber":"PO-0191","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":2700,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-15","Status":"received"},{"Id":365,"OrderNumber":"PO-0192","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":3350,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-15","Status":"received"},{"Id":366,"OrderNumber":"PO-0192","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":3900,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-13","Status":"received"},{"Id":367,"OrderNumber":"PO-0192","SupplierId":1,"ProductId":5,"WarehouseId":2,"Quantity":3050,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-13","Status":"received"},{"Id":368,"OrderNumber":"PO-0192","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":2650,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-13","Status":"received"},{"Id":369,"OrderNumber":"PO-0192","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3500,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-13","Status":"received"},{"Id":370,"OrderNumber":"PO-0193","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":5650,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-15","Status":"received"},{"Id":371,"OrderNumber":"PO-0194","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":3600,"OrderDate":"2026-03-02","DeliveryDate":"2026-04-14","Status":"received"},{"Id":372,"OrderNumber":"PO-0195","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":3800,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-27","Status":"received"},{"Id":373,"OrderNumber":"PO-0195","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3550,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-27","Status":"received"},{"Id":374,"OrderNumber":"PO-0195","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":3350,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-24","Status":"received"},{"Id":375,"OrderNumber":"PO-0195","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1700,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-23","Status":"received"},{"Id":376,"OrderNumber":"PO-0196","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":3400,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-23","Status":"received"},{"Id":377,"OrderNumber":"PO-0196","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2850,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-23","Status":"received"},{"Id":378,"OrderNumber":"PO-0197","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":6400,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-30","Status":"received"},{"Id":379,"OrderNumber":"PO-0198","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":2550,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-31","Status":"received"},{"Id":380,"OrderNumber":"PO-0198","SupplierId":5,"ProductId":24,"WarehouseId":2,"Quantity":2800,"OrderDate":"2026-03-09","DeliveryDate":"2026-04-03","Status":"received"},{"Id":381,"OrderNumber":"PO-0198","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":6750,"OrderDate":"2026-03-09","DeliveryDate":"2026-03-30","Status":"received"},{"Id":382,"OrderNumber":"PO-0199","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-03-16","DeliveryDate":"2026-04-20","Status":"received"},{"Id":383,"OrderNumber":"PO-0200","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":3000,"OrderDate":"2026-03-16","DeliveryDate":"2026-04-20","Status":"received"},{"Id":384,"OrderNumber":"PO-0200","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":3500,"OrderDate":"2026-03-16","DeliveryDate":"2026-04-21","Status":"received"},{"Id":385,"OrderNumber":"PO-0201","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":3200,"OrderDate":"2026-03-16","DeliveryDate":"2026-04-06","Status":"received"},{"Id":386,"OrderNumber":"PO-0201","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3250,"OrderDate":"2026-03-16","DeliveryDate":"2026-04-08","Status":"received"},{"Id":387,"OrderNumber":"PO-0201","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":4500,"OrderDate":"2026-03-16","DeliveryDate":"2026-04-08","Status":"received"},{"Id":388,"OrderNumber":"PO-0202","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2550,"OrderDate":"2026-03-16","DeliveryDate":"2026-04-07","Status":"received"},{"Id":389,"OrderNumber":"PO-0203","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":5800,"OrderDate":"2026-03-23","DeliveryDate":"2026-05-04","Status":"received"},{"Id":390,"OrderNumber":"PO-0203","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":4750,"OrderDate":"2026-03-23","DeliveryDate":"2026-05-04","Status":"received"},{"Id":391,"OrderNumber":"PO-0204","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":5600,"OrderDate":"2026-03-23","DeliveryDate":"2026-05-05","Status":"received"},{"Id":392,"OrderNumber":"PO-0205","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2850,"OrderDate":"2026-03-23","DeliveryDate":"2026-05-05","Status":"received"},{"Id":393,"OrderNumber":"PO-0206","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":3450,"OrderDate":"2026-03-23","DeliveryDate":"2026-05-04","Status":"received"},{"Id":394,"OrderNumber":"PO-0206","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":2050,"OrderDate":"2026-03-23","DeliveryDate":"2026-05-05","Status":"received"},{"Id":395,"OrderNumber":"PO-0206","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":5250,"OrderDate":"2026-03-23","DeliveryDate":"2026-05-04","Status":"received"},{"Id":396,"OrderNumber":"PO-0207","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":6350,"OrderDate":"2026-03-30","DeliveryDate":"2026-04-14","Status":"received"},{"Id":397,"OrderNumber":"PO-0208","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":5500,"OrderDate":"2026-03-30","DeliveryDate":"2026-04-14","Status":"received"},{"Id":398,"OrderNumber":"PO-0208","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":3650,"OrderDate":"2026-03-30","DeliveryDate":"2026-04-13","Status":"received"},{"Id":399,"OrderNumber":"PO-0208","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":6500,"OrderDate":"2026-03-30","DeliveryDate":"2026-04-13","Status":"received"},{"Id":400,"OrderNumber":"PO-0208","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":1900,"OrderDate":"2026-03-30","DeliveryDate":"2026-04-15","Status":"received"},{"Id":401,"OrderNumber":"PO-0209","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":2550,"OrderDate":"2026-03-30","DeliveryDate":"2026-04-21","Status":"received"},{"Id":402,"OrderNumber":"PO-0209","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":2500,"OrderDate":"2026-03-30","DeliveryDate":"2026-04-22","Status":"received"},{"Id":403,"OrderNumber":"PO-0210","SupplierId":3,"ProductId":3,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-04-06","DeliveryDate":"2026-05-11","Status":"received"},{"Id":404,"OrderNumber":"PO-0210","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-04-06","DeliveryDate":"2026-05-11","Status":"received"},{"Id":405,"OrderNumber":"PO-0211","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":5000,"OrderDate":"2026-04-06","DeliveryDate":"2026-05-15","Status":"received"},{"Id":406,"OrderNumber":"PO-0212","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":3050,"OrderDate":"2026-04-13","DeliveryDate":"2026-05-27","Status":"received"},{"Id":407,"OrderNumber":"PO-0213","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":2750,"OrderDate":"2026-04-20","DeliveryDate":"2026-05-04","Status":"received"},{"Id":408,"OrderNumber":"PO-0214","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2500,"OrderDate":"2026-04-20","DeliveryDate":"2026-05-06","Status":"received"},{"Id":409,"OrderNumber":"PO-0215","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":6400,"OrderDate":"2026-04-20","DeliveryDate":"2026-05-15","Status":"received"},{"Id":410,"OrderNumber":"PO-0215","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":4250,"OrderDate":"2026-04-20","DeliveryDate":"2026-05-15","Status":"received"},{"Id":411,"OrderNumber":"PO-0215","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":1500,"OrderDate":"2026-04-20","DeliveryDate":"2026-05-11","Status":"received"},{"Id":412,"OrderNumber":"PO-0216","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":5650,"OrderDate":"2026-04-20","DeliveryDate":"2026-05-12","Status":"received"},{"Id":413,"OrderNumber":"PO-0216","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":3550,"OrderDate":"2026-04-20","DeliveryDate":"2026-05-11","Status":"received"},{"Id":414,"OrderNumber":"PO-0217","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2000,"OrderDate":"2026-04-27","DeliveryDate":"2026-06-02","Status":"received"},{"Id":415,"OrderNumber":"PO-0217","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":4500,"OrderDate":"2026-04-27","DeliveryDate":"2026-06-01","Status":"received"},{"Id":416,"OrderNumber":"PO-0218","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":2750,"OrderDate":"2026-04-27","DeliveryDate":"2026-05-18","Status":"received"},{"Id":417,"OrderNumber":"PO-0218","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3700,"OrderDate":"2026-04-27","DeliveryDate":"2026-05-22","Status":"received"},{"Id":418,"OrderNumber":"PO-0219","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":3700,"OrderDate":"2026-05-04","DeliveryDate":"2026-06-15","Status":"received"},{"Id":419,"OrderNumber":"PO-0219","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":5050,"OrderDate":"2026-05-04","DeliveryDate":"2026-06-19","Status":"received"},{"Id":420,"OrderNumber":"PO-0220","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":4150,"OrderDate":"2026-05-04","DeliveryDate":"2026-06-16","Status":"received"},{"Id":421,"OrderNumber":"PO-0220","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3700,"OrderDate":"2026-05-04","DeliveryDate":"2026-06-15","Status":"received"},{"Id":422,"OrderNumber":"PO-0220","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":3100,"OrderDate":"2026-05-04","DeliveryDate":"2026-06-19","Status":"received"},{"Id":423,"OrderNumber":"PO-0221","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":5000,"OrderDate":"2026-05-04","DeliveryDate":"2026-06-15","Status":"received"},{"Id":424,"OrderNumber":"PO-0221","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":4850,"OrderDate":"2026-05-04","DeliveryDate":"2026-06-16","Status":"received"},{"Id":425,"OrderNumber":"PO-0222","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":3200,"OrderDate":"2026-05-11","DeliveryDate":"2026-05-25","Status":"received"},{"Id":426,"OrderNumber":"PO-0222","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":6050,"OrderDate":"2026-05-11","DeliveryDate":"2026-05-25","Status":"received"},{"Id":427,"OrderNumber":"PO-0222","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1700,"OrderDate":"2026-05-11","DeliveryDate":"2026-05-26","Status":"received"},{"Id":428,"OrderNumber":"PO-0223","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":3150,"OrderDate":"2026-05-11","DeliveryDate":"2026-05-29","Status":"received"},{"Id":429,"OrderNumber":"PO-0224","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":2750,"OrderDate":"2026-05-11","DeliveryDate":"2026-06-01","Status":"received"},{"Id":430,"OrderNumber":"PO-0224","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":6250,"OrderDate":"2026-05-11","DeliveryDate":"2026-06-01","Status":"received"},{"Id":431,"OrderNumber":"PO-0224","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":2300,"OrderDate":"2026-05-11","DeliveryDate":"2026-06-02","Status":"received"},{"Id":432,"OrderNumber":"PO-0225","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":3500,"OrderDate":"2026-05-18","DeliveryDate":"2026-06-22","Status":"received"},{"Id":433,"OrderNumber":"PO-0226","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2750,"OrderDate":"2026-05-18","DeliveryDate":"2026-06-08","Status":"received"},{"Id":434,"OrderNumber":"PO-0226","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3350,"OrderDate":"2026-05-18","DeliveryDate":"2026-06-10","Status":"received"},{"Id":435,"OrderNumber":"PO-0226","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":4100,"OrderDate":"2026-05-18","DeliveryDate":"2026-06-09","Status":"received"},{"Id":436,"OrderNumber":"PO-0227","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":4100,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-06","Status":"received"},{"Id":437,"OrderNumber":"PO-0227","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":4800,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-10","Status":"received"},{"Id":438,"OrderNumber":"PO-0227","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":3800,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-10","Status":"received"},{"Id":439,"OrderNumber":"PO-0228","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":4600,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-06","Status":"received"},{"Id":440,"OrderNumber":"PO-0228","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":4000,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-06","Status":"received"},{"Id":441,"OrderNumber":"PO-0228","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":4400,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-08","Status":"received"},{"Id":442,"OrderNumber":"PO-0229","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2050,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-06","Status":"received"},{"Id":443,"OrderNumber":"PO-0230","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":3300,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-10","Status":"received"},{"Id":444,"OrderNumber":"PO-0230","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":4350,"OrderDate":"2026-05-25","DeliveryDate":"2026-07-06","Status":"received"},{"Id":445,"OrderNumber":"PO-0231","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3900,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-17","Status":"received"},{"Id":446,"OrderNumber":"PO-0231","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":3000,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-17","Status":"received"},{"Id":447,"OrderNumber":"PO-0232","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":3150,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-17","Status":"received"},{"Id":448,"OrderNumber":"PO-0232","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":4650,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-17","Status":"received"},{"Id":449,"OrderNumber":"PO-0232","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2850,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-15","Status":"received"},{"Id":450,"OrderNumber":"PO-0232","SupplierId":2,"ProductId":24,"WarehouseId":2,"Quantity":2950,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-15","Status":"received"},{"Id":451,"OrderNumber":"PO-0233","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":2850,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-23","Status":"received"},{"Id":452,"OrderNumber":"PO-0233","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":1850,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-24","Status":"received"},{"Id":453,"OrderNumber":"PO-0233","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":8050,"OrderDate":"2026-06-01","DeliveryDate":"2026-06-23","Status":"received"},{"Id":454,"OrderNumber":"PO-0234","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-06-08","DeliveryDate":"2026-07-13","Status":"received"},{"Id":455,"OrderNumber":"PO-0234","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-06-08","DeliveryDate":"2026-07-13","Status":"received"},{"Id":456,"OrderNumber":"PO-0235","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":4000,"OrderDate":"2026-06-08","DeliveryDate":"2026-07-13","Status":"received"},{"Id":457,"OrderNumber":"PO-0235","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":3000,"OrderDate":"2026-06-08","DeliveryDate":"2026-07-13","Status":"received"},{"Id":458,"OrderNumber":"PO-0235","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":4000,"OrderDate":"2026-06-08","DeliveryDate":"2026-07-13","Status":"received"},{"Id":459,"OrderNumber":"PO-0236","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":3700,"OrderDate":"2026-06-08","DeliveryDate":"2026-07-01","Status":"received"},{"Id":460,"OrderNumber":"PO-0237","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":5200,"OrderDate":"2026-06-15","DeliveryDate":"2026-07-27","Status":"received"},{"Id":461,"OrderNumber":"PO-0237","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":2950,"OrderDate":"2026-06-15","DeliveryDate":"2026-07-27","Status":"received"},{"Id":462,"OrderNumber":"PO-0238","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":6250,"OrderDate":"2026-06-22","DeliveryDate":"2026-07-06","Status":"received"},{"Id":463,"OrderNumber":"PO-0239","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2850,"OrderDate":"2026-06-22","DeliveryDate":"2026-07-06","Status":"received"},{"Id":464,"OrderNumber":"PO-0239","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":6300,"OrderDate":"2026-06-22","DeliveryDate":"2026-07-10","Status":"received"},{"Id":465,"OrderNumber":"PO-0240","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":5350,"OrderDate":"2026-06-22","DeliveryDate":"2026-07-13","Status":"received"},{"Id":466,"OrderNumber":"PO-0240","SupplierId":5,"ProductId":26,"WarehouseId":2,"Quantity":2450,"OrderDate":"2026-06-22","DeliveryDate":"2026-07-13","Status":"received"},{"Id":467,"OrderNumber":"PO-0241","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":3500,"OrderDate":"2026-06-29","DeliveryDate":"2026-08-04","Status":"received"},{"Id":468,"OrderNumber":"PO-0242","SupplierId":6,"ProductId":7,"WarehouseId":1,"Quantity":4150,"OrderDate":"2026-06-29","DeliveryDate":"2026-07-22","Status":"received"},{"Id":469,"OrderNumber":"PO-0243","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":2750,"OrderDate":"2026-06-29","DeliveryDate":"2026-07-20","Status":"received"},{"Id":470,"OrderNumber":"PO-0243","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3550,"OrderDate":"2026-06-29","DeliveryDate":"2026-07-20","Status":"received"},{"Id":471,"OrderNumber":"PO-0244","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2150,"OrderDate":"2026-07-06","DeliveryDate":"2026-08-19","Status":"received"},{"Id":472,"OrderNumber":"PO-0245","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":3750,"OrderDate":"2026-07-06","DeliveryDate":"2026-08-21","Status":"received"},{"Id":473,"OrderNumber":"PO-0245","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":4500,"OrderDate":"2026-07-06","DeliveryDate":"2026-08-18","Status":"received"},{"Id":474,"OrderNumber":"PO-0246","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":4100,"OrderDate":"2026-07-13","DeliveryDate":"2026-07-27","Status":"received"},{"Id":475,"OrderNumber":"PO-0247","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":3250,"OrderDate":"2026-07-13","DeliveryDate":"2026-07-29","Status":"received"},{"Id":476,"OrderNumber":"PO-0248","SupplierId":5,"ProductId":18,"WarehouseId":1,"Quantity":3800,"OrderDate":"2026-07-13","DeliveryDate":"2026-08-04","Status":"received"},{"Id":477,"OrderNumber":"PO-0248","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":8900,"OrderDate":"2026-07-13","DeliveryDate":"2026-08-07","Status":"received"},{"Id":478,"OrderNumber":"PO-0248","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":5700,"OrderDate":"2026-07-13","DeliveryDate":"2026-08-03","Status":"received"},{"Id":479,"OrderNumber":"PO-0248","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":2100,"OrderDate":"2026-07-13","DeliveryDate":"2026-08-05","Status":"received"},{"Id":480,"OrderNumber":"PO-0249","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":6350,"OrderDate":"2026-07-13","DeliveryDate":"2026-08-04","Status":"received"},{"Id":481,"OrderNumber":"PO-0249","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":4600,"OrderDate":"2026-07-13","DeliveryDate":"2026-08-07","Status":"received"},{"Id":482,"OrderNumber":"PO-0250","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2500,"OrderDate":"2026-07-20","DeliveryDate":"2026-08-24","Status":"received"},{"Id":483,"OrderNumber":"PO-0251","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":5050,"OrderDate":"2026-07-27","DeliveryDate":"2026-09-07","Status":"received"},{"Id":484,"OrderNumber":"PO-0251","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":5150,"OrderDate":"2026-07-27","DeliveryDate":"2026-09-09","Status":"received"},{"Id":485,"OrderNumber":"PO-0251","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":2650,"OrderDate":"2026-07-27","DeliveryDate":"2026-09-07","Status":"received"},{"Id":486,"OrderNumber":"PO-0252","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":5850,"OrderDate":"2026-07-27","DeliveryDate":"2026-09-07","Status":"received"},{"Id":487,"OrderNumber":"PO-0252","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":4550,"OrderDate":"2026-07-27","DeliveryDate":"2026-09-07","Status":"received"},{"Id":488,"OrderNumber":"PO-0253","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":2700,"OrderDate":"2026-07-27","DeliveryDate":"2026-09-07","Status":"received"},{"Id":489,"OrderNumber":"PO-0254","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":4050,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-17","Status":"received"},{"Id":490,"OrderNumber":"PO-0254","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":5750,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-17","Status":"received"},{"Id":491,"OrderNumber":"PO-0254","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":2300,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-21","Status":"received"},{"Id":492,"OrderNumber":"PO-0255","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2900,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-17","Status":"received"},{"Id":493,"OrderNumber":"PO-0256","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":2900,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-24","Status":"received"},{"Id":494,"OrderNumber":"PO-0256","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":2050,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-25","Status":"received"},{"Id":495,"OrderNumber":"PO-0256","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":6250,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-24","Status":"received"},{"Id":496,"OrderNumber":"PO-0257","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":3250,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-28","Status":"received"},{"Id":497,"OrderNumber":"PO-0257","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":2200,"OrderDate":"2026-08-03","DeliveryDate":"2026-08-24","Status":"received"},{"Id":498,"OrderNumber":"PO-0258","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-08-10","DeliveryDate":"2026-09-18","Status":"received"},{"Id":499,"OrderNumber":"PO-0258","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":3000,"OrderDate":"2026-08-10","DeliveryDate":"2026-09-14","Status":"received"},{"Id":500,"OrderNumber":"PO-0259","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":3500,"OrderDate":"2026-08-10","DeliveryDate":"2026-09-16","Status":"received"},{"Id":501,"OrderNumber":"PO-0259","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":2500,"OrderDate":"2026-08-10","DeliveryDate":"2026-09-15","Status":"received"},{"Id":502,"OrderNumber":"PO-0260","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":5550,"OrderDate":"2026-08-17","DeliveryDate":"2026-09-30","Status":"received"},{"Id":503,"OrderNumber":"PO-0260","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":6500,"OrderDate":"2026-08-17","DeliveryDate":"2026-09-30","Status":"received"},{"Id":504,"OrderNumber":"PO-0261","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":4650,"OrderDate":"2026-08-17","DeliveryDate":"2026-09-30","Status":"received"},{"Id":505,"OrderNumber":"PO-0261","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":3550,"OrderDate":"2026-08-17","DeliveryDate":"2026-10-02","Status":"received"},{"Id":506,"OrderNumber":"PO-0261","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":5350,"OrderDate":"2026-08-17","DeliveryDate":"2026-10-02","Status":"received"},{"Id":507,"OrderNumber":"PO-0262","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2900,"OrderDate":"2026-08-17","DeliveryDate":"2026-09-28","Status":"received"},{"Id":508,"OrderNumber":"PO-0263","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":3600,"OrderDate":"2026-08-17","DeliveryDate":"2026-09-28","Status":"received"},{"Id":509,"OrderNumber":"PO-0263","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":5750,"OrderDate":"2026-08-17","DeliveryDate":"2026-09-28","Status":"received"},{"Id":510,"OrderNumber":"PO-0264","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3300,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-07","Status":"received"},{"Id":511,"OrderNumber":"PO-0264","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":3100,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-11","Status":"received"},{"Id":512,"OrderNumber":"PO-0265","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2200,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-07","Status":"received"},{"Id":513,"OrderNumber":"PO-0265","SupplierId":2,"ProductId":21,"WarehouseId":2,"Quantity":6650,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-11","Status":"received"},{"Id":514,"OrderNumber":"PO-0265","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2850,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-08","Status":"received"},{"Id":515,"OrderNumber":"PO-0265","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":1800,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-09","Status":"received"},{"Id":516,"OrderNumber":"PO-0266","SupplierId":5,"ProductId":21,"WarehouseId":1,"Quantity":4750,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-18","Status":"received"},{"Id":517,"OrderNumber":"PO-0267","SupplierId":5,"ProductId":24,"WarehouseId":2,"Quantity":2800,"OrderDate":"2026-08-24","DeliveryDate":"2026-09-14","Status":"received"},{"Id":518,"OrderNumber":"PO-0268","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":3500,"OrderDate":"2026-08-31","DeliveryDate":"2026-10-05","Status":"received"},{"Id":519,"OrderNumber":"PO-0269","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":5000,"OrderDate":"2026-08-31","DeliveryDate":"2026-10-07","Status":"received"},{"Id":520,"OrderNumber":"PO-0269","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":4500,"OrderDate":"2026-08-31","DeliveryDate":"2026-10-05","Status":"received"},{"Id":521,"OrderNumber":"PO-0270","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":2400,"OrderDate":"2026-09-07","DeliveryDate":"2026-10-19","Status":"received"},{"Id":522,"OrderNumber":"PO-0271","SupplierId":4,"ProductId":3,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-09-07","DeliveryDate":"2026-10-23","Status":"received"},{"Id":523,"OrderNumber":"PO-0271","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":3850,"OrderDate":"2026-09-07","DeliveryDate":"2026-10-23","Status":"received"},{"Id":524,"OrderNumber":"PO-0272","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":2950,"OrderDate":"2026-09-07","DeliveryDate":"2026-10-19","Status":"received"},{"Id":525,"OrderNumber":"PO-0273","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":2800,"OrderDate":"2026-09-14","DeliveryDate":"2026-09-30","Status":"received"},{"Id":526,"OrderNumber":"PO-0273","SupplierId":2,"ProductId":10,"WarehouseId":2,"Quantity":5500,"OrderDate":"2026-09-14","DeliveryDate":"2026-09-29","Status":"received"},{"Id":527,"OrderNumber":"PO-0274","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":7300,"OrderDate":"2026-09-14","DeliveryDate":"2026-10-05","Status":"received"},{"Id":528,"OrderNumber":"PO-0275","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":2000,"OrderDate":"2026-09-21","DeliveryDate":"2026-10-30","Status":"received"},{"Id":529,"OrderNumber":"PO-0276","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":4500,"OrderDate":"2026-09-21","DeliveryDate":"2026-10-12","Status":"received"},{"Id":530,"OrderNumber":"PO-0277","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":3750,"OrderDate":"2026-09-21","DeliveryDate":"2026-10-12","Status":"received"},{"Id":531,"OrderNumber":"PO-0278","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":3450,"OrderDate":"2026-09-28","DeliveryDate":"2026-11-10","Status":"received"},{"Id":532,"OrderNumber":"PO-0278","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":4850,"OrderDate":"2026-09-28","DeliveryDate":"2026-11-10","Status":"received"},{"Id":533,"OrderNumber":"PO-0278","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":3450,"OrderDate":"2026-09-28","DeliveryDate":"2026-11-10","Status":"received"},{"Id":534,"OrderNumber":"PO-0279","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":4350,"OrderDate":"2026-09-28","DeliveryDate":"2026-11-09","Status":"received"},{"Id":535,"OrderNumber":"PO-0279","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3600,"OrderDate":"2026-09-28","DeliveryDate":"2026-11-10","Status":"received"},{"Id":536,"OrderNumber":"PO-0280","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":5950,"OrderDate":"2026-09-28","DeliveryDate":"2026-11-13","Status":"received"},{"Id":537,"OrderNumber":"PO-0281","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":3500,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-21","Status":"received"},{"Id":538,"OrderNumber":"PO-0281","SupplierId":2,"ProductId":9,"WarehouseId":1,"Quantity":3200,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-19","Status":"received"},{"Id":539,"OrderNumber":"PO-0282","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2800,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-19","Status":"received"},{"Id":540,"OrderNumber":"PO-0283","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":2600,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-26","Status":"received"},{"Id":541,"OrderNumber":"PO-0283","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":8150,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-26","Status":"received"},{"Id":542,"OrderNumber":"PO-0283","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":2000,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-28","Status":"received"},{"Id":543,"OrderNumber":"PO-0283","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":6300,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-27","Status":"received"},{"Id":544,"OrderNumber":"PO-0283","SupplierId":5,"ProductId":27,"WarehouseId":1,"Quantity":5300,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-30","Status":"received"},{"Id":545,"OrderNumber":"PO-0283","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":2300,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-26","Status":"received"},{"Id":546,"OrderNumber":"PO-0284","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":9000,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-26","Status":"received"},{"Id":547,"OrderNumber":"PO-0284","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":5150,"OrderDate":"2026-10-05","DeliveryDate":"2026-10-30","Status":"received"},{"Id":548,"OrderNumber":"PO-0285","SupplierId":3,"ProductId":5,"WarehouseId":1,"Quantity":3000,"OrderDate":"2026-10-12","DeliveryDate":"2026-11-16","Status":"received"},{"Id":549,"OrderNumber":"PO-0286","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2350,"OrderDate":"2026-10-12","DeliveryDate":"2026-11-03","Status":"received"},{"Id":550,"OrderNumber":"PO-0287","SupplierId":1,"ProductId":15,"WarehouseId":1,"Quantity":3550,"OrderDate":"2026-10-19","DeliveryDate":"2026-12-02","Status":"received"},{"Id":551,"OrderNumber":"PO-0288","SupplierId":4,"ProductId":19,"WarehouseId":1,"Quantity":2200,"OrderDate":"2026-10-19","DeliveryDate":"2026-12-04","Status":"received"},{"Id":552,"OrderNumber":"PO-0289","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":3150,"OrderDate":"2026-10-19","DeliveryDate":"2026-12-02","Status":"received"},{"Id":553,"OrderNumber":"PO-0289","SupplierId":4,"ProductId":6,"WarehouseId":2,"Quantity":3650,"OrderDate":"2026-10-19","DeliveryDate":"2026-12-01","Status":"received"},{"Id":554,"OrderNumber":"PO-0290","SupplierId":2,"ProductId":10,"WarehouseId":1,"Quantity":5400,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-11","Status":"received"},{"Id":555,"OrderNumber":"PO-0290","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":5000,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-11","Status":"received"},{"Id":556,"OrderNumber":"PO-0290","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":2350,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-09","Status":"received"},{"Id":557,"OrderNumber":"PO-0291","SupplierId":2,"ProductId":8,"WarehouseId":2,"Quantity":2300,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-09","Status":"received"},{"Id":558,"OrderNumber":"PO-0291","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":1850,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-13","Status":"received"},{"Id":559,"OrderNumber":"PO-0292","SupplierId":5,"ProductId":16,"WarehouseId":2,"Quantity":3500,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-18","Status":"received"},{"Id":560,"OrderNumber":"PO-0292","SupplierId":5,"ProductId":21,"WarehouseId":2,"Quantity":4900,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-17","Status":"received"},{"Id":561,"OrderNumber":"PO-0292","SupplierId":5,"ProductId":24,"WarehouseId":2,"Quantity":2000,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-17","Status":"received"},{"Id":562,"OrderNumber":"PO-0292","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":2000,"OrderDate":"2026-10-26","DeliveryDate":"2026-11-18","Status":"received"},{"Id":563,"OrderNumber":"PO-0293","SupplierId":3,"ProductId":4,"WarehouseId":1,"Quantity":5500,"OrderDate":"2026-11-02","DeliveryDate":"2026-12-07","Status":"received"},{"Id":564,"OrderNumber":"PO-0293","SupplierId":3,"ProductId":30,"WarehouseId":1,"Quantity":3500,"OrderDate":"2026-11-02","DeliveryDate":"2026-12-11","Status":"received"},{"Id":565,"OrderNumber":"PO-0294","SupplierId":3,"ProductId":4,"WarehouseId":2,"Quantity":4000,"OrderDate":"2026-11-02","DeliveryDate":"2026-12-07","Status":"received"},{"Id":566,"OrderNumber":"PO-0294","SupplierId":3,"ProductId":5,"WarehouseId":2,"Quantity":4000,"OrderDate":"2026-11-02","DeliveryDate":"2026-12-07","Status":"received"},{"Id":567,"OrderNumber":"PO-0294","SupplierId":3,"ProductId":28,"WarehouseId":2,"Quantity":3000,"OrderDate":"2026-11-02","DeliveryDate":"2026-12-07","Status":"received"},{"Id":568,"OrderNumber":"PO-0295","SupplierId":6,"ProductId":18,"WarehouseId":2,"Quantity":3700,"OrderDate":"2026-11-02","DeliveryDate":"2026-11-23","Status":"received"},{"Id":569,"OrderNumber":"PO-0296","SupplierId":1,"ProductId":2,"WarehouseId":1,"Quantity":5900,"OrderDate":"2026-11-09","DeliveryDate":"2026-12-23","Status":"received"},{"Id":570,"OrderNumber":"PO-0296","SupplierId":1,"ProductId":13,"WarehouseId":1,"Quantity":6800,"OrderDate":"2026-11-09","DeliveryDate":"2026-12-21","Status":"received"},{"Id":571,"OrderNumber":"PO-0297","SupplierId":1,"ProductId":1,"WarehouseId":2,"Quantity":4200,"OrderDate":"2026-11-09","DeliveryDate":"2026-12-21","Status":"received"},{"Id":572,"OrderNumber":"PO-0297","SupplierId":1,"ProductId":7,"WarehouseId":2,"Quantity":3650,"OrderDate":"2026-11-09","DeliveryDate":"2026-12-21","Status":"received"},{"Id":573,"OrderNumber":"PO-0297","SupplierId":1,"ProductId":13,"WarehouseId":2,"Quantity":5300,"OrderDate":"2026-11-09","DeliveryDate":"2026-12-21","Status":"received"},{"Id":574,"OrderNumber":"PO-0298","SupplierId":4,"ProductId":19,"WarehouseId":2,"Quantity":2050,"OrderDate":"2026-11-09","DeliveryDate":"2026-12-22","Status":"received"},{"Id":575,"OrderNumber":"PO-0298","SupplierId":4,"ProductId":20,"WarehouseId":2,"Quantity":5250,"OrderDate":"2026-11-09","DeliveryDate":"2026-12-25","Status":"received"},{"Id":576,"OrderNumber":"PO-0299","SupplierId":2,"ProductId":12,"WarehouseId":1,"Quantity":3450,"OrderDate":"2026-11-16","DeliveryDate":"2026-12-04","Status":"received"},{"Id":577,"OrderNumber":"PO-0299","SupplierId":2,"ProductId":23,"WarehouseId":1,"Quantity":3100,"OrderDate":"2026-11-16","DeliveryDate":"2026-11-30","Status":"received"},{"Id":578,"OrderNumber":"PO-0300","SupplierId":2,"ProductId":23,"WarehouseId":2,"Quantity":2700,"OrderDate":"2026-11-16","DeliveryDate":"2026-11-30","Status":"received"},{"Id":579,"OrderNumber":"PO-0301","SupplierId":5,"ProductId":22,"WarehouseId":2,"Quantity":5800,"OrderDate":"2026-11-16","DeliveryDate":"2026-12-09","Status":"received"},{"Id":580,"OrderNumber":"PO-0302","SupplierId":3,"ProductId":30,"WarehouseId":2,"Quantity":4000,"OrderDate":"2026-11-23","DeliveryDate":"2026-12-28","Status":"received"},{"Id":581,"OrderNumber":"PO-0303","SupplierId":6,"ProductId":11,"WarehouseId":2,"Quantity":2950,"OrderDate":"2026-11-23","DeliveryDate":"2026-12-15","Status":"received"},{"Id":582,"OrderNumber":"PO-0303","SupplierId":6,"ProductId":17,"WarehouseId":2,"Quantity":2800,"OrderDate":"2026-11-23","DeliveryDate":"2026-12-18","Status":"received"},{"Id":583,"OrderNumber":"PO-0304","SupplierId":1,"ProductId":1,"WarehouseId":1,"Quantity":3450,"OrderDate":"2026-11-30","DeliveryDate":"2027-01-11","Status":"open"},{"Id":584,"OrderNumber":"PO-0304","SupplierId":1,"ProductId":7,"WarehouseId":1,"Quantity":3350,"OrderDate":"2026-11-30","DeliveryDate":"2027-01-11","Status":"open"},{"Id":585,"OrderNumber":"PO-0304","SupplierId":1,"ProductId":14,"WarehouseId":1,"Quantity":3700,"OrderDate":"2026-11-30","DeliveryDate":"2027-01-11","Status":"open"},{"Id":586,"OrderNumber":"PO-0305","SupplierId":1,"ProductId":14,"WarehouseId":2,"Quantity":3500,"OrderDate":"2026-11-30","DeliveryDate":"2027-01-11","Status":"open"},{"Id":587,"OrderNumber":"PO-0305","SupplierId":1,"ProductId":15,"WarehouseId":2,"Quantity":3100,"OrderDate":"2026-11-30","DeliveryDate":"2027-01-11","Status":"open"},{"Id":588,"OrderNumber":"PO-0306","SupplierId":4,"ProductId":3,"WarehouseId":1,"Quantity":4250,"OrderDate":"2026-11-30","DeliveryDate":"2027-01-11","Status":"open"},{"Id":589,"OrderNumber":"PO-0306","SupplierId":4,"ProductId":6,"WarehouseId":1,"Quantity":4450,"OrderDate":"2026-11-30","DeliveryDate":"2027-01-11","Status":"open"},{"Id":590,"OrderNumber":"PO-0307","SupplierId":2,"ProductId":8,"WarehouseId":1,"Quantity":2550,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-22","Status":"received"},{"Id":591,"OrderNumber":"PO-0308","SupplierId":2,"ProductId":9,"WarehouseId":2,"Quantity":3450,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-25","Status":"received"},{"Id":592,"OrderNumber":"PO-0308","SupplierId":2,"ProductId":12,"WarehouseId":2,"Quantity":2750,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-21","Status":"received"},{"Id":593,"OrderNumber":"PO-0309","SupplierId":5,"ProductId":16,"WarehouseId":1,"Quantity":2800,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-28","Status":"received"},{"Id":594,"OrderNumber":"PO-0309","SupplierId":5,"ProductId":22,"WarehouseId":1,"Quantity":6600,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-30","Status":"received"},{"Id":595,"OrderNumber":"PO-0309","SupplierId":5,"ProductId":29,"WarehouseId":1,"Quantity":1550,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-29","Status":"received"},{"Id":596,"OrderNumber":"PO-0310","SupplierId":5,"ProductId":10,"WarehouseId":2,"Quantity":5550,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-30","Status":"received"},{"Id":597,"OrderNumber":"PO-0310","SupplierId":5,"ProductId":25,"WarehouseId":2,"Quantity":6700,"OrderDate":"2026-12-07","DeliveryDate":"2026-12-28","Status":"received"},{"Id":598,"OrderNumber":"PO-0311","SupplierId":3,"ProductId":9,"WarehouseId":1,"Quantity":4000,"OrderDate":"2026-12-14","DeliveryDate":"2027-01-18","Status":"open"},{"Id":599,"OrderNumber":"PO-0311","SupplierId":3,"ProductId":28,"WarehouseId":1,"Quantity":3000,"OrderDate":"2026-12-14","DeliveryDate":"2027-01-18","Status":"open"},{"Id":600,"OrderNumber":"PO-0312","SupplierId":6,"ProductId":11,"WarehouseId":1,"Quantity":2250,"OrderDate":"2026-12-14","DeliveryDate":"2027-01-04","Status":"open"},{"Id":601,"OrderNumber":"PO-0312","SupplierId":6,"ProductId":17,"WarehouseId":1,"Quantity":3250,"OrderDate":"2026-12-14","DeliveryDate":"2027-01-04","Status":"open"},{"Id":602,"OrderNumber":"PO-0312","SupplierId":6,"ProductId":18,"WarehouseId":1,"Quantity":6100,"OrderDate":"2026-12-14","DeliveryDate":"2027-01-04","Status":"open"},{"Id":603,"OrderNumber":"PO-0313","SupplierId":1,"ProductId":2,"WarehouseId":2,"Quantity":5600,"OrderDate":"2026-12-21","DeliveryDate":"2027-02-01","Status":"open"},{"Id":604,"OrderNumber":"PO-0314","SupplierId":4,"ProductId":20,"WarehouseId":1,"Quantity":6450,"OrderDate":"2026-12-21","DeliveryDate":"2027-02-01","Status":"open"},{"Id":605,"OrderNumber":"PO-0315","SupplierId":4,"ProductId":3,"WarehouseId":2,"Quantity":2450,"OrderDate":"2026-12-21","DeliveryDate":"2027-02-01","Status":"open"},{"Id":606,"OrderNumber":"PO-0316","SupplierId":2,"ProductId":21,"WarehouseId":1,"Quantity":4800,"OrderDate":"2026-12-28","DeliveryDate":"2027-01-11","Status":"open"},{"Id":607,"OrderNumber":"PO-0316","SupplierId":2,"ProductId":26,"WarehouseId":1,"Quantity":1900,"OrderDate":"2026-12-28","DeliveryDate":"2027-01-11","Status":"open"},{"Id":608,"OrderNumber":"PO-0317","SupplierId":2,"ProductId":26,"WarehouseId":2,"Quantity":1800,"OrderDate":"2026-12-28","DeliveryDate":"2027-01-11","Status":"open"},{"Id":609,"OrderNumber":"PO-0318","SupplierId":5,"ProductId":24,"WarehouseId":1,"Quantity":2550,"OrderDate":"2026-12-28","DeliveryDate":"2027-01-18","Status":"open"},{"Id":610,"OrderNumber":"PO-0318","SupplierId":5,"ProductId":25,"WarehouseId":1,"Quantity":8850,"OrderDate":"2026-12-28","DeliveryDate":"2027-01-18","Status":"open"},{"Id":611,"OrderNumber":"PO-0319","SupplierId":5,"ProductId":27,"WarehouseId":2,"Quantity":4950,"OrderDate":"2026-12-28","DeliveryDate":"2027-01-18","Status":"open"},{"Id":612,"OrderNumber":"PO-0319","SupplierId":5,"ProductId":29,"WarehouseId":2,"Quantity":1600,"OrderDate":"2026-12-28","DeliveryDate":"2027-01-18","Status":"open"}]},"Retailer":{"columns":["Id","Name","WarehouseId"],"rows":[{"Id":1,"Name":"Nordkorba","WarehouseId":1},{"Id":2,"Name":"Frischwella","WarehouseId":1},{"Id":3,"Name":"Drogarina","WarehouseId":1},{"Id":4,"Name":"Vendimora","WarehouseId":2},{"Id":5,"Name":"Koopelio","WarehouseId":2}]},"Settings":{"columns":["PlanningStart","PlanningWeeks"],"rows":[{"PlanningStart":"2027-01-04","PlanningWeeks":13}]},"Stock":{"columns":["ProductId","WarehouseId","Quantity"],"rows":[{"ProductId":1,"WarehouseId":1,"Quantity":603},{"ProductId":1,"WarehouseId":2,"Quantity":2118},{"ProductId":2,"WarehouseId":1,"Quantity":3135},{"ProductId":2,"WarehouseId":2,"Quantity":887},{"ProductId":3,"WarehouseId":1,"Quantity":395},{"ProductId":3,"WarehouseId":2,"Quantity":534},{"ProductId":4,"WarehouseId":1,"Quantity":2455},{"ProductId":4,"WarehouseId":2,"Quantity":2483},{"ProductId":5,"WarehouseId":1,"Quantity":1613},{"ProductId":5,"WarehouseId":2,"Quantity":1886},{"ProductId":6,"WarehouseId":1,"Quantity":522},{"ProductId":6,"WarehouseId":2,"Quantity":2875},{"ProductId":7,"WarehouseId":1,"Quantity":629},{"ProductId":7,"WarehouseId":2,"Quantity":1029},{"ProductId":8,"WarehouseId":1,"Quantity":926},{"ProductId":8,"WarehouseId":2,"Quantity":905},{"ProductId":9,"WarehouseId":1,"Quantity":1067},{"ProductId":9,"WarehouseId":2,"Quantity":961},{"ProductId":10,"WarehouseId":1,"Quantity":1601},{"ProductId":10,"WarehouseId":2,"Quantity":1023},{"ProductId":11,"WarehouseId":1,"Quantity":279},{"ProductId":11,"WarehouseId":2,"Quantity":1018},{"ProductId":12,"WarehouseId":1,"Quantity":1040},{"ProductId":12,"WarehouseId":2,"Quantity":980},{"ProductId":13,"WarehouseId":1,"Quantity":2846},{"ProductId":13,"WarehouseId":2,"Quantity":3023},{"ProductId":14,"WarehouseId":1,"Quantity":476},{"ProductId":14,"WarehouseId":2,"Quantity":730},{"ProductId":15,"WarehouseId":1,"Quantity":1934},{"ProductId":15,"WarehouseId":2,"Quantity":288},{"ProductId":16,"WarehouseId":1,"Quantity":1181},{"ProductId":16,"WarehouseId":2,"Quantity":948},{"ProductId":17,"WarehouseId":1,"Quantity":546},{"ProductId":17,"WarehouseId":2,"Quantity":1186},{"ProductId":18,"WarehouseId":1,"Quantity":814},{"ProductId":18,"WarehouseId":2,"Quantity":1501},{"ProductId":19,"WarehouseId":1,"Quantity":673},{"ProductId":19,"WarehouseId":2,"Quantity":807},{"ProductId":20,"WarehouseId":1,"Quantity":575},{"ProductId":20,"WarehouseId":2,"Quantity":3021},{"ProductId":21,"WarehouseId":1,"Quantity":782},{"ProductId":21,"WarehouseId":2,"Quantity":1968},{"ProductId":22,"WarehouseId":1,"Quantity":2733},{"ProductId":22,"WarehouseId":2,"Quantity":2698},{"ProductId":23,"WarehouseId":1,"Quantity":846},{"ProductId":23,"WarehouseId":2,"Quantity":608},{"ProductId":24,"WarehouseId":1,"Quantity":769},{"ProductId":24,"WarehouseId":2,"Quantity":695},{"ProductId":25,"WarehouseId":1,"Quantity":1105},{"ProductId":25,"WarehouseId":2,"Quantity":3204},{"ProductId":26,"WarehouseId":1,"Quantity":328},{"ProductId":26,"WarehouseId":2,"Quantity":389},{"ProductId":27,"WarehouseId":1,"Quantity":2012},{"ProductId":27,"WarehouseId":2,"Quantity":502},{"ProductId":28,"WarehouseId":1,"Quantity":283},{"ProductId":28,"WarehouseId":2,"Quantity":1366},{"ProductId":29,"WarehouseId":1,"Quantity":830},{"ProductId":29,"WarehouseId":2,"Quantity":201},{"ProductId":30,"WarehouseId":1,"Quantity":1514},{"ProductId":30,"WarehouseId":2,"Quantity":1156}]},"Supplier":{"columns":["Id","Name","Country","OrderCost"],"rows":[{"Id":1,"Name":"Lotavana Foods","Country":"Thailand","OrderCost":320.0},{"Id":2,"Name":"Brenkhof Produktion","Country":"Germany","OrderCost":60.0},{"Id":3,"Name":"Mekoralis Trading","Country":null,"OrderCost":300.0},{"Id":4,"Name":"Siamelle Naturals","Country":"TH","OrderCost":280.0},{"Id":5,"Name":"Wiszelka Partners","Country":"Poland","OrderCost":80.0},{"Id":6,"Name":"Castorella Alimentos","Country":"Spain","OrderCost":110.0}]},"Supplier_Product":{"columns":["SupplierId","ProductId","Price","LeadTimeWeeks","MinOrderQuantity"],"rows":[{"SupplierId":1,"ProductId":1,"Price":1.6,"LeadTimeWeeks":6,"MinOrderQuantity":800},{"SupplierId":1,"ProductId":2,"Price":1.75,"LeadTimeWeeks":6,"MinOrderQuantity":500},{"SupplierId":1,"ProductId":5,"Price":1.16,"LeadTimeWeeks":6,"MinOrderQuantity":300},{"SupplierId":1,"ProductId":7,"Price":1.4,"LeadTimeWeeks":6,"MinOrderQuantity":400},{"SupplierId":1,"ProductId":13,"Price":2.1,"LeadTimeWeeks":6,"MinOrderQuantity":300},{"SupplierId":1,"ProductId":14,"Price":1.35,"LeadTimeWeeks":6,"MinOrderQuantity":600},{"SupplierId":1,"ProductId":15,"Price":1.9,"LeadTimeWeeks":6,"MinOrderQuantity":600},{"SupplierId":2,"ProductId":8,"Price":1.15,"LeadTimeWeeks":2,"MinOrderQuantity":150},{"SupplierId":2,"ProductId":9,"Price":0.95,"LeadTimeWeeks":2,"MinOrderQuantity":650},{"SupplierId":2,"ProductId":10,"Price":1.25,"LeadTimeWeeks":2,"MinOrderQuantity":900},{"SupplierId":2,"ProductId":12,"Price":1.5,"LeadTimeWeeks":2,"MinOrderQuantity":650},{"SupplierId":2,"ProductId":14,"Price":1.44,"LeadTimeWeeks":2,"MinOrderQuantity":400},{"SupplierId":2,"ProductId":19,"Price":2.5,"LeadTimeWeeks":2,"MinOrderQuantity":250},{"SupplierId":2,"ProductId":21,"Price":2.6,"LeadTimeWeeks":2,"MinOrderQuantity":1100},{"SupplierId":2,"ProductId":23,"Price":1.25,"LeadTimeWeeks":2,"MinOrderQuantity":150},{"SupplierId":2,"ProductId":24,"Price":2.19,"LeadTimeWeeks":2,"MinOrderQuantity":250},{"SupplierId":2,"ProductId":26,"Price":3.8,"LeadTimeWeeks":2,"MinOrderQuantity":350},{"SupplierId":3,"ProductId":1,"Price":1.8,"LeadTimeWeeks":5,"MinOrderQuantity":600},{"SupplierId":3,"ProductId":3,"Price":1.3,"LeadTimeWeeks":5,"MinOrderQuantity":350},{"SupplierId":3,"ProductId":4,"Price":3.4,"LeadTimeWeeks":5,"MinOrderQuantity":850},{"SupplierId":3,"ProductId":5,"Price":1.1,"LeadTimeWeeks":5,"MinOrderQuantity":550},{"SupplierId":3,"ProductId":9,"Price":1.04,"LeadTimeWeeks":5,"MinOrderQuantity":500},{"SupplierId":3,"ProductId":13,"Price":2.21,"LeadTimeWeeks":5,"MinOrderQuantity":1050},{"SupplierId":3,"ProductId":28,"Price":1.15,"LeadTimeWeeks":5,"MinOrderQuantity":150},{"SupplierId":3,"ProductId":30,"Price":1.6,"LeadTimeWeeks":5,"MinOrderQuantity":200},{"SupplierId":4,"ProductId":3,"Price":1.2,"LeadTimeWeeks":6,"MinOrderQuantity":200},{"SupplierId":4,"ProductId":6,"Price":1.3,"LeadTimeWeeks":6,"MinOrderQuantity":800},{"SupplierId":4,"ProductId":19,"Price":2.2,"LeadTimeWeeks":6,"MinOrderQuantity":500},{"SupplierId":4,"ProductId":20,"Price":2.35,"LeadTimeWeeks":6,"MinOrderQuantity":300},{"SupplierId":5,"ProductId":10,"Price":1.44,"LeadTimeWeeks":3,"MinOrderQuantity":450},{"SupplierId":5,"ProductId":16,"Price":2.3,"LeadTimeWeeks":3,"MinOrderQuantity":350},{"SupplierId":5,"ProductId":18,"Price":1.1,"LeadTimeWeeks":3,"MinOrderQuantity":1000},{"SupplierId":5,"ProductId":21,"Price":2.79,"LeadTimeWeeks":null,"MinOrderQuantity":550},{"SupplierId":5,"ProductId":22,"Price":1.45,"LeadTimeWeeks":3,"MinOrderQuantity":1400},{"SupplierId":5,"ProductId":24,"Price":1.95,"LeadTimeWeeks":3,"MinOrderQuantity":500},{"SupplierId":5,"ProductId":25,"Price":1.3,"LeadTimeWeeks":3,"MinOrderQuantity":1100},{"SupplierId":5,"ProductId":26,"Price":4.35,"LeadTimeWeeks":3,"MinOrderQuantity":350},{"SupplierId":5,"ProductId":27,"Price":1.7,"LeadTimeWeeks":3,"MinOrderQuantity":450},{"SupplierId":5,"ProductId":29,"Price":2.05,"LeadTimeWeeks":3,"MinOrderQuantity":400},{"SupplierId":5,"ProductId":30,"Price":1.72,"LeadTimeWeeks":3,"MinOrderQuantity":700},{"SupplierId":6,"ProductId":7,"Price":1.54,"LeadTimeWeeks":3,"MinOrderQuantity":750},{"SupplierId":6,"ProductId":11,"Price":0.8,"LeadTimeWeeks":3,"MinOrderQuantity":600},{"SupplierId":6,"ProductId":17,"Price":4.6,"LeadTimeWeeks":3,"MinOrderQuantity":400},{"SupplierId":6,"ProductId":18,"Price":1.05,"LeadTimeWeeks":3,"MinOrderQuantity":500},{"SupplierId":6,"ProductId":27,"Price":195.0,"LeadTimeWeeks":3,"MinOrderQuantity":250}]},"Warehouse":{"columns":["Id","Name","Capacity"],"rows":[{"Id":1,"Name":"Hamburg","Capacity":86000},{"Id":2,"Name":"Munich","Capacity":81000}]}}
```

## Challenge-provided bonus track descriptions

### `bonus/a_planner_changes/README.md`

# Bonus Track A: Find the Rules Nobody Wrote Down

Planners often do not state a rule. They only change or reject the software's suggestions, week after week. `suggestion_log.csv` is the log of two years of suggestions and what the planners did with them.

## The log

One row is one suggested order line.

| Column | Meaning |
|---|---|
| `SuggestionId` | Number of the suggestion |
| `SuggestedOrderDate` | The Monday of the week in which the software suggested to place the order |
| `SupplierId`, `ProductId`, `WarehouseId` | As in `db.sqlite` |
| `SuggestedQuantity` | Units that the software suggested |
| `PlannerAction` | `accepted`, `changed` or `rejected` |
| `FinalQuantity` | Units that the planner ordered. Empty for a rejected suggestion. |
| `PurchaseOrderId` | The row in `Purchase_Order` that came from this suggestion. Empty for a rejected suggestion. |
| `Comment` | A note of the planner. Most rows have none. |

## What your system should do

1. Find patterns in the changes, for example "planners never order more than 5,000 units of one product for the warehouse in Munich in one week".
2. Propose each pattern as a new rule, with the evidence: how many rows support it, and how many speak against it.
3. Let the planner approve or reject each proposal. Never activate a rule that the system found by itself without approval.

Not every change is a pattern. Some changes are one-time decisions, and a good system does not turn them into rules.

The bonus tracks are not part of the automatic final test. Show your bonus track in the demo.


### `bonus/b_external_signal/README.md`

# Bonus Track B: From an External Signal to a New Rule

Some rules start outside the company. This folder gives you a small, fixed world for that, so you do not depend on live sources.

## Content

| Folder | Content |
|---|---|
| `news/` | Six news items from the first week of January 2027. Not all of them matter for this company. |
| `supplier_replies/` | One prepared reply from each of the six suppliers. |

## What your system should do

1. Read the news and decide which items are a risk for this company's purchase plan. Warn the planner and say why.
2. Draft inquiries to the suppliers who could help. Show the drafts to the planner. Do not send emails to real addresses.
3. Instead of waiting for an answer, read the supplier's prepared reply from `supplier_replies/`.
4. Find the constraints in the replies, for example a maximum quantity, a new price or a new product. Propose them as rules, and let the planner approve each one.

A reply can also contain nothing useful. A good system notices that too.

You may use real sources in addition to this folder. The bonus tracks are not part of the automatic final test. Show your bonus track in the demo.


### `bonus/b_external_signal/news/2027-01-04_cocoa_record.md`

```text
# Cocoa price reaches a new record

*Commodity Daily, 4 January 2027*

LONDON. The price of cocoa futures reached a new record on the first trading day of the year. Dealers name the weak harvest in West Africa and low stocks in the ports as the reasons.

Chocolate makers have started to reduce bar sizes and to use more nuts and fillings. Analysts do not expect lower prices before the mid-crop arrives in the spring.

```

### `bonus/b_external_signal/news/2027-01-05_packaging_regulation.md`

```text
# EU agrees on new packaging rules from 2030

*Europa Kompakt, 5 January 2027*

BRUSSELS. The member states and the parliament agreed on the last open points of the new packaging regulation. From 2030, all packaging must be recyclable, and plastic bottles need a minimum share of recycled material.

Producers get a transition period of three years. Trade associations welcome that the rules are now clear, but warn about the cost for small companies.

```

### `bonus/b_external_signal/news/2027-01-05_thai_coconut_harvest.md`

```text
# Drought cuts Thai coconut harvest by a third

*Asia Agri Wire, 5 January 2027*

BANGKOK. The coconut harvest in the main growing provinces of Thailand is about one third below the level of last year. This is the result of the first field survey of the season, which the growers' association published on Monday.

The reason is the long dry period from August to November. Many palms dropped their young fruit. The association expects that the supply stays tight until the next main harvest in the summer.

Processors already react. Several large exporters of coconut water, coconut milk and coconut snacks told their customers that they will ration deliveries in the first quarter. "We serve all customers, but nobody gets the full quantity," said the sales director of one exporter. Buyers in Europe should expect quantity limits and, in some cases, higher prices from February.

Producers in Vietnam and the Philippines report a normal harvest. Traders expect that part of the demand moves there, but the free capacity is limited.

```

### `bonus/b_external_signal/news/2027-01-06_spanish_olive_oil.md`

```text
# Olive oil: small harvest in Andalusia keeps prices high

*Mercado Agrario, 6 January 2027*

SEVILLE. The olive harvest in Andalusia ends about 15 percent below the average of the last five years. The regional ministry confirmed the estimate this week.

Bottlers say that their contracts for the first quarter are covered. From April, however, several of them plan to raise list prices by 8 to 12 percent. Deliveries are not at risk: the stocks from the last season are sufficient.

Retail buyers who have no fixed prices beyond March should talk to their suppliers early, analysts say.

```

### `bonus/b_external_signal/news/2027-01-07_retail_sales.md`

```text
# Retail sales in Germany rise in December

*Handelsblick, 7 January 2027*

WIESBADEN. Retail sales in Germany rose by 1.2 percent in December compared with the same month of the year before, the statistics office reported. Food retailers gained 0.8 percent, online retailers 3.1 percent.

The retail association speaks of a "solid end of the year" and expects a growth of about 1 percent for 2027.

```

### `bonus/b_external_signal/news/2027-01-08_vendimora_app.md`

```text
# Vendimora starts a new loyalty app

*Handelsblick, 8 January 2027*

MUNICH. The retail chain Vendimora replaces its customer card with an app. Customers collect points with each purchase and get personal offers. The start is planned for the spring in all stores in southern Germany.

Vendimora did not say how much it invests. The company wants to reach one million active users by the end of the year.

```

### `bonus/b_external_signal/supplier_replies/reply_brenkhof_produktion.txt`

```text
From: Henrik Voss <h.voss@brenkhof.example>
Subject: RE: Coconut Milk 400 ml - quantities for Q1

Hello,

good that you ask early. We have enough coconut milk base in stock, so there is no quantity limit for Coconut Milk 400 ml from our side in the first quarter.

Two points, however:

1. Our supplier raised the price of the base. For orders from 1 February, Coconut Milk 400 ml costs 1.52 euros per unit. Until then, the current price applies.
2. We now pack this product in trays of 400 units. Please order it in multiples of 400 only.

Please also remember our maintenance closure from 25 January to 7 February.

Best regards
Henrik Voss
Brenkhof Produktion

```

### `bonus/b_external_signal/supplier_replies/reply_castorella_alimentos.txt`

```text
From: Lucía Ferrán <lucia.ferran@castorella.example>
Subject: RE: Coconut Water - can you deliver more?

Dear team,

yes, we can help, within limits. We fill coconut water from concentrate that we buy in the Philippines, so the Thai harvest does not hit us directly.

Our filling line gives us a ceiling: for you we can reserve at most 1,500 units of Coconut Water 500 ml per week. The minimum of 750 units per order and the price stay unchanged.

We do not make coconut milk or coconut chips.

It was nice to see your order for the new passata, by the way. I am curious how it sells.

Best wishes from Valencia
Lucía Ferrán
Castorella Alimentos

```

### `bonus/b_external_signal/supplier_replies/reply_lotavana_foods.txt`

```text
From: Niran Chaiyasit <niran@lotavana.example>
Subject: RE: Coconut products in the first quarter

Dear planning team,

thank you for your message. I am sorry that I must confirm what you read in the news.

Because of the harvest, we have to ration all customers. For you this means: we can accept orders for at most 3,000 units of coconut products in total until the end of March. This covers Coconut Chips 100 g, Coconut Water 500 ml and Coconut Milk 400 ml together. How you split the 3,000 units is your decision.

In addition, our raw material cost is much higher. For orders that you place from 1 February, the prices of the three coconut products rise by 6 percent. Orders before that date keep the current price.

All other products are not affected. Jasmine rice, curry paste and the fruit chips are available as usual.

I hope the situation is better after the summer harvest.

Best regards
Niran Chaiyasit
Lotavana Foods, Export Sales

```

### `bonus/b_external_signal/supplier_replies/reply_mekoralis_trading.txt`

```text
From: Thao Lien <thao.lien@mekoralis.example>
Subject: RE: Inquiry: more coconut products?

Hello,

thank you for asking us. The harvest in our region is normal, and we would like to help.

Coconut Chips 100 g: we can deliver more than before, but our dryer is the limit. We can accept up to 2,500 units per month from you. Price and minimum quantity stay as they are.

Coconut Water 500 ml: this is new between us. We can offer it for 1.58 euros per unit. The minimum is 1,000 units per order, and the lead time is 5 weeks, like for our other products.

Coconut milk is not in our range, sorry.

Please remember that we are closed for Tet in the first half of February.

Kind regards
Thao Lien
Mekoralis Trading

```

### `bonus/b_external_signal/supplier_replies/reply_siamelle_naturals.txt`

```text
From: Pim Sakda <pim@siamelle.example>
Subject: RE: Coconut products

Dear customer,

thank you for your inquiry. Siamelle Naturals does not produce coconut products. Our range for you stays rice crackers, seaweed snacks and the hair care products.

The drought does not affect these products. You can order them as usual.

If you look for a coconut oil shampoo, we develop one for the second half of the year. I will send you a sample when it is ready.

Kind regards
Pim Sakda
Siamelle Naturals

```

### `bonus/b_external_signal/supplier_replies/reply_wiszelka_partners.txt`

```text
From: Tomasz Borek <t.borek@wiszelka.example>
Subject: RE: Do you have coconut products?

Hello,

we do not make coconut products ourselves, but a partner plant of ours fills coconut milk in the 400 ml can. We can offer it to you under our supplier number:

- Coconut Milk 400 ml: 1.49 euros per unit
- minimum 2,000 units per order
- lead time 4 weeks
- first possible order: week 3, because the partner needs your label data first

Coconut water and coconut chips we cannot offer.

Our winter break is from 15 to 28 February. We accept no orders in these two weeks.

Best regards
Tomasz Borek
Wiszelka Partners

```
