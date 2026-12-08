import streamlit as st
import pandas as pd
from database import get_db_connection, log_activity
from auth import hash_password
from permissions import enforce_permission
from modules.data_processing import seed_database_from_csv

def render_user_management(user_role: str, current_username: str, current_user_id: int):
    enforce_permission(user_role, "manage_users")

    st.markdown("## Identity Governance & User Administration")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Administrator control panel for provisioning users, RBAC role assignment, developer VM access delegation, and CSV telemetry ingestion.</p>", unsafe_allow_html=True)

    tab_users, tab_assign, tab_csv = st.tabs(["User Directory & Creation", "Delegate VM to Developer", "Upload CSV Telemetry"])

    conn = get_db_connection()
    users_df = pd.read_sql_query("SELECT id, username, full_name, role, is_active, created_at FROM users", conn)
    vms_df = pd.read_sql_query("SELECT id, name, assigned_to FROM virtual_machines", conn)
    conn.close()

    with tab_users:
        st.markdown("### Registered Users Directory")
        st.dataframe(users_df.rename(columns={
            "id": "User ID", "username": "Username", "full_name": "Full Name",
            "role": "Role", "is_active": "Active", "created_at": "Created At"
        }), use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("### Provision New User Account")
        with st.form("create_user_form"):
            u1, u2 = st.columns(2)
            with u1:
                new_username = st.text_input("Username", placeholder="e.g. sarah_dev")
                new_full_name = st.text_input("Full Name", placeholder="Sarah Jenkins")
                new_password = st.text_input("Temporary Password", type="password")
            with u2:
                new_role = st.selectbox("Role Assignment", ["DEVELOPER", "CLOUD MANAGER", "ADMINISTRATOR"])
                is_active = st.checkbox("Account Active", value=True)

            submit_user = st.form_submit_button("Create Account")
            if submit_user:
                if not new_username or not new_password or not new_full_name:
                    st.error("All fields are mandatory.")
                else:
                    conn = get_db_connection()
                    cur = conn.cursor()
                    cur.execute("SELECT id FROM users WHERE username = ?", (new_username.strip(),))
                    if cur.fetchone():
                        st.error(f"Username '{new_username}' already exists.")
                        conn.close()
                    else:
                        hashed = hash_password(new_password)
                        cur.execute("""
                            INSERT INTO users (username, password_hash, full_name, role, is_active)
                            VALUES (?, ?, ?, ?, ?)
                        """, (new_username.strip(), hashed, new_full_name.strip(), new_role, 1 if is_active else 0))
                        conn.commit()
                        conn.close()
                        log_activity(current_username, "CREATE_USER", f"Created user {new_username} ({new_role})", current_user_id)
                        st.success(f"User account '{new_username}' provisioned successfully!")
                        st.rerun()

        st.markdown("---")
        st.markdown("### Toggle Account Activation Status")
        user_to_toggle = st.selectbox("Select User to Activate / Deactivate", users_df[users_df["username"] != "admin"]["username"].tolist())
        target_u = users_df[users_df["username"] == user_to_toggle].iloc[0] if user_to_toggle else None
        if target_u is not None:
            new_status_val = 0 if target_u["is_active"] == 1 else 1
            btn_label = f"Deactivate {user_to_toggle}" if target_u["is_active"] == 1 else f"Activate {user_to_toggle}"
            if st.button(btn_label):
                conn = get_db_connection()
                cur = conn.cursor()
                cur.execute("UPDATE users SET is_active = ? WHERE id = ?", (new_status_val, int(target_u["id"])))
                conn.commit()
                conn.close()
                log_activity(current_username, "TOGGLE_USER_STATUS", f"Changed status of {user_to_toggle} to {new_status_val}", current_user_id)
                st.success(f"User status updated.")
                st.rerun()

    with tab_assign:
        st.markdown("### Delegate Virtual Machine Access to Developer")
        dev_users = users_df[users_df["role"] == "DEVELOPER"]
        if dev_users.empty:
            st.info("No developer accounts registered.")
        else:
            with st.form("assign_vm_form"):
                target_vm = st.selectbox("Select Virtual Machine", vms_df["id"].tolist(), format_func=lambda x: f"{x} - {vms_df[vms_df['id']==x]['name'].values[0]}")
                target_dev = st.selectbox("Assign to Developer Account", dev_users["username"].tolist())

                submit_assign = st.form_submit_button("Update VM Assignment")
                if submit_assign:
                    dev_id = int(dev_users[dev_users["username"] == target_dev]["id"].values[0])
                    conn = get_db_connection()
                    cur = conn.cursor()
                    cur.execute("UPDATE virtual_machines SET assigned_to = ? WHERE id = ?", (dev_id, target_vm))
                    conn.commit()
                    conn.close()
                    log_activity(current_username, "ASSIGN_VM", f"Assigned VM {target_vm} to developer {target_dev}", current_user_id)
                    st.success(f"VM '{target_vm}' delegated to {target_dev}.")
                    st.rerun()

    with tab_csv:
        st.markdown("### Ingest Cloud Telemetry Dataset (CSV)")
        st.markdown("""
        Upload custom virtual machine metrics dataset. Required columns:
        `timestamp, vm_id, vm_name, cpu_usage, memory_usage, allocated_cpu, allocated_memory, storage, hourly_cost`
        """)
        uploaded_file = st.file_uploader("Select CSV File", type=["csv"])
        if uploaded_file is not None:
            if st.button("Validate & Process CSV"):
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
                    tmp.write(uploaded_file.getvalue())
                    tmp_path = tmp.name

                success, msg = seed_database_from_csv(tmp_path, upload_user=current_username)
                if success:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
