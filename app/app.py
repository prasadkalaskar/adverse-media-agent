"""Adverse Media Investigation - analyst screen (Databricks App, Streamlit).
1. Pick an alert  2. Run the agent (or load its last run)  3. Read the case report  4. Decide (human in the loop)."""
import html

import streamlit as st

import agent

st.set_page_config(page_title="Adverse Media Investigation", layout="wide")


# ---------------------------------------------------------------- data, loaded once per app start
@st.cache_resource(show_spinner="Loading alerts, articles and vectors…")
def init():
    return agent.load_data()


init()

BADGE = {"NOT_SUPPORTED": ("Not our customer", "#2f6b3a"), "INSUFFICIENT_EVIDENCE": ("Identity unclear", "#9a6200"),
         "SUPPORTED_NOT_CONCLUSIVE": ("Probably our customer", "#1f5f8b"), "CONCLUSIVE": ("Confirmed match", "#a32d2d"),
         "INCONSISTENT_SOURCES": ("Sources disagree", "#9a6200")}
OUTCOME = {"CLOSE": ("Close the alert", "#2f6b3a"), "CLOSE_WITH_NOTE": ("Close with a note on file", "#1f5f8b"),
           "ESCALATE": ("Escalate for risk re-assessment", "#a32d2d")}
DECISIONS = ["CLOSE", "CLOSE_WITH_NOTE", "ESCALATE"]


def e(x):
    return html.escape(str(x if x is not None else "–"))


def pill(text, colour):
    return (f"<span style='background:{colour};color:#fff;padding:3px 10px;border-radius:12px;"
            f"font-weight:600'>{e(text)}</span>")


def doc_title(doc_id):
    if doc_id in agent.ARTICLES:
        a = agent.ARTICLES[doc_id]
        return f"{a['title']} — {a['source_name']} (tier {a['source_tier']}, {a['published_date']})"
    if doc_id in agent.NOTICES:
        n = agent.NOTICES[doc_id]
        return f"{n['title']} — {n['issuer']} (official, {n['published_date']})"
    return doc_id


def analyst_name():
    try:
        return st.context.headers.get("X-Forwarded-Email") or "analyst"
    except Exception:
        return "analyst"


def report_html(r):
    if "error" in r:
        return f"<p style='color:#a32d2d'><b>Investigation stopped:</b> {e(r['error'])}</p>"
    idl, idc = BADGE.get(r.get("identity_result"), (r.get("identity_result"), "#555"))
    ol, oc = OUTCOME.get(r.get("outcome"), (r.get("outcome"), "#555"))
    chrono = "".join(f"<tr><td style='white-space:nowrap'>{e(x.get('date'))}</td><td>{e(x.get('event'))}</td>"
                     f"<td>{e(x.get('source'))}</td></tr>" for x in r.get("chronology", []))
    sources = "".join(f"<li><b>{e(d)}</b>: {e(doc_title(d))}</li>" for d in r.get("evidence", []))
    questions = "".join(f"<li>{e(q)}</li>" for q in r.get("open_questions", [])) or "<li>None</li>"
    return f"""
    <div style="font-family:Arial,sans-serif;border:1px solid #ddd;border-radius:10px;padding:20px">
      <p>{pill(idl, idc)} &nbsp; {pill('Materiality: ' + str(r.get('materiality')), '#555')}</p>
      <h4 style="margin-bottom:6px">Proposed decision</h4>
      <p style="font-size:18px">{pill(ol, oc)}</p>
      <p><b>Why:</b> {e(r.get('rationale'))}</p>
      <p><b>Identity:</b> {e(r.get('identity_basis'))}<br><b>Allegation:</b> {e(r.get('allegation'))}<br>
         <b>Source credibility:</b> {e(r.get('credibility'))}</p>
      <h4>Timeline</h4>
      <table style="border-collapse:collapse;width:100%" border="1" cellpadding="6">
        <tr style="background:#f3f3f3"><th>Date</th><th>What happened</th><th>Source</th></tr>{chrono}</table>
      <h4>Sources used</h4><ul>{sources}</ul>
      <h4>Open questions</h4><ul>{questions}</ul>
      <div style="color:#666;font-size:13px">Case {e(r.get('case_id'))} · policy {e(', '.join(r.get('policy_refs', [])))} ·
        {e(r.get('searches'))} searches · {e(r.get('seconds'))} s · the decision remains with the analyst</div>
    </div>"""


