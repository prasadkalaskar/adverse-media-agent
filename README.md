# Adverse Media Investigation Agent – team handover

An agentic AI proof of concept on Databricks. A screening alert ("this customer's name appears in negative news") is investigated by a LangGraph agent: it searches the news, reads documents, checks identity with fixed rules, looks up the bank's policy and writes a case report with a proposed outcome. An analyst reviews the report in a Databricks App and makes the decision.

All customers, articles, notices and the policy are **fictional test data**.

---

## What is in this folder

| Path | What it is |
|---|---|
| `notebooks/am_00_setup.ipynb` | Creates the catalog `am_hackathon`, schemas `data`, `agent`, `eval`, the Volume and the empty tables |
| `notebooks/am_01_load_data.ipynb` | Writes the fictional data: 16 articles, 3 official notices, the policy, 5 customers, 5 alerts and the golden answers |
| `notebooks/am_02_ingest.ipynb` | Chunks the text, extracts people and events with an LLM, stores the embeddings, tests retrieval |
| `notebooks/am_03_agent.ipynb` | The agent: tools, prompt, LangGraph graph, runs, scorecard, readable reports, search audit |
| `app/` | The Databricks App (Streamlit) for the analyst: `app.py`, `agent.py`, `db.py`, `app.yaml`, `requirements.txt` |
| `sql/01_grant_app_access.sql` | Permissions for the app (run once, step 6) |
| `sql/02_reset_demo.sql` | Make the alerts look new before a demo |
| `sql/03_check_costs.sql` | What did the last 7 days cost |
| `docs/` | Criteria coverage workbook (HC01–HC17) and the presentation speech |

---

## Before you start

- A Databricks workspace with **Unity Catalog**, **serverless notebooks**, **Foundation Model APIs** and **Databricks Apps** enabled.
- Permission to create a catalog (or ask an admin to create `am_hackathon` for you; see Troubleshooting).
- These pay-per-token model endpoints must exist under **Serving**: `databricks-gpt-oss-120b`, `databricks-gpt-oss-20b`, `databricks-gte-large-en`.

---

## Run order

### Part A – Notebooks (one time, about 10–15 minutes)

Import the four notebooks (Workspace → your folder → **Import**). Attach each to **Serverless** compute and run them **in this order, top to bottom**:

