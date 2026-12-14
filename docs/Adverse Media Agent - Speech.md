# Adverse Media Investigation Agent – Speech

Audience: batch mates from the agentic AI course (no banking background) and the trainer.
Total: about 6 minutes for the slides, plus 2–3 minutes of live demo.
Example customer in the story: **Donald Duck** (a fictional name).

---

## Slide 1 – Why this matters (about 1 minute)

Before I show you any agent, I need one minute of banking.

Criminals have a problem: money from fraud or drugs is useless if they can’t spend it. So they push it through normal bank accounts to make it look clean. That is **money laundering**.

Because of that, the law turns banks into **gatekeepers**. A bank must know who its customers are, and keep watching for warning signs. That is called **KYC: Know Your Customer**.

And banks take this very seriously, because failing is expensive. Two Dutch banks paid **775 and 480 million euros** in settlements with the prosecutor for weak anti-money laundering controls. So this is not a niche problem; it is a core duty of every bank.

---

## Slide 2 – The bigger picture (about 45 seconds)

Let me show you where our project sits, from the outside in.

The whole field is called **financial economic crime**: fraud, corruption, sanctions and money laundering. Inside the fight against money laundering sits **Know Your Customer**. One part of KYC is **name screening**: the bank checks customer names against sanctions lists, lists of politicians, and the news.

That last one, negative news about a customer, is called **adverse media**, and that is our project.

Why does it matter? If negative news about a customer turns out to be true, the bank re-checks that customer and updates their risk score. In the worst case, the bank ends the relationship.

---

## Slide 3 – The process today (about 1 minute)

Here is how it works today.

The grey lane at the top is **automatic**: a screening system compares customer names with news and creates an alert.

An example: our customer, let’s call him **Donald Duck**, founder of a crypto start-up, matches a blog post that claims fraud at a crypto start-up. Match score 0.88.

But the system cannot answer the two questions that matter: **is it really the same person, and is the story true?**

So the alert is handed to an analyst, and from there everything in the orange lane is **manual**:
search the news, read the article and compare it with the customer file, decide whether it is the same person, check what happened later (was the case dropped? was someone convicted?), apply the bank’s policy, write a note, and decide.

And that is repeated **for every single alert**. The depth depends on who picks it up, and the reasoning is rarely written down.

---

## Slide 4 – Problem and solution (about 1.5 minutes)

So our problem statement: **every alert needs an analyst to research several sources by hand; it is slow, uneven and rarely recorded.**

We zoom into that investigation step. On the left, what the analyst does by hand today. On the right, what our agent does for the same step.

- The **blue Tool tags** are functions our agent can call: search the news by meaning, read a document with its extracted facts, check identity with fixed rules, and search the bank’s policy.
- The **dark Agent tags** are where the model itself reasons: it decides to keep searching until it finds an official source, and it writes the case report with a proposal.

Look at the last row: **the analyst still decides**. We are not replacing the analyst. We turn **six research steps into one review and one decision**, and every step is on record.

Why is this an agent and not a fixed workflow? Because **the path differs per alert**. In our tests one alert needed 15 steps and another only 6; the agent decides what to search next and when it has enough.

---

## Slide 5 – Architecture (about 1.5 minutes)

Everything runs in **one Databricks workspace**. Follow the numbers.

1. **Sources**: news articles, official notices and the bank’s policy land as files in a Unity Catalog volume.
2. **Ingest**: notebooks cut the text into chunks, an LLM extracts facts like name, age, city and company, and we turn every chunk into a vector so the agent can search by meaning. That is our **RAG**.
3. **Evidence**: all of this ends up as Delta tables in Unity Catalog.
4. **The agent**, built with **LangGraph**. It uses gpt-oss-120b for reasoning, gte-large-en for embeddings, and our four tools.
5. **The analyst** works in a **Databricks App**: pick an alert, watch the agent’s steps live, read the report, and decide.

On the right, the **controls** that apply to everything: permissions in Unity Catalog, the app runs under its own identity, guardrails in code, hard limits of 20 steps, 8 searches and 240 seconds per alert, an audit trail of every search and decision, and evaluation against a golden set of five test alerts, currently **five out of five**.

Let me show you it running.

---

## Live demo (about 2–3 minutes)

1. Open the app and pick alert **AM-004**.
2. Click **Run investigation** and point out three moments as they appear:
   - the first identity check says *identity unclear* (only a blog);
   - **"[check] rejected"**: “the guardrail just sent the answer back”;
   - the agent finds the official notice **OFF-002** and the check passes.
3. Show the case report, then save a decision.

**Backup:** if the app is slow, click **Load last investigation**.

---

## Questions the trainer may ask

**Isn’t this just a workflow?**
The order and number of steps are chosen by the model: 15 steps for one alert, 6 for another. It rewrites its own searches. The fixed parts (the start and the checks) are deliberate, for control.

**What if the model hallucinates?**
Identity is not decided by the model; it is a rule in code. “Convicted” is only allowed with a court source. Every claim cites a document ID, and the report is checked before the analyst sees it.

**How do you evaluate it?**
A golden set of five alerts with known answers, covering five different paths. It scores identity, outcome, required documents and forbidden words: currently 5/5. A weakness: one run on a small fictional dataset. The next step is MLflow evaluation over repeated runs.

**How is it RAG, and why agentic RAG?**
RAG: text is chunked and embedded, and search is by meaning. Agentic: the agent writes its own queries, adds date filters, and searches again when a check says evidence is missing.

**What about prompt injection in news articles?**
Documents are marked as data, and the prompt says to ignore instructions inside them. More importantly, the decisions that matter (identity, wording, limits) are enforced in code, so text in an article can’t override them.

**Memory?**
Short-term: the graph state (documents seen, searches used). Long-term is not built yet; the plan is to feed in past analyst decisions on the same customer.

**Do you use MCP or multi-agent?**
Not yet. Tools are Python functions today. The next steps are serving them via MCP and adding a reviewer agent that checks every claim against its source.

**Cost and latency?**
About 15–30 seconds per alert. Models are paid per call, with no servers running when idle. Hard limits cap the cost per alert.

**Why not let the agent close alerts by itself?**
Regulators expect a human decision, and an analyst must be accountable. The agent prepares, the human decides, and every deviation needs a comment.

**Is this realistic?**
Yes: banks do this every day, and industry reports show most banks are piloting agentic AI for screening, but few have it in production. Our data is fictional and our policy is simplified.

---

## Two tips

- Don’t claim time savings in numbers; we haven’t measured them.
- If you don’t know an answer, say “that’s a good next step”. With an expert trainer, honesty about limits scores better than overclaiming.
