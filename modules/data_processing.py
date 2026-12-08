import os
import pandas as pd
from datetime import datetime, timedelta
import random
from database import get_db_connection, log_activity

SAMPLE_CSV_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dataset", "sample_vm_data.csv")

def generate_sample_dataset_if_missing():
    """Generates a rich, realistic simulated VM utilization dataset if not present."""
    if os.path.exists(SAMPLE_CSV_PATH):
        return

    vm_configs = [
        {"vm_id": "vm-prod-web-01", "name": "Prod Web Cluster 01", "os": "Ubuntu 22.04 LTS", "cpu": 8, "ram": 32, "storage": 256, "cost": 0.38, "pattern": "high", "assigned_role": "developer"},
        {"vm_id": "vm-prod-api-02", "name": "API Gateway Node 02", "os": "Ubuntu 22.04 LTS", "cpu": 4, "ram": 16, "storage": 128, "cost": 0.22, "pattern": "normal", "assigned_role": "developer"},
        {"vm_id": "vm-db-primary-03", "name": "Postgres Primary DB", "os": "RHEL 9.1", "cpu": 16, "ram": 64, "storage": 1024, "cost": 0.85, "pattern": "high", "assigned_role": "admin"},
        {"vm_id": "vm-analytics-04", "name": "Spark Analytics Node", "os": "Debian 12", "cpu": 8, "ram": 32, "storage": 512, "cost": 0.45, "pattern": "underutilized", "assigned_role": "manager"},
        {"vm_id": "vm-staging-web-05", "name": "Staging Web Environment", "os": "Ubuntu 22.04 LTS", "cpu": 4, "ram": 16, "storage": 100, "cost": 0.20, "pattern": "underutilized", "assigned_role": "developer"},
        {"vm_id": "vm-dev-sandbox-06", "name": "Dev Sandbox Legacy", "os": "CentOS Stream 9", "cpu": 4, "ram": 16, "storage": 80, "cost": 0.18, "pattern": "idle", "assigned_role": "developer"},
        {"vm_id": "vm-qa-testing-07", "name": "QA Automation Runner", "os": "Windows Server 2022", "cpu": 8, "ram": 32, "storage": 200, "cost": 0.52, "pattern": "normal", "assigned_role": "developer"},
        {"vm_id": "vm-backup-repo-08", "name": "Cold Storage Backup Proxy", "os": "Alpine Linux", "cpu": 2, "ram": 8, "storage": 2048, "cost": 0.15, "pattern": "idle", "assigned_role": "admin"},
        {"vm_id": "vm-redis-cache-09", "name": "Redis Distributed Cache", "os": "Ubuntu 22.04 LTS", "cpu": 4, "ram": 16, "storage": 64, "cost": 0.24, "pattern": "normal", "assigned_role": "developer"},
        {"vm_id": "vm-ml-training-10", "name": "ML Inference Server", "os": "Ubuntu 22.04 LTS", "cpu": 16, "ram": 64, "storage": 512, "cost": 0.95, "pattern": "high", "assigned_role": "developer"},
        {"vm_id": "vm-ci-agent-11", "name": "CI/CD Ephemeral Runner", "os": "Debian 12", "cpu": 4, "ram": 8, "storage": 100, "cost": 0.14, "pattern": "idle", "assigned_role": "developer"},
        {"vm_id": "vm-monitoring-12", "name": "Prometheus/Grafana Server", "os": "Ubuntu 22.04 LTS", "cpu": 4, "ram": 16, "storage": 250, "cost": 0.25, "pattern": "normal", "assigned_role": "admin"}
    ]

    records = []
    base_time = datetime.now() - timedelta(days=7)

    # Generate 7 days of 6-hour interval metric data points (28 readings per VM)
    for step in range(29):
        current_time = base_time + timedelta(hours=step * 6)
        time_str = current_time.strftime("%Y-%m-%d %H:%M:%S")

        for vm in vm_configs:
            pattern = vm["pattern"]
            if pattern == "idle":
                cpu = round(random.uniform(1.2, 4.5), 2)
                mem = round(random.uniform(5.0, 11.0), 2)
            elif pattern == "underutilized":
                cpu = round(random.uniform(8.0, 18.0), 2)
                mem = round(random.uniform(14.0, 24.0), 2)
            elif pattern == "normal":
                cpu = round(random.uniform(40.0, 68.0), 2)
                mem = round(random.uniform(45.0, 72.0), 2)
            else: # high
                cpu = round(random.uniform(82.0, 96.5), 2)
                mem = round(random.uniform(80.0, 95.0), 2)

            records.append({
                "timestamp": time_str,
                "vm_id": vm["vm_id"],
                "vm_name": vm["name"],
                "os": vm["os"],
                "cpu_usage": cpu,
                "memory_usage": mem,
                "allocated_cpu": vm["cpu"],
                "allocated_memory": vm["ram"],
                "storage": vm["storage"],
                "hourly_cost": vm["cost"]
            })

    df = pd.DataFrame(records)
    df.to_csv(SAMPLE_CSV_PATH, index=False)