| Step | Notebook | What to run | You should see |
|---|---|---|---|
| 1 | `am_00_setup` | Run all | "Catalog and schemas ready" and the tables created |
| 2 | `am_01_load_data` | Run all | Section 7 "Check": row counts for every table, 5 alerts |
| 3 | `am_02_ingest` | Run the `%pip` cell first, then run all. **Skip section 5** (Vector Search, costs money per hour; `RUN_VECTOR_SEARCH` stays `False`) | Entities for all 19 documents, "Stored 26 vectors", retrieval test 6 of 6 |
| 4 | `am_03_agent` | Run the `%pip` cell first, then sections 0 to 5 ("Graph compiled") | Ready to investigate |
| 5 | `am_03_agent` | Section 6: one investigation (AM-001) | Step-by-step log, then a JSON result with `CLOSE_WITH_NOTE` |
| 6 | `am_03_agent` | Section 7: all five alerts (3–4 minutes, don't click while it runs) | Scorecard: identity and outcome correct for all 5 |
| 7 | `am_03_agent` | Section 7b: readable case reports | Five report cards |

If a cell stops with `NameError` after a restart, run the earlier cells again (the `%pip` cell restarts Python).

### Part B – The Databricks App (one time, about 15 minutes)

1. **Upload the app files.** Workspace → create a folder, for example `am_04_app` → **Import** the five files from `app/`. They must stay plain files, not notebooks.
2. **SQL warehouse.** SQL Warehouses → use the *Serverless Starter Warehouse* (or create a 2X-Small serverless one). Edit it and set **Auto stop** to the lowest value.
3. **Create the app.** Compute → Apps → **Create app** → Custom → name `am-investigation`. In step 3 (Configure), **Add resource** three times:

   | Resource | Choose | Permission | Resource key |
   |---|---|---|---|
   | SQL warehouse | the warehouse from step 2 | Can use | `sql-warehouse` (exactly this) |
   | Model | GPT OSS 120B | Can execute | leave the default |
   | Model | GTE Large (En) | Can execute | leave the default |

   Then **Create app** and wait until the compute shows *Active* (3–8 minutes the first time).
4. **Find the app's identity.** On the app page, copy the service principal ID (the UUID shown as App ID on the Overview page worked for us).
5. **Grant access.** Open `sql/01_grant_app_access.sql` in the SQL editor, replace `<sp-id>` four times, run it. All four lines should return OK.
6. **Deploy.** App page → **Deploy** → choose the folder from step 1. Wait 2–3 minutes until it is *Running*.
7. **Open the app URL**, click **Authorize** once (it only reads your email to record who decided).

### Part C – Using the app

1. Pick an alert on the left. **AM-004** is the best demo: the guardrails send the agent back twice before the answer passes.
2. Click **Run investigation** and watch the steps appear live (about 15–30 seconds).
3. Read the **Case report**; the **Search audit** tab shows every search.
4. Choose a decision and save it. Choosing something other than the agent's proposal requires a comment.

**Load last investigation** shows a saved run without calling the model again (free, instant: good for demos).

---

## Costs: switch things off

| Part | Costs money when | How to stop |
|---|---|---|
| **Databricks App** | Every hour it is *running*, even when nobody uses it (about 0.5 DBU per hour) | App page → **Stop**. Start it again before a demo |
| SQL warehouse | Only while awake; it sleeps after its auto-stop time | SQL Warehouses → **Stop**, or let auto-stop do it |
| Notebook compute | While attached and busy; serverless stops when idle | Compute menu in the notebook → **Disconnect** |
| Models | Only per call | Nothing to stop |
| Vector Search | **Every hour an endpoint exists** | Not used; do not create one |

Check what you spent with `sql/03_check_costs.sql`.

---

## Before a demo

1. Start the app (App page → Start), wait until *Running*.
2. Optional: run `sql/02_reset_demo.sql` to make the alerts look new, then **restart the app** (it reads the data once at startup).
3. Open the app once 5 minutes before you present, so the warehouse is awake.

---

## Troubleshooting

| Problem | Cause and fix |
|---|---|
| `CREATE CATALOG` fails | Your account may not create catalogs, or the metastore needs a storage location. Ask an admin to create `am_hackathon`, or change `CATALOG = "..."` at the top of every notebook, in `app.yaml` and in the SQL files to a catalog you can use |
| `'ServingEndpointsAPI' object has no attribute 'get_open_ai_client'` | A newer Databricks SDK removed that helper. The app already uses the replacement; for a notebook, see *Model client fix* below |
| `500 Could not route request` during extraction | The model endpoint was busy. `am_02` already retries three times; if documents are still listed as failed, run the cell again |
| Agent run ends with "step limit reached" | The model took a long route. Run the alert again; if it repeats, raise `MAX_STEPS` in section 0 |
| App shows a permission error | Step B5 not done, wrong ID, or a resource key is not exactly `sql-warehouse`. Check the app's **Logs** tab |
| New data does not appear in the app | The app caches tables at startup: stop and start it |
| `NameError` in a notebook | Python restarted (after `%pip`); run the earlier cells again |

### Model client fix (notebooks)

If a notebook fails on `get_open_ai_client`, replace its `client = ...` line with:

```python
import httpx
from databricks.sdk.core import Config
from openai import OpenAI

_cfg = Config()

class _DatabricksAuth(httpx.Auth):
    def auth_flow(self, request):
        request.headers.update(_cfg.authenticate())   # fresh token on every call
        yield request

client = OpenAI(base_url=f"{_cfg.host.rstrip('/')}/serving-endpoints", api_key="set-per-request",
                http_client=httpx.Client(auth=_DatabricksAuth(), timeout=90), max_retries=1)
```

---

## Known limits (be honest about these)

- Small fictional corpus (16 articles, 3 notices) and a simplified policy; scores are from a handful of runs.
- The proposed outcome is the model's own reasoning; identity, wording, evidence and limits are enforced in code, the outcome is not yet.
- Not built yet: MCP (tools are Python functions), long-term memory, a reviewer agent (multi-agent), A2A, multimodal input, MLflow evaluation in the app.
