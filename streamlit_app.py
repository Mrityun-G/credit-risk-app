"""Credit risk demo.  Start it with:  python -m streamlit run streamlit_app.py"""
import json
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
import xgboost as xgb

from risk_features import BILL, PAID, PAY, build_features

st.set_page_config(page_title="Credit risk prediction", layout="wide")


HERE = Path(__file__).resolve().parent


@st.cache_resource
def load():
    booster = xgb.Booster()
    booster.load_model(str(HERE / "model.json"))
    return booster, json.loads((HERE / "settings.json").read_text())


model, saved = load()
base = saved["base_rate"]

MONTHS = ["Sep", "Aug", "Jul", "Jun", "May", "Apr"]
EDU = {1: "Graduate school", 2: "University", 3: "High school", 4: "Others"}
STATUS = {-2: "Card not used", -1: "Paid in full", 0: "Revolving (part paid)", 1: "1 month late"}
STATUS.update({k: f"{k} months late" for k in range(2, 9)})
EXAMPLES = {
    "Made-up customer: 28, two months late": dict(limit=50000, edu=2, age=28, pay=[2, 1, 0, 0, -1, -1],
        bill=[45000, 43000, 41000, 39000, 20000, 15000], paid=[5000, 2000, 2000, 2000, 20000, 15000]),
    "Dataset customer 1: late in Aug and Sep": dict(limit=20000, edu=2, age=24, pay=[2, 2, -1, -1, -2, -2],
        bill=[3913, 3102, 689, 0, 0, 0], paid=[0, 689, 0, 0, 0, 0]),
    "Dataset customer 3: never late": dict(limit=90000, edu=2, age=34, pay=[0] * 6,
        bill=[29239, 14027, 13559, 14331, 14948, 15549], paid=[1518, 1500, 1000, 1000, 1000, 5000]),
}


def reason(feature):
    """Several features describe one idea. Group them so people can read the chart."""
    if feature.startswith("PAY_0_"):
        return "Latest repayment status (Sep)"
    if feature.startswith(("PAY_AMT", "PAID_")) or feature == "ZERO_PAYMENTS":
        return "Payments made"
    if feature.startswith(("PAY_", "LATE_")):
        return "Repayment history (6 months)"
    if feature.startswith("EDU_"):
        return "Education"
    if feature.startswith(("BILL_", "UTIL_")):
        return "Bills and limit used"
    return {"LIMIT_BAL": "Credit limit", "AGE": "Age"}[feature]


st.title("Credit risk prediction")
st.write("Estimates the chance that a credit card customer misses next month's payment. "
         "Student project on public 2005 Taiwan data. Do not use it for real lending decisions.")

ex = EXAMPLES[st.selectbox("Start from an example, then change anything", list(EXAMPLES))]
left, right = st.columns([3, 2], gap="large")

with left:
    a, b, c = st.columns(3)
    limit = a.number_input("Credit limit (NT$)", 10000, 1000000, ex["limit"], 10000)
    age = b.number_input("Age", 21, 79, ex["age"])
    edu = c.selectbox("Education", list(EDU), index=list(EDU).index(ex["edu"]), format_func=EDU.get)
    st.write("**Last six months.** Bill = amount owed that month. Paid = amount paid that month.")
    table = st.data_editor(
        pd.DataFrame({"Month": MONTHS, "Repayment status": [STATUS[p] for p in ex["pay"]],
                      "Bill (NT$)": ex["bill"], "Paid (NT$)": ex["paid"]}),
        hide_index=True, disabled=["Month"], width="stretch",
        column_config={
            "Repayment status": st.column_config.SelectboxColumn(options=list(STATUS.values()), required=True),
            "Bill (NT$)": st.column_config.NumberColumn(step=1, required=True),
            "Paid (NT$)": st.column_config.NumberColumn(step=1, min_value=0, required=True)})
    cut = st.slider("Decision threshold (%)", 5, 80, int(round(saved["threshold"] * 100)))

code = {v: k for k, v in STATUS.items()}
row = {"LIMIT_BAL": limit, "AGE": age, "EDUCATION": edu}
row.update(zip(PAY, table["Repayment status"].map(code)))
row.update(zip(BILL, table["Bill (NT$)"]))
row.update(zip(PAID, table["Paid (NT$)"]))
customer = pd.DataFrame([row])

with right:
    if customer.isna().any(axis=None):
        st.warning("Fill in every cell of the table to see a prediction.")
        st.stop()
    Z = build_features(customer)
    rows = xgb.DMatrix(Z)
    p = float(model.predict(rows)[0])
    st.metric("Predicted probability of default", f"{p:.0%}",
              f"{(p - base) * 100:+.0f} points vs average customer ({base:.0%})", delta_color="inverse")
    st.progress(p)
    if p >= cut / 100:
        st.error(f"**Higher risk:** at or above your {cut}% threshold. Send to a person for review.")
    else:
        st.success(f"**Lower risk:** below your {cut}% threshold.")

    shap_values = model.predict(rows, pred_contribs=True)[0, :-1]  # XGBoost has SHAP built in
    push = pd.Series(shap_values, index=Z.columns).groupby(reason).sum()
    chart = push.rename_axis("reason").reset_index(name="push")
    chart["Effect"] = np.where(chart["push"] > 0, "Raises risk", "Lowers risk")
    st.write("**Why this prediction** (SHAP)")
    st.altair_chart(alt.Chart(chart).mark_bar().encode(
        x=alt.X("push:Q", title="Push on the prediction (log-odds)"),
        y=alt.Y("reason:N", sort=alt.EncodingSortField("push", order="descending"), title=None,
                axis=alt.Axis(labelLimit=300, labelOverlap=False)),
        color=alt.Color("Effect:N", scale=alt.Scale(domain=["Raises risk", "Lowers risk"], range=["#CF3F3F", "#2A7F56"]),
                        legend=alt.Legend(orient="bottom", title=None))).properties(height=300), width="stretch")
    st.caption("SHAP shows what the model used. It does not prove what causes default.")
