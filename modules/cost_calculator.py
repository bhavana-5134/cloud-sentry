"""
Cost Calculation Engine.
Calculates:
- Current estimated monthly cloud cost
- Potential optimized cost
- Potential savings
- Savings percentage: (Current - Optimized) / Current * 100
"""

from modules.waste_analyzer import analyze_vm_waste
from database import get_db_connection
import pandas as pd

def calculate_costs():
    """
    Computes total cloud spend, potential optimizations, and per-resource breakdowns.
    All figures are configurable demonstration estimates based on hourly rates * 730 hrs/month.
    """
    waste_df = analyze_vm_waste()

    if waste_df.empty:
        # Fallback to direct DB read
        conn = get_db_connection()
        vms = pd.read_sql_query("SELECT * FROM virtual_machines", conn)
        conn.close()
        if vms.empty:
            return {
                "total_current_cost": 0.0,
                "total_optimized_cost": 0.0,
                "total_savings": 0.0,
                "savings_pct": 0.0,
                "breakdown_df": pd.DataFrame()
            }
        current_total = round((vms["hourly_cost"] * 730).sum(), 2)
        return {
            "total_current_cost": current_total,
            "total_optimized_cost": current_total,
            "total_savings": 0.0,
            "savings_pct": 0.0,
            "breakdown_df": vms
        }

    total_current = round(waste_df["current_monthly_cost"].sum(), 2)
    total_savings = round(waste_df["estimated_savings"].sum(), 2)
    total_optimized = max(0.0, round(total_current - total_savings, 2))
    savings_pct = round((total_savings / total_current * 100), 2) if total_current > 0 else 0.0

    # Add optimized cost column to breakdown
    waste_df["optimized_monthly_cost"] = waste_df["current_monthly_cost"] - waste_df["estimated_savings"]

    return {
        "total_current_cost": total_current,
        "total_optimized_cost": total_optimized,
        "total_savings": total_savings,
        "savings_pct": savings_pct,
        "breakdown_df": waste_df
    }
