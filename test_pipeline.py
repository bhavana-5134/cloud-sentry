import sys
import os

# Add scratch path
sys.path.append(r"C:\Users\ASUS\.gemini\antigravity\scratch\CloudSentry")

from database import init_db, get_db_connection
from auth import seed_demo_users, authenticate_user
from modules.data_processing import generate_sample_dataset_if_missing, seed_database_from_csv
from modules.waste_analyzer import analyze_vm_waste, sync_waste_recommendations_to_db
from modules.cost_calculator import calculate_costs
from modules.prediction_engine import train_and_predict_vm
from permissions import has_permission, get_allowed_pages

print("=== 1. Testing DB Init & Demo Users ===")
init_db()
seed_demo_users()
print("DB Initialized.")

print("=== 2. Testing Authentication & RBAC ===")
admin_user, msg = authenticate_user("admin", "Admin@123")
assert admin_user is not None, f"Admin login failed: {msg}"
assert admin_user["role"] == "ADMINISTRATOR"
print("Admin auth verified.")

dev_user, _ = authenticate_user("developer", "Developer@123")
assert dev_user is not None
assert dev_user["role"] == "DEVELOPER"
print("Developer auth verified.")

# Check permissions
assert has_permission(admin_user["role"], "add_vm") == True
assert has_permission(dev_user["role"], "add_vm") == False
assert "User Management" in get_allowed_pages("ADMINISTRATOR")
assert "User Management" not in get_allowed_pages("DEVELOPER")
print("RBAC verified.")

print("=== 3. Testing Data Ingestion & Seeding ===")
generate_sample_dataset_if_missing()
ok, msg = seed_database_from_csv()
print(f"Data seed result: {ok}, {msg}")
sync_waste_recommendations_to_db()

conn = get_db_connection()
vm_count = conn.cursor().execute("SELECT count(*) FROM virtual_machines").fetchone()[0]
metric_count = conn.cursor().execute("SELECT count(*) FROM vm_metrics").fetchone()[0]
conn.close()
print(f"Total VMs: {vm_count}, Total Metrics: {metric_count}")
assert vm_count >= 10, "Expected at least 10 VMs"

print("=== 4. Testing Waste Analyzer & Cost Engine ===")
waste_df = analyze_vm_waste()
print(f"Waste analysis generated {len(waste_df)} evaluations.")
cost_summary = calculate_costs()
print(f"Current Monthly Spend: ${cost_summary['total_current_cost']:,.2f}")
print(f"Projected Monthly Savings: ${cost_summary['total_savings']:,.2f} ({cost_summary['savings_pct']}%)")
assert cost_summary['total_current_cost'] > 0
assert cost_summary['savings_pct'] > 0

print("=== 5. Testing ML Prediction Engine ===")
test_vm_id = waste_df.iloc[0]["vm_id"]
hist, fore, metrics, status = train_and_predict_vm(test_vm_id, forecast_steps=6)
assert status == "success", f"ML prediction failed: {status}"
print(f"ML Metrics for {test_vm_id}: CPU MAE={metrics['cpu_mae']}%, RMSE={metrics['cpu_rmse']}%, Samples={metrics['training_samples']}")
print(f"Forecasted steps: {len(fore)}")

print("=== ALL CORE LOGIC TESTS PASSED SUCCESSFULLY! ===")
