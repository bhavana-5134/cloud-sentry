import streamlit as st
import os

from database import init_db, log_activity, get_db_connection
from auth import authenticate_user, seed_demo_users
from permissions import get_allowed_pages, normalize_role, ROLE_ADMIN, ROLE_MANAGER, ROLE_DEVELOPER
from modules.ui_components import get_custom_css
from modules.data_processing import seed_database_from_csv
from modules.waste_analyzer import sync_waste_recommendations_to_db

# Page configuration
st.set_page_config(
    page_title="CloudSentry | Cloud Resource Optimization",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Apply custom enterprise CSS styling (Strict Palette)
st.markdown(get_custom_css(), unsafe_allow_html=True)

# Bootstrap Database & Seed data if necessary
init_db()
seed_demo_users()

# Ensure sample database data exists
conn = get_db_connection()
vm_count = conn.cursor().execute("SELECT COUNT(*) FROM virtual_machines").fetchone()[0]
conn.close()
if vm_count == 0:
    seed_database_from_csv()
    sync_waste_recommendations_to_db()

# Session State Initialization
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "user" not in st.session_state:
    st.session_state["user"] = None
if "role" not in st.session_state:
    st.session_state["role"] = None
if "username" not in st.session_state:
    st.session_state["username"] = None
if "current_page" not in st.session_state:
    st.session_state["current_page"] = "Overview Dashboard"

def logout():
    if st.session_state.get("user"):
        log_activity(st.session_state["username"], "LOGOUT", "User logged out.", st.session_state["user"]["id"])
    st.session_state["authenticated"] = False
    st.session_state["user"] = None
    st.session_state["role"] = None
    st.session_state["username"] = None
    st.session_state["current_page"] = "Overview Dashboard"
    st.rerun()

# -------------------------------------------------------------
# 1. LOGIN SCREEN (When not authenticated)
# -------------------------------------------------------------
if not st.session_state["authenticated"]:
    st.markdown("""
    <div style="text-align: center; margin-top: 30px; margin-bottom: 25px;">
        <h1 style="color: #244B3C; font-size: 2.5rem; margin-bottom: 5px; font-weight: 800; letter-spacing: -0.02em;">☁️ CLOUDSENTRY</h1>
        <p style="color: #6C7A72; font-size: 1.05rem; max-width: 600px; margin: auto;">Enterprise Cloud Resource Utilization Telemetry, Machine Learning Forecasting, & Cost Optimization Platform</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2, col3 = st.columns([1, 1.4, 1])

    with col2:
        st.markdown("""
        <div style="background-color: #FFFFFF; border: 1px solid #E2DED4; border-radius: 12px; padding: 25px 30px; box-shadow: 0 4px 15px rgba(48,58,52,0.06); margin-bottom: 20px;">
            <h3 style="color: #244B3C; margin-top: 0; margin-bottom: 15px;">Secure Platform Login</h3>
        """, unsafe_allow_html=True)

        with st.form("login_form"):
            username_input = st.text_input("Username", placeholder="e.g. admin, manager, or developer")
            password_input = st.text_input("Password", type="password", placeholder="Enter your credentials")
            submit_button = st.form_submit_button("Sign In to CloudSentry", use_container_width=True)

            if submit_button:
                user_record, msg = authenticate_user(username_input, password_input)
                if user_record:
                    # Clean normalized role
                    user_role = normalize_role(user_record["role"])

                    st.session_state["authenticated"] = True
                    st.session_state["user"] = user_record
                    st.session_state["role"] = user_role
                    st.session_state["username"] = user_record["username"]

                    # Set landing page based on specific role
                    if user_role == ROLE_DEVELOPER:
                        st.session_state["current_page"] = "Assigned VMs"
                    else:
                        st.session_state["current_page"] = "Overview Dashboard"
                    st.rerun()
                else:
                    st.error(msg)

        st.markdown("</div>", unsafe_allow_html=True)

        # Demo Credentials Notice Card
        st.markdown("""
        <div style="background-color: #EBF1ED; border: 1px solid #C4D6C9; border-radius: 8px; padding: 15px 20px; font-size: 0.88rem; color: #244B3C;">
            <strong>Demonstration Accounts:</strong><br>
            • <strong>Administrator:</strong> <code>admin</code> / <code>Admin@123</code> (Full fleet administration & user management)<br>
            • <strong>Cloud Manager:</strong> <code>manager</code> / <code>Manager@123</code> (Waste analytics, ML forecasting, cost reports)<br>
            • <strong>Developer:</strong> <code>developer</code> / <code>Developer@123</code> (Assigned VMs, isolated telemetry & alerts)<br>
            <div style="font-size: 0.78rem; color: #587062; margin-top: 6px;"><em>Passwords securely hashed with PBKDF2:SHA256 in SQLite.</em></div>
        </div>
        """, unsafe_allow_html=True)

# -------------------------------------------------------------
# 2. AUTHENTICATED DASHBOARD (Role-Based Routing)
# -------------------------------------------------------------
else:
    user = st.session_state["user"]
    role = normalize_role(st.session_state.get("role", user.get("role")))
    username = st.session_state.get("username", user.get("username"))
    user_id = user["id"]

    # Allowed pages strictly based on verified session role
    allowed_pages = get_allowed_pages(role)

    # Ensure current page is valid for this role; reset if unauthorized
    if st.session_state.get("current_page") not in allowed_pages:
        st.session_state["current_page"] = allowed_pages[0] if allowed_pages else "Overview Dashboard"

    # --- SIDEBAR WITH ROLE-BASED NAVIGATION ---
    with st.sidebar:
        st.markdown("<h2 style='color: #F7F5EF; margin-bottom: 2px;'>☁️ CloudSentry</h2>", unsafe_allow_html=True)
        st.markdown("<div style='font-size: 0.78rem; color: #83A68B; margin-bottom: 20px;'>Cloud Optimization Platform</div>", unsafe_allow_html=True)

        # User Profile Badge
        role_badge_color = "#C77B62" if role == ROLE_ADMIN else ("#E9A15A" if role == ROLE_MANAGER else "#83A68B")
        st.markdown(f"""
        <div style="background-color: rgba(255,255,255,0.08); border-radius: 8px; padding: 12px; margin-bottom: 20px;">
            <div style="font-weight: 700; color: #FFFFFF; font-size: 0.95rem;">{user['full_name']}</div>
            <div style="font-size: 0.8rem; color: #D2CFC7;">@{username}</div>
            <div style="margin-top: 6px;">
                <span style="background-color: {role_badge_color}; color: #FFFFFF; padding: 2px 8px; border-radius: 10px; font-size: 0.72rem; font-weight: 600;">{role}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("<div style='font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.05em; color: #83A68B; margin-bottom: 8px;'>Navigation Menu</div>", unsafe_allow_html=True)

        # Radio Navigation strictly populated from role's allowed pages
        current_page_idx = allowed_pages.index(st.session_state["current_page"]) if st.session_state["current_page"] in allowed_pages else 0
        selected_nav = st.radio(
            "Select View",
            options=allowed_pages,
            index=current_page_idx,
            label_visibility="collapsed"
        )
        st.session_state["current_page"] = selected_nav

        st.markdown("<hr>", unsafe_allow_html=True)

        # Infrastructure Quick Stats
        conn = get_db_connection()
        total_vms_count = conn.cursor().execute("SELECT COUNT(*) FROM virtual_machines").fetchone()[0]
        active_alerts_count = conn.cursor().execute("SELECT COUNT(*) FROM alerts WHERE is_resolved = 0").fetchone()[0]
        conn.close()

        st.markdown(f"""
        <div style="font-size: 0.82rem; color: #D2CFC7; margin-bottom: 15px;">
            <div>🖥️ Fleet Inventory: <strong>{total_vms_count} VMs</strong></div>
            <div>⚠️ Open Alerts: <strong>{active_alerts_count} Active</strong></div>
            <div>🔒 Role: <strong>{role}</strong></div>
        </div>
        """, unsafe_allow_html=True)

        if st.button("Log Out", use_container_width=True):
            logout()

    # --- MAIN CONTENT VIEW RENDERING ---
    current_view = st.session_state["current_page"]

    # Security check: If page is not in allowed pages, stop immediately
    if current_view not in allowed_pages:
        st.error(f"⛔ Access Denied: Role '{role}' is not authorized to view '{current_view}'.")
        st.stop()

    if current_view == "Overview Dashboard":
        from views.overview import render_overview
        render_overview()

    elif current_view == "VM Monitoring":
        from views.monitoring import render_monitoring
        render_monitoring(user_role=role, username=username, user_id=user_id)

    elif current_view == "Waste Detection":
        from views.waste_detection import render_waste_detection
        render_waste_detection(user_role=role)

    elif current_view == "ML Prediction":
        from views.prediction import render_prediction
        render_prediction()

    elif current_view == "Cost Optimization":
        from views.cost_optimization import render_cost_optimization
        render_cost_optimization()

    elif current_view == "Recommendations":
        from views.recommendations import render_recommendations
        render_recommendations(user_role=role, username=username, user_id=user_id)

    elif current_view == "Reports":
        from views.reports import render_reports
        render_reports(user_role=role, username=username, user_id=user_id)

    elif current_view == "User Management":
        from views.user_management import render_user_management
        render_user_management(user_role=role, current_username=username, current_user_id=user_id)

    elif current_view in ("Assigned VMs", "Resource History & Alerts"):
        from views.developer_view import render_developer_view
        render_developer_view(user_id=user_id, username=username)
