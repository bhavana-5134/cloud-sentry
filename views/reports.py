import streamlit as st
import pandas as pd
from database import get_db_connection, log_activity
from modules.waste_analyzer import analyze_vm_waste
from modules.cost_calculator import calculate_costs
from permissions import enforce_permission

def render_reports(user_role: str, username: str, user_id: int):
    enforce_permission(user_role, "view_reports")

    st.markdown("## Cloud Governance & Exportable Reports")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Export auditable cloud telemetry, waste classifications, financial rightsizing models, and inventory logs in CSV format.</p>", unsafe_allow_html=True)

    conn = get_db_connection()
    vms_df = pd.read_sql_query("SELECT * FROM virtual_machines", conn)
    metrics_df = pd.read_sql_query("SELECT * FROM vm_metrics ORDER BY timestamp DESC", conn)
    conn.close()

    waste_df = analyze_vm_waste()
    cost_summary = calculate_costs()

    st.markdown("### Available Executive & Technical Reports")

    col1, col2 = st.columns(2)

    # 1. VM Monitoring Report
    with col1:
        st.markdown("""
        <div style="background-color: #FFFFFF; border: 1px solid #E2DED4; border-radius: 8px; padding: 18px; margin-bottom: 15px;">
            <h4 style="margin-top: 0; color: #244B3C;">1. VM Fleet Inventory Report</h4>
            <p style="font-size: 0.88rem; color: #6C7A72;">Comprehensive inventory of all registered instances, specifications (vCPU, RAM, Disk), assigned accounts, and hourly tariff structures.</p>
        </div>
        """, unsafe_allow_html=True)
        if not vms_df.empty:
            csv_vms = vms_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download VM Inventory (CSV)",
                data=csv_vms,
                file_name="cloudsentry_vm_inventory_report.csv",
                mime="text/csv",
                on_click=lambda: log_activity(username, "DOWNLOAD_REPORT", "Downloaded VM Inventory Report", user_id)
            )

    # 2. Resource Utilization Report
    with col2:
        st.markdown("""
        <div style="background-color: #FFFFFF; border: 1px solid #E2DED4; border-radius: 8px; padding: 18px; margin-bottom: 15px;">
            <h4 style="margin-top: 0; color: #244B3C;">2. Telemetry & Utilization Report</h4>
            <p style="font-size: 0.88rem; color: #6C7A72;">Granular historical time-series readings for CPU and RAM consumption across the compute fleet for trend analytics.</p>
        </div>
        """, unsafe_allow_html=True)
        if not metrics_df.empty:
            csv_metrics = metrics_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Telemetry Records (CSV)",
                data=csv_metrics,
                file_name="cloudsentry_telemetry_utilization_report.csv",
                mime="text/csv",
                on_click=lambda: log_activity(username, "DOWNLOAD_REPORT", "Downloaded Telemetry Report", user_id)
            )

    col3, col4 = st.columns(2)

    # 3. Waste Detection Report
    with col3:
        st.markdown("""
        <div style="background-color: #FFFFFF; border: 1px solid #E2DED4; border-radius: 8px; padding: 18px; margin-bottom: 15px;">
            <h4 style="margin-top: 0; color: #244B3C;">3. Waste & Underutilization Report</h4>
            <p style="font-size: 0.88rem; color: #6C7A72;">Detailed algorithmic classification output identifying idle instances, sustained low usage, and priority triage.</p>
        </div>
        """, unsafe_allow_html=True)
        if not waste_df.empty:
            csv_waste = waste_df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Waste Analysis (CSV)",
                data=csv_waste,
                file_name="cloudsentry_waste_analysis_report.csv",
                mime="text/csv",
                on_click=lambda: log_activity(username, "DOWNLOAD_REPORT", "Downloaded Waste Detection Report", user_id)
            )

    # 4. Cost Optimization Report
    with col4:
        st.markdown("""
        <div style="background-color: #FFFFFF; border: 1px solid #E2DED4; border-radius: 8px; padding: 18px; margin-bottom: 15px;">
            <h4 style="margin-top: 0; color: #244B3C;">4. Financial Rightsizing Report</h4>
            <p style="font-size: 0.88rem; color: #6C7A72;">Financial modeling comparing baseline monthly spend against rightsized potential with percentage savings.</p>
        </div>
        """, unsafe_allow_html=True)
        if not cost_summary["breakdown_df"].empty:
            csv_cost = cost_summary["breakdown_df"].to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Download Cost Optimization (CSV)",
                data=csv_cost,
                file_name="cloudsentry_cost_optimization_report.csv",
                mime="text/csv",
                on_click=lambda: log_activity(username, "DOWNLOAD_REPORT", "Downloaded Cost Optimization Report", user_id)
            )
