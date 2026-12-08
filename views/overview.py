import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from database import get_db_connection
from modules.ui_components import render_kpi
from modules.waste_analyzer import analyze_vm_waste
from modules.cost_calculator import calculate_costs

def render_overview():
    st.markdown("## CloudSentry System Overview")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Real-time compute topology, capacity telemetry, and cost optimization posture.</p>", unsafe_allow_html=True)

    # 1. Fetch live metrics from DB
    waste_df = analyze_vm_waste()
    cost_summary = calculate_costs()

    conn = get_db_connection()
    vms_df = pd.read_sql_query("SELECT * FROM virtual_machines", conn)
    metrics_df = pd.read_sql_query("SELECT * FROM vm_metrics ORDER BY timestamp ASC", conn)
    alerts_df = pd.read_sql_query("SELECT * FROM alerts ORDER BY timestamp DESC LIMIT 5", conn)
    activity_df = pd.read_sql_query("SELECT * FROM activity_logs ORDER BY timestamp DESC LIMIT 6", conn)
    conn.close()

    if vms_df.empty:
        st.warning("No virtual machine infrastructure detected. Please load initial data.")
        return

    # Aggregate KPIs
    total_vms = len(vms_df)
    active_vms = len(vms_df[vms_df["status"] == "Active"])
    idle_count = len(waste_df[waste_df["classification"] == "Idle"]) if not waste_df.empty else 0
    under_count = len(waste_df[waste_df["classification"] == "Underutilized"]) if not waste_df.empty else 0
    
    avg_cpu = round(metrics_df["cpu_usage"].mean(), 1) if not metrics_df.empty else 0.0
    avg_ram = round(metrics_df["memory_usage"].mean(), 1) if not metrics_df.empty else 0.0
    monthly_cost = cost_summary["total_current_cost"]
    potential_savings = cost_summary["total_savings"]

    # Top Summary Cards (7 required)
    c1, c2, c3, c4, c5, c6, c7 = st.columns(7)
    with c1:
        st.markdown(render_kpi("Total VMs", str(total_vms), "Registered instances"), unsafe_allow_html=True)
    with c2:
        st.markdown(render_kpi("Active VMs", str(active_vms), f"{round(active_vms/total_vms*100 if total_vms else 0)}% online"), unsafe_allow_html=True)
    with c3:
        st.markdown(render_kpi("Idle VMs", str(idle_count), "Zero compute detected", "#D97770"), unsafe_allow_html=True)
    with c4:
        st.markdown(render_kpi("Underutilized", str(under_count), "Over-provisioned", "#E9A15A"), unsafe_allow_html=True)
    with c5:
        st.markdown(render_kpi("Avg CPU", f"{avg_cpu}%", "Across cluster"), unsafe_allow_html=True)
    with c6:
        st.markdown(render_kpi("Avg RAM", f"{avg_ram}%", "Across cluster"), unsafe_allow_html=True)
    with c7:
        st.markdown(render_kpi("Est. Monthly Cost", f"${monthly_cost:,.2f}", f"${potential_savings:,.0f} reclaimable", "#C77B62"), unsafe_allow_html=True)

    st.markdown("<div style='height: 15px;'></div>", unsafe_allow_html=True)

    # 2. Charts: CPU & RAM utilization lines
    col_chart1, col_chart2 = st.columns(2)

    with col_chart1:
        st.markdown("### Cluster CPU Utilization (Sustained History)")
        if not metrics_df.empty:
            # Aggregate average CPU by timestamp
            cpu_trend = metrics_df.groupby("timestamp")["cpu_usage"].mean().reset_index()
            fig_cpu = px.line(
                cpu_trend, x="timestamp", y="cpu_usage",
                labels={"cpu_usage": "Avg CPU (%)", "timestamp": "Timestamp"},
                color_discrete_sequence=["#244B3C"]
            )
            fig_cpu.update_layout(
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                margin=dict(l=20, r=20, t=20, b=20),
                height=280,
                xaxis=dict(showgrid=True, gridcolor="#F0EDE4"),
                yaxis=dict(range=[0, 100], showgrid=True, gridcolor="#F0EDE4")
            )
            st.plotly_chart(fig_cpu, use_container_width=True)

    with col_chart2:
        st.markdown("### Cluster RAM Utilization (Sustained History)")
        if not metrics_df.empty:
            ram_trend = metrics_df.groupby("timestamp")["memory_usage"].mean().reset_index()
            fig_ram = px.line(
                ram_trend, x="timestamp", y="memory_usage",
                labels={"memory_usage": "Avg RAM (%)", "timestamp": "Timestamp"},
                color_discrete_sequence=["#83A68B"]
            )
            fig_ram.update_layout(
                paper_bgcolor="#FFFFFF",
                plot_bgcolor="#FFFFFF",
                margin=dict(l=20, r=20, t=20, b=20),
                height=280,
                xaxis=dict(showgrid=True, gridcolor="#F0EDE4"),
                yaxis=dict(range=[0, 100], showgrid=True, gridcolor="#F0EDE4")
            )
            st.plotly_chart(fig_ram, use_container_width=True)

    # 3. VM Status Distribution & Cost Overview
    col_status, col_cost = st.columns(2)

    with col_status:
        st.markdown("### VM Resource Waste Profile")
        if not waste_df.empty:
            status_counts = waste_df["classification"].value_counts().reset_index()
            status_counts.columns = ["Classification", "Count"]
            color_map = {
                "Idle": "#D97770",
                "Underutilized": "#E9A15A",
                "Normal": "#83A68B",
                "High Utilization": "#C77B62"
            }
            fig_pie = px.pie(
                status_counts, values="Count", names="Classification",
                color="Classification",
                color_discrete_map=color_map,
                hole=0.45
            )
            fig_pie.update_layout(
                paper_bgcolor="#FFFFFF",
                margin=dict(l=10, r=10, t=10, b=10),
                height=260,
                showlegend=True
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    with col_cost:
        st.markdown("### Estimated Cloud Spend vs Potential Optimized")
        fig_cost = go.Figure(data=[
            go.Bar(name='Current Spend', x=['Total Spend'], y=[cost_summary['total_current_cost']], marker_color='#C77B62'),
            go.Bar(name='Optimized Spend', x=['Total Spend'], y=[cost_summary['total_optimized_cost']], marker_color='#244B3C'),
            go.Bar(name='Potential Savings', x=['Total Spend'], y=[cost_summary['total_savings']], marker_color='#83A68B')
        ])
        fig_cost.update_layout(
            barmode='group',
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            margin=dict(l=20, r=20, t=20, b=20),
            height=260,
            yaxis=dict(title="Estimated Monthly Cost (USD)", gridcolor="#F0EDE4")
        )
        st.plotly_chart(fig_cost, use_container_width=True)

    # 4. Recent Alerts & System Activity
    col_act1, col_act2 = st.columns(2)

    with col_act1:
        st.markdown("### Recent Infrastructure Alerts")
        if alerts_df.empty:
            st.info("No active alerts logged.")
        else:
            for _, alert in alerts_df.iterrows():
                sev_color = "#D97770" if alert["severity"] == "CRITICAL" else ("#E9A15A" if alert["severity"] == "WARNING" else "#83A68B")
                st.markdown(f"""
                <div style="background-color: #FFFFFF; border-left: 4px solid {sev_color}; padding: 10px 14px; border-radius: 4px; margin-bottom: 8px; border: 1px solid #E2DED4; border-left-width: 4px;">
                    <strong style="color: {sev_color};">[{alert['severity']}]</strong> {alert['message']}
                    <div style="font-size: 0.78rem; color: #8A9A90; margin-top: 3px;">{alert['timestamp']} • Target: {alert['vm_id'] or 'Cluster'}</div>
                </div>
                """, unsafe_allow_html=True)

    with col_act2:
        st.markdown("### Audit Trail & System Activity")
        if activity_df.empty:
            st.info("No activity records available.")
        else:
            for _, act in activity_df.iterrows():
                st.markdown(f"""
                <div style="background-color: #FFFFFF; padding: 10px 14px; border-radius: 6px; margin-bottom: 8px; border: 1px solid #E2DED4;">
                    <strong>{act['username']}</strong>: {act['action']}
                    <div style="font-size: 0.82rem; color: #6C7A72;">{act['details']}</div>
                    <div style="font-size: 0.75rem; color: #8A9A90; margin-top: 3px;">{act['timestamp']}</div>
                </div>
                """, unsafe_allow_html=True)
