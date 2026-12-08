import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from modules.prediction_engine import train_and_predict_vm
from database import get_db_connection

def render_prediction():
    st.markdown("## Predictive Machine Learning Analytics")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Autoregressive time-series machine learning model to forecast compute and memory demand using historical utilization trends.</p>", unsafe_allow_html=True)

    conn = get_db_connection()
    vms_df = pd.read_sql_query("SELECT id, name FROM virtual_machines ORDER BY name ASC", conn)
    conn.close()

    if vms_df.empty:
        st.warning("No virtual machines available for prediction.")
        return

    # Select VM
    c1, c2 = st.columns([2, 1])
    with c1:
        vm_options = dict(zip(vms_df["id"], vms_df["name"]))
        selected_vm_id = st.selectbox(
            "Select Virtual Machine to Forecast:",
            options=list(vm_options.keys()),
            format_func=lambda x: f"{vm_options[x]} ({x})"
        )
    with c2:
        forecast_horizon = st.slider("Forecast Horizon (Steps Ahead):", min_value=4, max_value=16, value=8)

    # Run ML Model
    history_df, forecast_df, metrics, status = train_and_predict_vm(selected_vm_id, forecast_steps=forecast_horizon)

    if status != "success":
        st.error(status)
        return

    # Display Metrics Banner
    st.markdown("### Model Training & Validation Performance")
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric("Algorithm", metrics["algorithm"])
    with m2:
        st.metric("Training Samples", f"{metrics['training_samples']} records")
    with m3:
        st.metric("CPU MAE", f"{metrics['cpu_mae']}%", help="Mean Absolute Error on holdout validation data")
    with m4:
        st.metric("CPU RMSE", f"{metrics['cpu_rmse']}%", help="Root Mean Squared Error on holdout validation data")
    with m5:
        st.metric("RAM MAE", f"{metrics['ram_mae']}%", help="RAM Mean Absolute Error on holdout validation data")

    # Interactive Forecast Charts
    st.markdown("### Historical Telemetry vs Machine Learning Forecast")

    tab_cpu, tab_ram = st.tabs(["CPU Utilization Forecast", "RAM Utilization Forecast"])

    with tab_cpu:
        fig_cpu = go.Figure()
        # Actual Historical
        fig_cpu.add_trace(go.Scatter(
            x=history_df["timestamp"], y=history_df["cpu_usage"],
            mode='lines+markers', name='Actual Historical CPU',
            line=dict(color='#244B3C', width=2),
            marker=dict(size=4)
        ))
        # Fitted Historical
        fig_cpu.add_trace(go.Scatter(
            x=history_df["timestamp"], y=history_df["fitted_cpu"],
            mode='lines', name='Model Fitted Historical',
            line=dict(color='#83A68B', width=1.5, dash='dot')
        ))
        # Future Predictions
        fig_cpu.add_trace(go.Scatter(
            x=forecast_df["timestamp"], y=forecast_df["predicted_cpu"],
            mode='lines+markers', name='Predicted Future CPU',
            line=dict(color='#C77B62', width=2.5, dash='dash'),
            marker=dict(symbol='diamond', size=6, color='#C77B62')
        ))

        fig_cpu.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=360,
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis=dict(title="Timestamp", gridcolor="#F0EDE4"),
            yaxis=dict(title="CPU Utilization (%)", range=[0, 105], gridcolor="#F0EDE4"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_cpu, use_container_width=True)

    with tab_ram:
        fig_ram = go.Figure()
        # Actual Historical
        fig_ram.add_trace(go.Scatter(
            x=history_df["timestamp"], y=history_df["memory_usage"],
            mode='lines+markers', name='Actual Historical RAM',
            line=dict(color='#244B3C', width=2),
            marker=dict(size=4)
        ))
        # Fitted Historical
        fig_ram.add_trace(go.Scatter(
            x=history_df["timestamp"], y=history_df["fitted_ram"],
            mode='lines', name='Model Fitted Historical',
            line=dict(color='#83A68B', width=1.5, dash='dot')
        ))
        # Future Predictions
        fig_ram.add_trace(go.Scatter(
            x=forecast_df["timestamp"], y=forecast_df["predicted_ram"],
            mode='lines+markers', name='Predicted Future RAM',
            line=dict(color='#E9A15A', width=2.5, dash='dash'),
            marker=dict(symbol='diamond', size=6, color='#E9A15A')
        ))

        fig_ram.update_layout(
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            height=360,
            margin=dict(l=20, r=20, t=20, b=20),
            xaxis=dict(title="Timestamp", gridcolor="#F0EDE4"),
            yaxis=dict(title="Memory Utilization (%)", range=[0, 105], gridcolor="#F0EDE4"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        st.plotly_chart(fig_ram, use_container_width=True)

    # Forecast Data Table
    st.markdown("### Projected Compute Demands (Next Intervals)")
    st.dataframe(forecast_df.rename(columns={
        "timestamp": "Target Timestamp",
        "predicted_cpu": "Projected CPU (%)",
        "predicted_ram": "Projected RAM (%)"
    }), use_container_width=True, hide_index=True)
