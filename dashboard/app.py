import os

import pandas as pd
import requests
import streamlit as st

API = os.environ.get("API_URL", "http://localhost:8000")

st.set_page_config(page_title="Trade Reconciliation", layout="wide")
st.title("Trade Reconciliation & Break Detection")


@st.cache_data(ttl=5)
def get_runs():
    return requests.get(f"{API}/api/recon/runs").json()


def get_breaks(run_id):
    return requests.get(f"{API}/api/breaks", params={"run_id": run_id, "limit": 2000}).json()


def get_break(break_id):
    return requests.get(f"{API}/api/breaks/{break_id}").json()


runs = get_runs()
if not runs:
    st.warning("No reconciliation runs yet.")
    st.stop()

# --- sidebar: run selection, filters, re-run ---
run_id = st.sidebar.selectbox("Reconciliation run", [r["run_id"] for r in runs])
run = next(r for r in runs if r["run_id"] == run_id)

if st.sidebar.button("Run new reconciliation"):
    requests.post(f"{API}/api/recon/run", params={"regenerate": True})
    st.cache_data.clear()
    st.rerun()

sev_filter = st.sidebar.multiselect("Severity", ["HIGH", "MEDIUM", "LOW"])
status_filter = st.sidebar.multiselect("Status", ["OPEN", "INVESTIGATING", "RESOLVED", "WAIVED"])

# --- KPI row ---
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("FO trades", run["fo_count"])
c2.metric("BO trades", run["bo_count"])
c3.metric("Matched", run["matched"])
c4.metric("Breaks", run["break_count"])
rate = run["break_count"] / run["matched"] if run["matched"] else 0
c5.metric("Break rate", f"{rate * 100:.1f}%")

breaks = get_breaks(run_id)
df = pd.DataFrame(breaks)
if df.empty:
    st.success("No breaks detected for this run.")
    st.stop()

if sev_filter:
    df = df[df["severity"].isin(sev_filter)]
if status_filter:
    df = df[df["status"].isin(status_filter)]

# --- charts ---
a, b = st.columns(2)
with a:
    st.subheader("Breaks by type")
    st.bar_chart(df["break_type"].value_counts())
with b:
    st.subheader("Breaks by severity")
    st.bar_chart(df["severity"].value_counts())

# --- break table ---
st.subheader("Breaks")
show = ["break_id", "trade_id", "break_type", "severity", "field",
        "fo_value", "bo_value", "status", "assignee"]
st.dataframe(df[show], use_container_width=True, hide_index=True)

# --- detail + exception workflow ---
st.subheader("Break detail & exception workflow")
break_id = st.selectbox("Select break", df["break_id"].tolist())
detail = get_break(int(break_id))
b = detail["break"]
st.json({k: b[k] for k in show})

d1, d2 = st.columns(2)
with d1:
    st.caption("Front-office trade")
    st.json(detail.get("fo_trade") or {})
with d2:
    st.caption("Back-office trade")
    st.json(detail.get("bo_trade") or {})

st.caption("Audit trail")
st.dataframe(pd.DataFrame(detail["events"]), use_container_width=True, hide_index=True)

with st.form("workflow"):
    assignee = st.text_input("Assign to")
    note = st.text_input("Comment / resolution note")
    new_status = st.selectbox("Set status", ["", "INVESTIGATING", "RESOLVED", "WAIVED"])
    if st.form_submit_button("Apply"):
        if assignee:
            requests.post(f"{API}/api/breaks/{break_id}/assign", json={"assignee": assignee})
        if note:
            requests.post(f"{API}/api/breaks/{break_id}/comment", json={"note": note})
        if new_status:
            requests.post(f"{API}/api/breaks/{break_id}/status",
                          json={"status": new_status, "note": note or None})
        st.cache_data.clear()
        st.success("Applied.")
        st.rerun()
