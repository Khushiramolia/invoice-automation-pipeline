import os, requests, pandas as pd, streamlit as st

API = os.getenv("API_URL", "http://localhost:8000")
st.set_page_config("Invoice Pipeline", "🧾", layout="wide")
st.title("🧾 Invoice Pipeline")

up = st.file_uploader("Upload a bill", ["pdf", "png", "jpg", "jpeg"])
if up and st.button("Process"):
    requests.post(f"{API}/invoices", files={"file": (up.name, up.getvalue())}).raise_for_status()
    st.success("Queued. Refresh in a few seconds.")
st.button("Refresh")

df = pd.DataFrame(requests.get(f"{API}/invoices").json())
if df.empty:
    st.info("No invoices yet.")
    st.stop()

ok = df[df.status == "approved"]
a, b, c = st.columns(3)
a.metric("Approved spend", f"₹{ok.total.sum():,.0f}")
b.metric("Needs review", int((df.status == "needs_review").sum()))
c.metric("Avg processing time", f"{df.seconds.mean():.1f}s" if df.seconds.notna().any() else "-")

t1, t2, t3 = st.tabs(["Invoices", "Review", "Spending"])
cols = ["id", "vendor", "invoice_number", "date", "total", "category", "status", "issues"]
with t1:
    st.dataframe(df[cols], hide_index=True)
    st.download_button("Export CSV", df[cols].to_csv(index=False), "invoices.csv")
with t2:
    queue = df[df.status == "needs_review"]
    if queue.empty:
        st.success("Nothing to review.")
    else:
        pick = st.selectbox("Invoice", queue.id)
        r = queue[queue.id == pick].iloc[0]
        st.warning(" · ".join(r["issues"]))
        left, right = st.columns(2)
        with open(r.path, "rb") as f:
            left.download_button("Open original", f.read(), os.path.basename(r.path))
        with right.form(f"review{pick}"):
            val = lambda k: "" if pd.isna(r[k]) else str(r[k])
            new = {k: st.text_input(k, val(k)) or None
                   for k in ["vendor", "invoice_number", "date", "total", "category"]}
            yes = st.form_submit_button("Approve")
            no = st.form_submit_button("Reject")
            if yes or no:
                new["status"] = "approved" if yes else "rejected"
                res = requests.put(f"{API}/invoices/{pick}", json=new)
                if res.ok:
                    st.rerun()
                st.error(res.text)
with t3:
    if not ok.empty:
        st.bar_chart(ok.groupby("category").total.sum())
        st.bar_chart(ok.groupby(ok.date.str[:7]).total.sum())
