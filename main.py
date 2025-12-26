import streamlit as st
import pandas as pd
from datetime import datetime
import io

# ==============================
# PAGE CONFIG
# ==============================
st.set_page_config(
    page_title="Lease vs Buy – Fauji Foods Impact Analysis",
    page_icon="📊",
    layout="wide"
)

# ==============================
# TITLE
# ==============================
st.title("Lease vs Buy Decision Impact – Fauji Foods Limited")
st.caption("Strategic Financial Analysis | Pakistan | IFRS-16 & Income Tax Ordinance 2001")

# ==============================
# INTRODUCTION
# ==============================
st.header("🏢 About Fauji Foods Limited")

st.markdown("""
**Fauji Foods Limited (FFL)** is a subsidiary of the **Fauji Foundation Group** and operates in Pakistan’s
**dairy and packaged foods sector**. The company focuses on affordability, nutrition, and long-term
sustainability while adhering to **IFRS reporting standards**.

This project evaluates a **Lease vs Buy capital investment decision** and its impact on:
- Cash flows  
- Profitability  
- Balance sheet structure  
- Shareholder value
""")

st.markdown("---")

# ==============================
# BASELINE FINANCIALS (PKR million)
# ==============================
BASE_ASSETS = 160000
BASE_LIABILITIES = 95000
BASE_EQUITY = 65000
BASE_EBIT = 18000
BASE_NET_PROFIT = 9500
BASE_DEBT = 70000

# ==============================
# HELPER FUNCTIONS
# ==============================
def calculate_npv(rate, cash_flows):
    return sum(cf / ((1 + rate) ** i) for i, cf in enumerate(cash_flows))

def fmt(x):
    return f"₨{x:,.2f} M"

# ==============================
# SIDEBAR INPUTS
# ==============================
with st.sidebar:
    st.header("🔧 Model Inputs")

    tax_rate = st.number_input("Corporate Tax Rate (%)", value=29.0) / 100
    discount_rate = st.number_input("Discount Rate (%)", value=12.0) / 100

    st.subheader("📦 Asset Details")
    purchase_price = st.number_input("Machine Cost (PKR million)", value=100.0)
    useful_life = st.number_input("Useful Life (years)", value=7, min_value=1)
    residual_value = st.number_input("Residual Value (PKR million)", value=15.0)
    maintenance = st.number_input("Annual Maintenance (PKR million)", value=2.0)

    st.subheader("💳 Purchase Mode")
    purchase_mode = st.radio("Machine Purchased Through:", ["Cash", "Credit"])
    interest_rate = 0.0
    if purchase_mode == "Credit":
        interest_rate = st.number_input("Interest Rate (%)", value=14.0) / 100

    st.subheader("📜 Lease Terms")
    lease_payment = st.number_input("Annual Lease Payment (PKR million)", value=18.0)
    maintenance_included = st.checkbox("Maintenance Included in Lease?", True)

# ==============================
# BUY OPTION CASH FLOWS
# ==============================
depreciation = (purchase_price - residual_value) / useful_life
dep_tax_shield = depreciation * tax_rate

buy_cash_flows = [-purchase_price]
for _ in range(useful_life):
    interest_expense = purchase_price * interest_rate if purchase_mode == "Credit" else 0
    cf = dep_tax_shield - maintenance * (1 - tax_rate) - interest_expense * (1 - tax_rate)
    buy_cash_flows.append(cf)

buy_cash_flows[-1] += residual_value
npv_buy = calculate_npv(discount_rate, buy_cash_flows)

# ==============================
# LEASE OPTION CASH FLOWS
# ==============================
lease_cash_flows = [0]
for _ in range(useful_life):
    cf = -lease_payment * (1 - tax_rate)
    if not maintenance_included:
        cf += -maintenance * (1 - tax_rate)
    lease_cash_flows.append(cf)

npv_lease = calculate_npv(discount_rate, lease_cash_flows)
nal = npv_buy - npv_lease

# ==============================
# TABS
# ==============================
tab1, tab2, tab3 = st.tabs([
    "📊 Decision Analysis",
    "📜 Historical Financials",
    "🏦 Financial Impact"
])

# ==============================
# TAB 1: DECISION ANALYSIS + GRAPH
# ==============================
with tab1:
    c1, c2, c3 = st.columns(3)
    c1.metric("NPV (Buy)", fmt(npv_buy))
    c2.metric("NPV (Lease)", fmt(npv_lease))
    c3.metric("Net Advantage (NAL)", fmt(nal))

    st.success("Leasing is preferable" if nal > 0 else "Buying is preferable")

    st.subheader("📈 Cash Flow Comparison")

    years = list(range(0, useful_life + 1))
    cf_chart = pd.DataFrame({
        "Year": years,
        "Buy": buy_cash_flows,
        "Lease": lease_cash_flows
    }).set_index("Year")

    st.line_chart(cf_chart)

# ==============================
# TAB 2: HISTORICAL DATA
# ==============================
with tab2:
    historic_df = pd.DataFrame({
        "Metric": ["Total Assets", "Total Liabilities", "Total Debt", "Equity", "EBIT", "Net Profit"],
        "Value": [BASE_ASSETS, BASE_LIABILITIES, BASE_DEBT, BASE_EQUITY, BASE_EBIT, BASE_NET_PROFIT]
    })

    st.dataframe(
        historic_df.style.format({"Value": "₨{:,.2f}"}),
        use_container_width=True
    )

# ==============================
# TAB 3: FINANCIAL IMPACT + GRAPH
# ==============================
with tab3:
    impact_df = pd.DataFrame({
        "Metric": ["Total Assets", "Total Liabilities", "Equity", "EBIT", "Net Profit"],
        "Baseline": [BASE_ASSETS, BASE_LIABILITIES, BASE_EQUITY, BASE_EBIT, BASE_NET_PROFIT],
        "After BUY": [
            BASE_ASSETS + purchase_price,
            BASE_LIABILITIES + (purchase_price if purchase_mode == "Credit" else 0),
            BASE_EQUITY,
            BASE_EBIT - maintenance + depreciation,
            BASE_NET_PROFIT + dep_tax_shield - maintenance * (1 - tax_rate)
        ],
        "After LEASE": [
            BASE_ASSETS + purchase_price,
            BASE_LIABILITIES + purchase_price,
            BASE_EQUITY,
            BASE_EBIT - lease_payment,
            BASE_NET_PROFIT - lease_payment * (1 - tax_rate)
        ]
    })

    st.dataframe(
        impact_df.style.format({
            "Baseline": "₨{:,.2f}",
            "After BUY": "₨{:,.2f}",
            "After LEASE": "₨{:,.2f}"
        }),
        use_container_width=True
    )

    st.subheader("📊 Financial Impact Comparison")
    st.bar_chart(impact_df.set_index("Metric"))

# ==============================
# FINAL REPORT DOWNLOAD
# ==============================
st.markdown("---")
st.subheader("📄 Final Report")

report_df = pd.concat([
    historic_df.assign(Section="Historical Financials"),
    impact_df.assign(Section="Financial Impact")
])

buffer = io.BytesIO()
with pd.ExcelWriter(buffer, engine="xlsxwriter") as writer:
    report_df.to_excel(writer, index=False, sheet_name="Lease vs Buy Report")

st.download_button(
    label="⬇️ Download Final Report (Excel)",
    data=buffer.getvalue(),
    file_name="Fauji_Foods_Lease_vs_Buy_Report.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)

# ==============================
# FOOTER
# ==============================
st.caption(
    f"Generated on {datetime.now().strftime('%d %B %Y')} | Strategic Finance Project – Fauji Foods Limited"
)
