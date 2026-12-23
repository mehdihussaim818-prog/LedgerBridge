import numpy as np
import pandas as pd
import streamlit as st

# Page configuration
st.set_page_config(
    page_title="LedgerBridge | Alternative Credit Scoring Prototype",
    page_icon="📊",
    layout="wide",
)

# Mandatory educational & non-financial-advice disclaimer
st.warning(
    "**Educational Prototype Disclaimer:** This web application is a simulated academic "
    "prototype for Financial Innovation and Technology (Assignments 3 & 4). It uses "
    "synthetic data and simplified assumptions, and does **not** constitute financial, "
    "lending, or investment advice."
)

# Platform title and overview
st.title("LedgerBridge")
st.markdown(
    "**Primary Fintech Model: Alternative Credit Scoring** — Evaluates B2B SME invoice "
    "eligibility, upfront working-capital advances, and platform economics using "
    "document-trail verification, payment timeliness, and receivable ageing."
)


def calculate_credit_score(
    invoice_amount: float,
    doc_match_pct: float,
    on_time_ratio_pct: float,
    avg_ageing_days: float,
) -> tuple[int, str, float]:
    """
    Calculate a 300-850 alternative credit score, risk tier, and eligible advance rate.

    Weights:
      - Historical on-time settlement ratio: 40%
      - Supporting document trail match (PO, GRN, Dispatch, Invoice): 35%
      - Receivable ageing health (lower ageing days = higher score): 25%
    """
    ageing_health = max(
        0.0, min(100.0, 100.0 - ((avg_ageing_days - 15.0) / 90.0) * 100.0)
    )
    large_invoice_penalty = -15.0 if invoice_amount > 3_000_000 else 0.0

    weighted_score_100 = (
        0.40 * on_time_ratio_pct
        + 0.35 * doc_match_pct
        + 0.25 * ageing_health
    )
    raw_score = 300.0 + (weighted_score_100 / 100.0) * 550.0 + large_invoice_penalty
    credit_score = int(max(300, min(850, round(raw_score))))

    if credit_score >= 720:
        return credit_score, "Low Risk (Tier A)", 0.85
    if credit_score >= 620:
        return credit_score, "Moderate Risk (Tier B)", 0.70
    return credit_score, "High Risk (Tier C)", 0.50


def get_fee_rate(risk_tier: str) -> float:
    """Return platform service fee rate on advanced funds by risk tier."""
    if risk_tier.startswith("Low"):
        return 0.020
    if risk_tier.startswith("Moderate"):
        return 0.035
    return 0.055


@st.cache_data
def generate_simulated_portfolio(seed: int = 42) -> pd.DataFrame:
    """Generate a synthetic sample dataset of 20 SME invoices (no real/sensitive data)."""
    rng = np.random.default_rng(seed)
    n_rows = 20

    amounts = rng.integers(150_000, 2_500_000, size=n_rows)
    doc_matches = rng.integers(60, 101, size=n_rows)
    on_time_ratios = rng.integers(55, 99, size=n_rows)
    ageing_days = rng.integers(15, 95, size=n_rows)

    records = []
    for idx in range(n_rows):
        inv_amt = float(amounts[idx])
        doc_pct = float(doc_matches[idx])
        ot_pct = float(on_time_ratios[idx])
        age_days = float(ageing_days[idx])

        score, tier, adv_rate = calculate_credit_score(inv_amt, doc_pct, ot_pct, age_days)
        fee_rate = get_fee_rate(tier)
        adv_amt = round(inv_amt * adv_rate, 2)
        fee_amt = round(adv_amt * fee_rate, 2)

        records.append(
            {
                "Invoice_ID": f"INV-{202601 + idx}",
                "SME_Code": f"SME-{idx + 1:02d}",
                "Invoice_PKR": int(inv_amt),
                "Doc_Match_%": int(doc_pct),
                "On_Time_%": int(ot_pct),
                "Ageing_Days": int(age_days),
                "Credit_Score": score,
                "Risk_Tier": tier,
                "Advance_PKR": adv_amt,
                "Fee_PKR": fee_amt,
            }
        )
    return pd.DataFrame(records)


