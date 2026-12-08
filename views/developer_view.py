import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database import get_db_connection
from permissions import enforce_permission

def render_developer_view(user_id: int, username: str):
    st.markdown(f"## Developer Console • Assigned Instances ({username})")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Isolated telemetry, hardware metrics, and performance threshold tracking for your assigned virtual machines.</p>", unsafe_allow_html=True)

    conn = get_db_connection()
    # Query ONLY VMs assigned to this specific developer (backend security filter)
    assigned_vms = pd.read_sql_query("""
        SELECT * FROM virtual_machines WHERE assigned_to = ?
    """, conn, params=(user_id,))

    if assigned_vms.empty:
        st.info(f"No virtual machines are currently assigned to developer '{username}'. Contact your Administrator to delegate compute instances.")
        conn.close()
        return

    vm_ids = assigned_vms["id"].tolist()
    placeholders = ",".join(["?"] * len(vm_ids))
    
    # Historical telemetry for assigned VMs only
    metrics_query = f"""
        SELECT * FROM vm_metrics 
        WHERE vm_id IN ({placeholders})
        ORDER BY timestamp ASC
    """
    metrics_df = pd.read_sql_query(metrics_query, conn, params=vm_ids)
    
    # Alerts relevant to assigned VMs
    alerts_query = f"""
        SELECT * FROM alerts 
        WHERE vm_id IN ({placeholders})
        ORDER BY timestamp DESC
    """
    alerts_df = pd.read_sql_query(alerts_query, conn, params=vm_ids)
    conn.close()

    # KPI summary for developer
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric("My Assigned VMs", len(assigned_vms))
    with k2:
        latest_avg_cpu = round(metrics_df["cpu_usage"].tail(len(assigned_vms)).mean(), 1) if not metrics_df.empty else 0.0
        st.metric("Avg Assigned CPU", f"{latest_avg_cpu}%")
    with k3:
        latest_avg_ram = round(metrics_df["memory_usage"].tail(len(assigned_vms)).mean(), 1) if not metrics_df.empty else 0.0
        st.metric("Avg Assigned RAM", f"{latest_avg_ram}%")
    with k4:
        st.metric("Assigned Alerts", len(alerts_df))

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)

    # Detailed assigned instances table
    st.markdown("### Assigned Virtual Machine Hardware Specifications")
    st.dataframe(assigned_vms[[
        "id", "name", "os", "allocated_cpu", "allocated_ram", "allocated_storage", "status"
    ]].rename(columns={
        "id": "VM ID", "name": "Name", "os": "OS",
        "allocated_cpu": "vCPU Cores", "allocated_ram": "RAM (GB)",
        "allocated_storage": "Storage (GB)", "status": "Current State"
    }), use_container_width=True, hide_index=True)

    st.markdown("---")

    # Instance-specific deep dive
    st.markdown("### Instance Telemetry & Trend Inspector")
    selected_vm = st.selectbox("Select VM to Inspect", vm_ids, format_func=lambda x: f"{x} - {assigned_vms[assigned_vms['id']==x]['name'].values[0]}")
    vm_telemetry = metrics_df[metrics_df["vm_id"] == selected_vm]

    if not vm_telemetry.empty:
        c_chart1, c_chart2 = st.columns(2)
        with c_chart1:
            st.markdown(f"**CPU Utilization History ({selected_vm})**")
            fig_cpu = px.line(vm_telemetry, x="timestamp", y="cpu_usage", color_discrete_sequence=["#244B3C"])
            fig_cpu.update_layout(paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", height=280, yaxis=dict(range=[0, 100], gridcolor="#F0EDE4"), xaxis=dict(gridcolor="#F0EDE4"))
            st.plotly_chart(fig_cpu, use_container_width=True)

        with c_chart2:
            st.markdown(f"**RAM Utilization History ({selected_vm})**")
            fig_ram = px.line(vm_telemetry, x="timestamp", y="memory_usage", color_discrete_sequence=["#83A68B"])
            fig_ram.update_layout(paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF", height=280, yaxis=dict(range=[0, 100], gridcolor="#F0EDE4"), xaxis=dict(gridcolor="#F0EDE4"))
            st.plotly_chart(fig_ram, use_container_width=True)

    # Relevant Alerts
    st.markdown("### Assigned Infrastructure Alerts")
    vm_alerts = alerts_df[alerts_df["vm_id"] == selected_vm]
    if vm_alerts.empty:
        st.info(f"No active alerts for {selected_vm}. All health checks passing.")
    else:
        for _, al in vm_alerts.iterrows():
            st.markdown(f"""
            <div style="background-color: #FFFFFF; border-left: 4px solid #E9A15A; padding: 10px 14px; border-radius: 4px; margin-bottom: 8px; border: 1px solid #E2DED4; border-left-width: 4px;">
                <strong>[{al['severity']}] {al['alert_type']}:</strong> {al['message']}
                <div style="font-size: 0.75rem; color: #8A9A90; margin-top: 2px;">{al['timestamp']}</div>
            </div>
            """, unsafe_allow_html=True)
