from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Enterprise Data Reconciliation", page_icon="📊", layout="wide")
st.title("📊 Enterprise Data Reconciliation Dashboard")
st.caption("Customer activity, transaction reconciliation, currency conversion and revenue analysis")

DATA_DIR = Path(__file__).resolve().parent
FILES = {
    "active": "active_customers.csv",
    "transactions": "extracted_transactions.csv",
    "matched": "final_reconciled_transactions.csv",
    "unmatched": "unmatched_transactions.csv",
    "monthly": "monthly_revenue.csv",
    "top": "top_5_customers.csv",
    "status": "unmatched_user_status_summary.csv",
}

def load_csv(key):
    path = DATA_DIR / FILES[key]
    if not path.exists():
        return None
    try:
        return pd.read_csv(path)
    except Exception as exc:
        st.error(f"Could not read {FILES[key]}: {exc}")
        return None

data = {key: load_csv(key) for key in FILES}
missing = [FILES[key] for key, value in data.items() if value is None]
if missing:
    st.warning("Missing CSV files. Put the exported CSV files in the same folder as app.py.")
    for filename in missing:
        st.write(f"• {filename}")

def rows(key):
    return 0 if data[key] is None else len(data[key])

def total(key, col):
    df = data[key]
    if df is None or col not in df.columns:
        return 0.0
    return pd.to_numeric(df[col], errors="coerce").sum()

active_count = rows("active")
transaction_count = rows("transactions")
matched_count = rows("matched")
unmatched_count = rows("unmatched")

a, b, c, d = st.columns(4)
a.metric("Active Customers", f"{active_count:,}")
b.metric("Total Transactions", f"{transaction_count:,}")
c.metric("Matched Transactions", f"{matched_count:,}")
d.metric("Unmatched Transactions", f"{unmatched_count:,}")

e, f = st.columns(2)
e.metric("Total EUR Transaction Value", f"€{total('transactions', 'Euro Value'):,.2f}")
f.metric("Matched USD Revenue", f"${total('matched', 'USD Value'):,.2f}")

st.divider()
left, right = st.columns(2)

with left:
    st.subheader("Monthly Revenue (USD)")
    df = data["monthly"]
    if df is not None and {"Month", "USD Value"}.issubset(df.columns):
        chart = df.copy()
        chart["USD Value"] = pd.to_numeric(chart["USD Value"], errors="coerce")
        chart = chart.dropna(subset=["USD Value"])
        if not chart.empty:
            st.line_chart(chart.set_index("Month")[["USD Value"]])
        else:
            st.info("No monthly revenue values available.")
    else:
        st.info("monthly_revenue.csv missing or columns do not match.")

with right:
    st.subheader("Top 5 Customers by Revenue")
    df = data["top"]
    if df is not None and {"name", "USD Value"}.issubset(df.columns):
        chart = df.copy()
        chart["USD Value"] = pd.to_numeric(chart["USD Value"], errors="coerce")
        chart = chart.dropna(subset=["USD Value"])
        if not chart.empty:
            st.bar_chart(chart.set_index("name")[["USD Value"]])
        else:
            st.info("No top-customer revenue values available.")
    else:
        st.info("top_5_customers.csv missing or columns do not match.")

st.divider()
st.subheader("Reconciliation Status")
if transaction_count:
    matched_pct = matched_count / transaction_count * 100
    unmatched_pct = unmatched_count / transaction_count * 100
    x, y = st.columns(2)
    x.metric("Matched", f"{matched_pct:.2f}%")
    y.metric("Unmatched", f"{unmatched_pct:.2f}%")
    st.progress(min(max(matched_pct / 100, 0), 1))

if data["status"] is not None:
    st.subheader("Latest Status of Unmatched Users")
    st.dataframe(data["status"], use_container_width=True, hide_index=True)

with st.expander("View matched transactions"):
    if data["matched"] is not None:
        st.dataframe(data["matched"].head(500), use_container_width=True, hide_index=True)
        st.caption(f"Showing up to 500 of {len(data['matched']):,} rows.")

with st.expander("View unmatched transactions"):
    if data["unmatched"] is not None:
        st.dataframe(data["unmatched"].head(500), use_container_width=True, hide_index=True)
        st.caption(f"Showing up to 500 of {len(data['unmatched']):,} rows.")

st.caption("Reads CSV exports from the same folder as app.py. Source files are not modified.")