# Sidebar navigation and interactive inputs
with st.sidebar:
    st.header("Navigation")
    section = st.radio(
        "Choose a Section",
        [
            "1. Credit & Advance Calculator",
            "2. Revenue Model Simulator",
            "3. Portfolio Data & Insights",
        ],
    )

    st.divider()
    st.header("Interactive SME & Invoice Inputs")

    sme_name = st.text_input("SME Business Name", value="MedSupply Traders")

    invoice_amount = st.number_input(
        "Invoice Amount (PKR)",
        min_value=10_000,
        max_value=25_000_000,
        value=850_000,
        step=25_000,
    )

    doc_match_pct = st.slider(
        "Document Trail Match (%)",
        min_value=0,
        max_value=100,
        value=90,
        help="Match rate across Purchase Order, Goods Received Note (GRN), Dispatch Note, and Invoice.",
    )

    on_time_ratio_pct = st.slider(
        "On-Time Payment History (%)",
        min_value=0,
        max_value=100,
        value=84,
    )

    avg_ageing_days = st.slider(
        "Average Receivable Ageing (Days)",
        min_value=7,
        max_value=120,
        value=35,
    )

# Input validation
if not sme_name.strip():
    st.error("Validation Error: Please enter a non-empty SME Business Name.")
    st.stop()

if invoice_amount <= 0:
    st.error("Validation Error: Invoice Amount must be greater than zero.")
    st.stop()

# Core financial calculations
credit_score, risk_tier, advance_rate = calculate_credit_score(
    invoice_amount=float(invoice_amount),
    doc_match_pct=float(doc_match_pct),
    on_time_ratio_pct=float(on_time_ratio_pct),
    avg_ageing_days=float(avg_ageing_days),
)
fee_rate = get_fee_rate(risk_tier)
gross_advance = float(invoice_amount) * advance_rate
platform_fee = gross_advance * fee_rate
net_payout = gross_advance - platform_fee
maturity_balance = float(invoice_amount) - gross_advance

portfolio_df = generate_simulated_portfolio()

# Section 1: Credit & Advance Calculator
if section == "1. Credit & Advance Calculator":
    st.subheader(f"Credit Score & Advance Offer — {sme_name.strip()}")

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Alternative Credit Score", f"{credit_score} / 850")
    m2.metric("Risk Tier", risk_tier)
    m3.metric("Eligible Advance", f"PKR {gross_advance:,.0f}", f"{int(advance_rate * 100)}% of Invoice")
    m4.metric("Net Cash Today", f"PKR {net_payout:,.0f}", f"Fee: PKR {platform_fee:,.0f}")

    st.markdown("### Transaction Cash-Flow Breakdown")
    summary_table = pd.DataFrame(
        {
            "Line Item": [
                "Total Invoice Value",
                "Applied Advance Rate",
                "Gross Working-Capital Advance",
                f"Platform Service Fee ({fee_rate * 100:.1f}%)",
                "Net Upfront Cash Disbursed",
                "Remaining Balance Settled at Maturity",
            ],
            "Amount / Rate": [
                f"PKR {invoice_amount:,.2f}",
                f"{advance_rate * 100:.0f}%",
                f"PKR {gross_advance:,.2f}",
                f"PKR {platform_fee:,.2f}",
                f"PKR {net_payout:,.2f}",
                f"PKR {maturity_balance:,.2f}",
            ],
        }
    )
    st.table(summary_table)

    st.markdown("### Scoring Factor Inputs (0–100 Scale)")
    ageing_health_val = round(
        max(0.0, min(100.0, 100.0 - ((avg_ageing_days - 15.0) / 90.0) * 100.0)), 1
    )
    factor_chart_df = pd.DataFrame(
        {
            "Score (0–100)": [on_time_ratio_pct, doc_match_pct, ageing_health_val],
        },
        index=[
            "On-Time Payment (40%)",
            "Doc Trail Match (35%)",
            "Receivable Ageing Health (25%)",
        ],
    )
    st.bar_chart(factor_chart_df)