def seed_database_from_csv(csv_path: str = SAMPLE_CSV_PATH, upload_user: str = "SYSTEM"):
    """
    Parses, validates, and ingests VM and Metric records into SQLite.
    Protects against duplicate VM insertions and metric records.
    """
    if not os.path.exists(csv_path):
        generate_sample_dataset_if_missing()

    df = pd.read_csv(csv_path)

    # 1. Validation
    required_cols = {"timestamp", "vm_id", "vm_name", "cpu_usage", "memory_usage", "allocated_cpu", "allocated_memory", "storage", "hourly_cost"}
    if not required_cols.issubset(set(df.columns)):
        missing = required_cols - set(df.columns)
        return False, f"Missing required columns in CSV: {missing}"

    # Drop nulls and sanitize
    df = df.dropna(subset=["timestamp", "vm_id", "cpu_usage", "memory_usage"]).copy()
    df["cpu_usage"] = pd.to_numeric(df["cpu_usage"], errors="coerce").fillna(0.0).clip(0, 100)
    df["memory_usage"] = pd.to_numeric(df["memory_usage"], errors="coerce").fillna(0.0).clip(0, 100)
    df["allocated_cpu"] = pd.to_numeric(df["allocated_cpu"], errors="coerce").fillna(2).astype(int)
    df["allocated_memory"] = pd.to_numeric(df["allocated_memory"], errors="coerce").fillna(4.0)
    df["storage"] = pd.to_numeric(df["storage"], errors="coerce").fillna(50.0)
    df["hourly_cost"] = pd.to_numeric(df["hourly_cost"], errors="coerce").fillna(0.10)

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get developer user id for default assignment
    cursor.execute("SELECT id FROM users WHERE username = 'developer'")
    dev_user = cursor.fetchone()
    dev_id = dev_user["id"] if dev_user else None

    # Upsert Virtual Machines
    unique_vms = df.drop_duplicates(subset=["vm_id"])
    for _, row in unique_vms.iterrows():
        vm_id = str(row["vm_id"]).strip()
        vm_name = str(row["vm_name"]).strip()
        os_name = str(row.get("os", "Ubuntu 22.04 LTS")).strip()
        allocated_cpu = int(row["allocated_cpu"])
        allocated_ram = float(row["allocated_memory"])
        storage = float(row["storage"])
        cost = float(row["hourly_cost"])

        cursor.execute("SELECT id FROM virtual_machines WHERE id = ?", (vm_id,))
        exists = cursor.fetchone()
        if not exists:
            cursor.execute("""
                INSERT INTO virtual_machines (id, name, os, allocated_cpu, allocated_ram, allocated_storage, hourly_cost, status, assigned_to)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?)
            """, (vm_id, vm_name, os_name, allocated_cpu, allocated_ram, storage, cost, dev_id))
        else:
            cursor.execute("""
                UPDATE virtual_machines 
                SET name = ?, os = ?, allocated_cpu = ?, allocated_ram = ?, allocated_storage = ?, hourly_cost = ?
                WHERE id = ?
            """, (vm_name, os_name, allocated_cpu, allocated_ram, storage, cost, vm_id))

    # Insert metrics (prevent duplicates by checking (vm_id, timestamp))
    for _, row in df.iterrows():
        cursor.execute("SELECT id FROM vm_metrics WHERE vm_id = ? AND timestamp = ?", (row["vm_id"], row["timestamp"]))
        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO vm_metrics (vm_id, timestamp, cpu_usage, memory_usage)
                VALUES (?, ?, ?, ?)
            """, (row["vm_id"], row["timestamp"], float(row["cpu_usage"]), float(row["memory_usage"])))

    conn.commit()
    conn.close()

    log_activity(upload_user, "DATASET_INGESTION", f"Ingested {len(df)} metrics across {len(unique_vms)} VMs from CSV.")
    return True, f"Successfully processed {len(df)} records for {len(unique_vms)} virtual machines."
