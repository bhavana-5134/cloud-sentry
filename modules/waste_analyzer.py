"""
Waste Analyzer Module.
Applies rule-based classification over sustained historical metrics:
- Idle: CPU < 5% and RAM < 15% across sustained historical readings
- Underutilized: CPU < 25% and RAM < 35%
- High Utilization: CPU > 80% or RAM > 80%
- Normal: Balances utilization within optimal safe boundaries
"""

import pandas as pd
from database import get_db_connection

def analyze_vm_waste(threshold_idle_cpu=5.0, threshold_idle_ram=15.0, threshold_under_cpu=25.0, threshold_under_ram=35.0, threshold_high=80.0):
    """
    Evaluates all VMs against their historical utilization profile.
    Returns a structured DataFrame with metrics, classification, sustained duration, and actionable recommendations.
    """
    conn = get_db_connection()
    vms_df = pd.read_sql_query("SELECT * FROM virtual_machines", conn)
    metrics_df = pd.read_sql_query("SELECT * FROM vm_metrics ORDER BY timestamp ASC", conn)
    conn.close()

    if vms_df.empty or metrics_df.empty:
        return pd.DataFrame()

    analysis_results = []

    for _, vm in vms_df.iterrows():
        vm_id = vm["id"]
        vm_metrics = metrics_df[metrics_df["vm_id"] == vm_id]

        if vm_metrics.empty:
            continue

        # Look at the most recent readings (e.g. up to 20 samples)
        recent_samples = vm_metrics.tail(20)
        avg_cpu = round(recent_samples["cpu_usage"].mean(), 2)
        avg_ram = round(recent_samples["memory_usage"].mean(), 2)
        latest_cpu = round(recent_samples["cpu_usage"].iloc[-1], 2)
        latest_ram = round(recent_samples["memory_usage"].iloc[-1], 2)
        sample_count = len(recent_samples)

        # Rule evaluation
        # Rule 1: Idle sustained
        is_all_idle = (recent_samples["cpu_usage"] < threshold_idle_cpu).all() and (recent_samples["memory_usage"] < threshold_idle_ram).all()
        # Rule 2: Underutilized sustained
        is_all_under = (recent_samples["cpu_usage"] < threshold_under_cpu).mean() >= 0.8 and (recent_samples["memory_usage"] < threshold_under_ram).mean() >= 0.8
        # Rule 3: High utilization
        is_high = (recent_samples["cpu_usage"] > threshold_high).mean() >= 0.5 or (recent_samples["memory_usage"] > threshold_high).mean() >= 0.5

        if is_all_idle or (avg_cpu < threshold_idle_cpu and avg_ram < threshold_idle_ram):
            classification = "Idle"
            duration = f"Sustained over {sample_count * 6} hours"
            action = "Shut down unused VM or migrate to cold snapshot storage."
            improvement = "100% cost elimination on idle compute"
            potential_saving_ratio = 1.0
            priority = "Critical"
        elif is_all_under or (avg_cpu < threshold_under_cpu and avg_ram < threshold_under_ram):
            classification = "Underutilized"
            duration = f"Sustained over {sample_count * 6} hours"
            action = f"Downscale instance: reduce CPU from {vm['allocated_cpu']} to {max(1, vm['allocated_cpu'] // 2)} cores and RAM from {vm['allocated_ram']}GB to {max(2.0, vm['allocated_ram'] / 2)}GB."
            improvement = "Reclaim 50% over-provisioned capacity"
            potential_saving_ratio = 0.50
            priority = "High"
        elif is_high:
            classification = "High Utilization"
            duration = f"Observed over recent {sample_count * 6} hours"
            action = "Monitor bottleneck; prepare horizontal autoscaling or upscale CPU/RAM to prevent degradation."
            improvement = "Prevent latency spikes and SLO breaches"
            potential_saving_ratio = 0.0
            priority = "Medium"
        else:
            classification = "Normal"
            duration = f"Stable over {sample_count * 6} hours"
            action = "Resource sizing matches current workload demand. No changes required."
            improvement = "Optimal capacity efficiency"
            potential_saving_ratio = 0.0
            priority = "Low"

        monthly_current_cost = round(vm["hourly_cost"] * 730, 2)
        estimated_savings = round(monthly_current_cost * potential_saving_ratio, 2)

        analysis_results.append({
            "vm_id": vm_id,
            "name": vm["name"],
            "os": vm["os"],
            "allocated_cpu": vm["allocated_cpu"],
            "allocated_ram": vm["allocated_ram"],
            "avg_cpu": avg_cpu,
            "avg_ram": avg_ram,
            "latest_cpu": latest_cpu,
            "latest_ram": latest_ram,
            "duration": duration,
            "classification": classification,
            "suggested_action": action,
            "improvement": improvement,
            "current_monthly_cost": monthly_current_cost,
            "estimated_savings": estimated_savings,
            "priority": priority
        })

    return pd.DataFrame(analysis_results)

def sync_waste_recommendations_to_db():
    """Generates and syncs fresh waste recommendations into the SQLite recommendations table."""
    df = analyze_vm_waste()
    if df.empty:
        return

    conn = get_db_connection()
    cursor = conn.cursor()

    for _, row in df.iterrows():
        if row["classification"] in ["Idle", "Underutilized", "High Utilization"]:
            # Check if pending recommendation exists
            cursor.execute(
                "SELECT id FROM recommendations WHERE vm_id = ? AND issue LIKE ? AND status = 'Pending'",
                (row["vm_id"], f"%{row['classification']}%")
            )
            if not cursor.fetchone():
                cursor.execute("""
                    INSERT INTO recommendations (vm_id, issue, recommended_action, expected_improvement, estimated_monthly_savings, priority, status)
                    VALUES (?, ?, ?, ?, ?, ?, 'Pending')
                """, (
                    row["vm_id"],
                    f"{row['classification']} Resource Detection (Avg CPU: {row['avg_cpu']}%, RAM: {row['avg_ram']}%)",
                    row["suggested_action"],
                    row["improvement"],
                    row["estimated_savings"],
                    row["priority"]
                ))

    conn.commit()
    conn.close()