# Section 2: Revenue Model Simulator
elif section == "2. Revenue Model Simulator":
    st.subheader("Monthly Platform Revenue & Cost Simulator")
    st.write(
        "Simulates monthly revenue from **advance service fees** and **SME subscriptions**, "
        "less **verification/cloud costs** and **expected credit-loss provisions**."
    )

    c1, c2, c3 = st.columns(3)
    with c1:
        active_smes = st.number_input(
            "Active SMEs per Month", min_value=10, max_value=10_000, value=250, step=10
        )
    with c2:
        invoices_per_sme = st.slider(
            "Financed Invoices per SME / Month", min_value=1, max_value=15, value=3
        )
    with c3:
        monthly_subscription = st.number_input(
            "Monthly Subscription / SME (PKR)", min_value=0, max_value=100_000, value=4_500, step=500
        )

    total_invoices = int(active_smes) * int(invoices_per_sme)
    total_advance_vol = total_invoices * gross_advance
    fee_revenue = total_advance_vol * fee_rate
    subscription_revenue = float(active_smes) * float(monthly_subscription)
    gross_revenue = fee_revenue + subscription_revenue

    loss_rates = {
        "Low Risk (Tier A)": 0.005,
        "Moderate Risk (Tier B)": 0.015,
        "High Risk (Tier C)": 0.035,
    }
    loss_rate = loss_rates.get(risk_tier, 0.015)
    ops_cost = total_invoices * 1_200.0
    credit_provision = total_advance_vol * loss_rate
    total_cost = ops_cost + credit_provision
    net_profit = gross_revenue - total_cost
    rev_per_sme = gross_revenue / float(active_smes)

    r1, r2, r3, r4 = st.columns(4)
    r1.metric("Monthly Gross Revenue", f"PKR {gross_revenue:,.0f}")
    r2.metric("Monthly Total Costs", f"PKR {total_cost:,.0f}")
    r3.metric("Estimated Net Profit", f"PKR {net_profit:,.0f}")
    r4.metric("Revenue / SME (ARPU)", f"PKR {rev_per_sme:,.0f}")

    rev_chart_df = pd.DataFrame(
        {
            "PKR": [
                fee_revenue,
                subscription_revenue,
                ops_cost,
                credit_provision,
                net_profit,
            ]
        },
        index=[
            "Advance Fee Revenue",
            "Subscription Revenue",
            "Verification & Ops Cost",
            "Credit Loss Provision",
            "Net Profit",
        ],
    )
    st.bar_chart(rev_chart_df)

# Section 3: Portfolio Data & Insights
else:
    st.subheader("Simulated Invoice Portfolio & Credit Score Trends")
    st.write(
        "Displays a synthetic sample of 20 SME invoices generated in code for "
        "educational demonstration."
    )

    available_tiers = sorted(portfolio_df["Risk_Tier"].unique().tolist())
    selected_tiers = st.multiselect(
        "Filter Sample Invoices by Risk Tier",
        options=available_tiers,
        default=available_tiers,
    )

    if not selected_tiers:
        st.info("Select at least one Risk Tier to display filtered records.")
    else:
        filtered_df = portfolio_df[portfolio_df["Risk_Tier"].isin(selected_tiers)]
        st.dataframe(filtered_df, use_container_width=True, hide_index=True)

        st.markdown("### Credit Scores Across Filtered Sample Invoices")
        st.line_chart(filtered_df[["Invoice_ID", "Credit_Score"]].set_index("Invoice_ID"))
