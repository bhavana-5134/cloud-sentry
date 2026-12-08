"""
Role-Based Access Control (RBAC) Module for CloudSentry.
Standardizes roles and permissions.
Supports normalized comparisons (case-insensitive).
"""

ROLE_ADMIN = "ADMINISTRATOR"
ROLE_MANAGER = "CLOUD MANAGER"
ROLE_DEVELOPER = "DEVELOPER"

ROLES = {
    ROLE_ADMIN: "Administrator",
    ROLE_MANAGER: "Cloud Manager",
    ROLE_DEVELOPER: "Developer"
}

PERMISSIONS = {
    ROLE_ADMIN: [
        "view_dashboard",
        "view_all_vms",
        "add_vm",
        "edit_vm",
        "delete_vm",
        "upload_dataset",
        "view_analytics",
        "view_waste_detection",
        "view_predictions",
        "view_cost_optimization",
        "view_recommendations",
        "manage_recommendations",
        "view_reports",
        "download_reports",
        "manage_users"
    ],
    ROLE_MANAGER: [
        "view_dashboard",
        "view_all_vms",
        "view_analytics",
        "view_waste_detection",
        "view_predictions",
        "view_cost_optimization",
        "view_recommendations",
        "manage_recommendations",
        "view_reports",
        "download_reports"
    ],
    ROLE_DEVELOPER: [
        "view_assigned_vms",
        "view_assigned_metrics",
        "view_assigned_history",
        "view_assigned_alerts"
    ]
}

def normalize_role(role: str) -> str:
    """Normalizes role strings to match the canonical constants."""
    if not role:
        return ""
    r = str(role).strip().upper()
    if r in ("ADMIN", "ADMINISTRATOR"):
        return ROLE_ADMIN
    elif r in ("MANAGER", "CLOUD MANAGER", "CLOUD_MANAGER"):
        return ROLE_MANAGER
    elif r in ("DEVELOPER", "DEV"):
        return ROLE_DEVELOPER
    return r

def has_permission(user_role: str, permission: str) -> bool:
    """Checks whether the specified role has the requested permission."""
    role_key = normalize_role(user_role)
    return permission in PERMISSIONS.get(role_key, [])

def enforce_permission(user_role: str, permission: str):
    """Raises PermissionError if user lacks permission."""
    if not has_permission(user_role, permission):
        raise PermissionError(f"Access Denied: Role '{user_role}' lacks permission '{permission}'.")

def get_allowed_pages(user_role: str) -> list:
    """
    Returns the distinct list of navigation pages permitted for each role.
    Admin gets all 8 pages including User Management.
    Manager gets 7 pages (NO User Management, NO Add/Delete VM).
    Developer gets isolated Assigned VMs view only.
    """
    role_key = normalize_role(user_role)
    if role_key == ROLE_ADMIN:
        return [
            "Overview Dashboard",
            "VM Monitoring",
            "Waste Detection",
            "ML Prediction",
            "Cost Optimization",
            "Recommendations",
            "Reports",
            "User Management"
        ]
    elif role_key == ROLE_MANAGER:
        return [
            "Overview Dashboard",
            "VM Monitoring",
            "Waste Detection",
            "ML Prediction",
            "Cost Optimization",
            "Recommendations",
            "Reports"
        ]
    elif role_key == ROLE_DEVELOPER:
        return [
            "Assigned VMs",
            "Resource History & Alerts"
        ]
    return []
