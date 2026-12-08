import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from modules.cost_calculator import calculate_costs

def render_cost_optimization():
    st.markdown("## Cloud Cost Optimization Engine")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Granular financial analytics, waste recovery calculations, and simulated rightsizing models.</p>", unsafe_allow_html=True)

    cost_data = calculate_costs()
    total_curr = cost_data["total_current_cost"]
    total_opt = cost_data["total_optimized_cost"]
    total_sav = cost_data["total_savings"]
    sav_pct = cost_data["savings_pct"]
    df = cost_data["breakdown_df"]

    # Notice
    st.caption("ℹ️ **Demonstration Pricing Notice**: All cost calculations represent estimated cloud compute spend (based on 730 hours/month per instance at baseline catalog pricing). These figures are intended for analytical rightsizing and do not reflect real AWS/Azure invoices.")

    # High-level KPIs
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Current Monthly Spend", f"${total_curr:,.2f}", delta="Baseline", delta_color="off")
    with c2:
        st.metric("Optimized Projected Spend", f"${total_opt:,.2f}", delta=f"-${total_sav:,.2f}", delta_color="normal")
    with c3:
        st.metric("Estimated Monthly Savings", f"${total_sav:,.2f}", delta=f"{sav_pct}% reduction", delta_color="normal")
    with c4:
        annual_sav = total_sav * 12
        st.metric("Annualized Reclaimable", f"${annual_sav:,.2f}", delta="12-month projection", delta_color="normal")

    st.markdown("<div style='height: 15px;'></div>", unsafe_allow_html=True)

    # Cost Comparison Chart
    col_g1, col_g2 = st.columns([3, 2])

    with col_g1:
        st.markdown("### Current vs Optimized Spend by Virtual Machine")
        if not df.empty:
            fig_bar = go.Figure(data=[
                go.Bar(name='Current Spend ($/mo)', x=df['name'], y=df['current_monthly_cost'], marker_color='#C77B62'),
                go.Bar(name='Optimized Spend ($/mo)', x=df['name'], y=df['optimized_monthly_cost'], marker_color='#244B3C')
            ])
            fig_bar.update_layout(
                barmode='group',
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                margin=dict(l=10, r=10, t=20, b=80),
                height=320,
                xaxis=dict(tickangle=-30),
                yaxis=dict(title="Monthly Cost ($)", gridcolor="#F0EDE4")
            )
            st.plotly_chart(fig_bar, use_container_width=True)

    with col_g2:
        st.markdown("### Spend Distribution by Waste Category")
        if not df.empty:
            cat_spend = df.groupby("classification")["current_monthly_cost"].sum().reset_index()
            fig_donut = px.pie(
                cat_spend, values="current_monthly_cost", names="classification",
                hole=0.45,
                color="classification",
                color_discrete_map={
                    "Idle": "#D97770",
                    "Underutilized": "#E9A15A",
                    "Normal": "#83A68B",
                    "High Utilization": "#C77B62"
                }
            )
            fig_donut.update_layout(
                paper_bgcolor="#FFFFFF",
                margin=dict(l=10, r=10, t=10, b=10),
                height=320
            )
            st.plotly_chart(fig_donut, use_container_width=True)

    # Cost Breakdown Table
    st.markdown("### Granular Rightsizing Financial Ledger")
    if not df.empty:
        disp_df = df[[
            "name", "allocated_cpu", "allocated_ram", "classification",
            "current_monthly_cost", "optimized_monthly_cost", "estimated_savings", "suggested_action"
        ]].copy()
        disp_df["Savings (%)"] = ((disp_df["estimated_savings"] / disp_df["current_monthly_cost"]) * 100).round(1).astype(str) + "%"
        disp_df.columns = [
            "VM Name", "vCPU", "RAM (GB)", "Resource State",
            "Current ($/mo)", "Optimized ($/mo)", "Savings ($/mo)", "Recommended Action", "Savings (%)"
        ]
        st.dataframe(disp_df, use_container_width=True, hide_index=True)
