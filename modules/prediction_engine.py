"""
Machine Learning Utilization Prediction Engine.
Uses Scikit-learn (Ridge / LinearRegression with lag and temporal features)
to predict future CPU & RAM utilization.
Evaluates model on historical holdout data and computes authentic MAE & RMSE metrics.
"""

import pandas as pd
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error
from datetime import timedelta
from database import get_db_connection

def train_and_predict_vm(vm_id: str, forecast_steps: int = 8):
    """
    Trains regression models for CPU and RAM for a specific VM.
    Features used:
    - Step index (linear trend)
    - Hour of day (cyclical / daily seasonality)
    - Lag 1 (previous utilization reading)
    - Rolling mean (short-term moving average)

    Returns:
    - history_df: historical timestamps, actual_cpu, actual_ram
    - forecast_df: future timestamps, pred_cpu, pred_ram
    - metrics: dict with MAE and RMSE for CPU and RAM
    - status: 'success' or error message if data insufficient
    """
    conn = get_db_connection()
    query = """
        SELECT timestamp, cpu_usage, memory_usage
        FROM vm_metrics
        WHERE vm_id = ?
        ORDER BY timestamp ASC
    """
    df = pd.read_sql_query(query, conn, params=(vm_id,))
    conn.close()

    if len(df) < 10:
        return None, None, None, f"Insufficient historical data: VM has only {len(df)} records. Minimum 10 required for training."

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp").reset_index(drop=True)

    # Feature Engineering
    df["step"] = np.arange(len(df))
    df["hour"] = df["timestamp"].dt.hour
    df["cpu_lag1"] = df["cpu_usage"].shift(1).bfill()
    df["ram_lag1"] = df["memory_usage"].shift(1).bfill()
    df["cpu_roll3"] = df["cpu_usage"].rolling(window=3, min_periods=1).mean()
    df["ram_roll3"] = df["memory_usage"].rolling(window=3, min_periods=1).mean()

    feature_cols_cpu = ["step", "hour", "cpu_lag1", "cpu_roll3"]
    feature_cols_ram = ["step", "hour", "ram_lag1", "ram_roll3"]

    # Train / Test split (80% train, 20% validation)
    split_idx = max(5, int(len(df) * 0.8))
    train_df = df.iloc[:split_idx]
    test_df = df.iloc[split_idx:]

    if len(test_df) < 2:
        test_df = df.tail(3)
        train_df = df.iloc[:-3]

    # CPU Model
    cpu_model = Ridge(alpha=1.0)
    cpu_model.fit(train_df[feature_cols_cpu], train_df["cpu_usage"])
    test_cpu_preds = cpu_model.predict(test_df[feature_cols_cpu])
    cpu_mae = round(float(mean_absolute_error(test_df["cpu_usage"], test_cpu_preds)), 2)
    cpu_rmse = round(float(root_mean_squared_error(test_df["cpu_usage"], test_cpu_preds)), 2)

    # RAM Model
    ram_model = Ridge(alpha=1.0)
    ram_model.fit(train_df[feature_cols_ram], train_df["memory_usage"])
    test_ram_preds = ram_model.predict(test_df[feature_cols_ram])
    ram_mae = round(float(mean_absolute_error(test_df["memory_usage"], test_ram_preds)), 2)
    ram_rmse = round(float(root_mean_squared_error(test_df["memory_usage"], test_ram_preds)), 2)

    # Refit on all historical data for forward forecasting
    cpu_model.fit(df[feature_cols_cpu], df["cpu_usage"])
    ram_model.fit(df[feature_cols_ram], df["memory_usage"])

    # Forecast into the future
    last_time = df["timestamp"].iloc[-1]
    last_step = df["step"].iloc[-1]
    last_cpu = df["cpu_usage"].iloc[-1]
    last_ram = df["memory_usage"].iloc[-1]
    last_cpu_roll = df["cpu_roll3"].iloc[-1]
    last_ram_roll = df["ram_roll3"].iloc[-1]

    future_records = []
    curr_time = last_time
    curr_step = last_step
    curr_cpu = last_cpu
    curr_ram = last_ram
    curr_cpu_roll = last_cpu_roll
    curr_ram_roll = last_ram_roll

    # Estimate time delta from data
    if len(df) > 1:
        time_diff = (df["timestamp"].iloc[-1] - df["timestamp"].iloc[-2])
    else:
        time_diff = timedelta(hours=6)

    for i in range(forecast_steps):
        curr_time += time_diff
        curr_step += 1
        curr_hour = curr_time.hour

        # Predict next step
        feat_cpu = pd.DataFrame([{"step": curr_step, "hour": curr_hour, "cpu_lag1": curr_cpu, "cpu_roll3": curr_cpu_roll}])
        feat_ram = pd.DataFrame([{"step": curr_step, "hour": curr_hour, "ram_lag1": curr_ram, "ram_roll3": curr_ram_roll}])

        pred_cpu = float(np.clip(cpu_model.predict(feat_cpu)[0], 0.0, 100.0))
        pred_ram = float(np.clip(ram_model.predict(feat_ram)[0], 0.0, 100.0))

        future_records.append({
            "timestamp": curr_time.strftime("%Y-%m-%d %H:%M:%S"),
            "predicted_cpu": round(pred_cpu, 2),
            "predicted_ram": round(pred_ram, 2)
        })

        # Update recursive lag
        curr_cpu = pred_cpu
        curr_ram = pred_ram
        curr_cpu_roll = (curr_cpu_roll * 2 + pred_cpu) / 3
        curr_ram_roll = (curr_ram_roll * 2 + pred_ram) / 3

    forecast_df = pd.DataFrame(future_records)
    history_df = df[["timestamp", "cpu_usage", "memory_usage"]].copy()
    history_df["timestamp"] = history_df["timestamp"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # In-sample fitted predictions on history for actual vs predicted visualization
    history_df["fitted_cpu"] = np.clip(cpu_model.predict(df[feature_cols_cpu]), 0.0, 100.0).round(2)
    history_df["fitted_ram"] = np.clip(ram_model.predict(df[feature_cols_ram]), 0.0, 100.0).round(2)

    eval_metrics = {
        "cpu_mae": cpu_mae,
        "cpu_rmse": cpu_rmse,
        "ram_mae": ram_mae,
        "ram_rmse": ram_rmse,
        "training_samples": len(df),
        "algorithm": "Ridge Linear Autoregressive"
    }

    return history_df, forecast_df, eval_metrics, "success"