# ---------------------------------------------------------------- 1. alert queue (left)
with st.sidebar:
    st.header("Alert queue")
    ids = sorted(agent.ALERTS)

    def label(alert_id):
        a = agent.ALERTS[alert_id]
        status = "✅" if str(a["status"]).startswith("DECIDED") else "🕓"
        return f"{status} {alert_id} · {agent.CUSTOMERS[a['customer_id']]['full_name']} · {a['category']}"

    alert_id = st.radio("Alerts", ids, format_func=label, label_visibility="collapsed")
    st.caption(f"Signed in as {analyst_name()}")

a = agent.ALERTS[alert_id]
c = agent.CUSTOMERS[a["customer_id"]]
flagged = agent.ARTICLES.get(a["article_id"], {})

# ---------------------------------------------------------------- header
st.title(c["full_name"])
st.caption(f"{c['occupation']}, {c['city']} · customer since {c['customer_since']} · risk rating {c['risk_rating']}")
st.markdown(f"**Alert {alert_id}** · screening matched article **{a['article_id']}**: "
            f"*{flagged.get('title', '')}* ({flagged.get('source_name', '')}, tier {flagged.get('source_tier', '')}) · "
            f"category {a['category']} · score {a['screening_score']} · status `{a['status']}`")

# ---------------------------------------------------------------- 2. run or load
key = f"result_{alert_id}"
col1, col2, _ = st.columns([1, 1, 3])
if col1.button("▶ Run investigation", type="primary"):
    steps = []
    with st.status("Agent is investigating…", expanded=True) as status:
        def on_log(line):
            steps.append(line)
            st.text(line[:160])
        result = agent.run_investigation(alert_id, on_log=on_log)
        status.update(label=f"Finished in {result.get('seconds')} s" if "error" not in result else "Stopped",
                      state="complete" if "error" not in result else "error", expanded=False)
    result["_steps"] = steps
    st.session_state[key] = result
if col2.button("Load last investigation"):
    last = agent.latest_investigation(alert_id)
    if last:
        st.session_state[key] = last
    else:
        st.info("No saved investigation for this alert yet. Run one first.")

result = st.session_state.get(key)
if not result:
    st.info("Run the investigation to see the agent's report.")
    st.stop()

# ---------------------------------------------------------------- 3. report
tab_report, tab_steps, tab_audit = st.tabs(["Case report", "Agent steps", "Search audit"])
with tab_report:
    st.markdown(report_html(result), unsafe_allow_html=True)
with tab_steps:
    if result.get("_steps"):
        st.code("\n".join(result["_steps"]), language=None)
    else:
        st.caption("Steps are shown for runs started in this session. Tools used: "
                   + ", ".join(result.get("tools_used", [])))
with tab_audit:
    if result.get("case_id"):
        st.dataframe(agent.search_log(result["case_id"]))

if "error" in result:
    st.stop()

# ---------------------------------------------------------------- 4. analyst decision (human in the loop)
st.subheader("Analyst decision")
proposal = result.get("outcome")
with st.form(f"decision_{result['case_id']}"):
    decision = st.radio("Decision", DECISIONS, horizontal=True,
                        index=DECISIONS.index(proposal) if proposal in DECISIONS else 0,
                        format_func=lambda d: OUTCOME[d][0])
    comment = st.text_area("Comment", placeholder="Required when you deviate from the agent's proposal")
    submitted = st.form_submit_button("Save decision")
if submitted:
    if decision != proposal and not comment.strip():
        st.error("You chose a different decision than the agent proposed. Please explain why in the comment.")
    else:
        agent.save_decision(result["case_id"], alert_id, analyst_name(), decision, comment.strip())
        st.success(f"Decision saved: {OUTCOME[decision][0]}")

previous = agent.decisions(result["case_id"])
if previous:
    st.caption("Decisions on this case")
    st.dataframe(previous)
