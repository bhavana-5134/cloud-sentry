import streamlit as st
import pandas as pd
from modules.waste_analyzer import analyze_vm_waste, sync_waste_recommendations_to_db
from permissions import has_permission

def render_waste_detection(user_role: str):
    st.markdown("## Rule-Based Cloud Waste & Inefficiency Detection")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Algorithmic analysis of sustained utilization patterns to detect idle, over-provisioned, and under-utilized cloud instances.</p>", unsafe_allow_html=True)

    # Threshold configuration in expander
    with st.expander("⚙️ Customize Waste Detection Thresholds", expanded=False):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            idle_cpu = st.slider("Idle Max CPU (%)", 1.0, 15.0, 5.0, 0.5)
        with c2:
            idle_ram = st.slider("Idle Max RAM (%)", 5.0, 25.0, 15.0, 1.0)
        with c3:
            under_cpu = st.slider("Underutilized Max CPU (%)", 10.0, 40.0, 25.0, 1.0)
        with c4:
            under_ram = st.slider("Underutilized Max RAM (%)", 15.0, 50.0, 35.0, 1.0)

    # Run analysis
    df = analyze_vm_waste(
        threshold_idle_cpu=idle_cpu,
        threshold_idle_ram=idle_ram,
        threshold_under_cpu=under_cpu,
        threshold_under_ram=under_ram
    )

    if df.empty:
        st.info("No compute metrics available for waste evaluation.")
        return

    # Counts
    idle_df = df[df["classification"] == "Idle"]
    under_df = df[df["classification"] == "Underutilized"]
    high_df = df[df["classification"] == "High Utilization"]
    normal_df = df[df["classification"] == "Normal"]

    # Summary row
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("Idle Instances (Severe Waste)", len(idle_df), delta=f"${idle_df['estimated_savings'].sum():,.0f}/mo recoverable", delta_color="inverse")
    with k2:
        st.metric("Underutilized (Over-provisioned)", len(under_df), delta=f"${under_df['estimated_savings'].sum():,.0f}/mo recoverable", delta_color="inverse")
    with k3:
        st.metric("High Utilization (Potential Bottleneck)", len(high_df), delta="At-risk capacity", delta_color="off")
    with k4:
        st.metric("Optimally Right-Sized", len(normal_df), delta="Normal operations", delta_color="normal")

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # Sync recommendations button for admin / manager
    if has_permission(user_role, "manage_recommendations"):
        if st.button("🔄 Sync Waste Findings to Recommendation Center"):
            sync_waste_recommendations_to_db()
            st.success("Synchronized detected waste issues to the Recommendation Center for review!")

    # Detailed Table
    st.markdown("### Sustained Workload Waste Analysis")
    
    # Format display columns
    display_df = df[[
        "name", "avg_cpu", "avg_ram", "duration", "classification",
        "suggested_action", "current_monthly_cost", "estimated_savings", "priority"
    ]].copy()
    display_df.columns = [
        "VM Name", "Avg CPU (%)", "Avg RAM (%)", "Sustained Duration", "Classification",
        "Suggested Action", "Current Cost ($/mo)", "Est. Savings ($/mo)", "Priority"
    ]

    st.dataframe(display_df, use_container_width=True, hide_index=True)

    # Architectural Explanation Notice
    st.info("💡 **Detection Principle**: CloudSentry uses multi-period window rolling averages rather than instantaneous spikes or transient drops. A virtual machine is only flagged as 'Idle' or 'Underutilized' when utilization remains depressed continuously across multiple telemetry collection intervals.")
