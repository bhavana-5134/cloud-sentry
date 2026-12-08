import streamlit as st
import pandas as pd
from database import get_db_connection, log_activity
from permissions import has_permission

def render_monitoring(user_role: str, username: str, user_id: int):
    st.markdown("## Virtual Machine Fleet Monitoring")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 20px;'>Live compute inventory, instance hardware specifications, and real-time utilization readings.</p>", unsafe_allow_html=True)

    conn = get_db_connection()
    vms_df = pd.read_sql_query("""
        SELECT v.*, u.username as assigned_user
        FROM virtual_machines v
        LEFT JOIN users u ON v.assigned_to = u.id
    """, conn)
    metrics_df = pd.read_sql_query("""
        SELECT m.vm_id, m.cpu_usage, m.memory_usage, m.timestamp
        FROM vm_metrics m
        INNER JOIN (
            SELECT vm_id, MAX(timestamp) as max_time
            FROM vm_metrics
            GROUP BY vm_id
        ) latest ON m.vm_id = latest.vm_id AND m.timestamp = latest.max_time
    """, conn)
    users_df = pd.read_sql_query("SELECT id, username, full_name FROM users", conn)
    conn.close()

    if vms_df.empty:
        st.warning("No virtual machines found in inventory.")
        return

    # Merge latest metrics
    merged_df = vms_df.merge(metrics_df, left_on="id", right_on="vm_id", how="left")
    merged_df["cpu_usage"] = merged_df["cpu_usage"].fillna(0.0)
    merged_df["memory_usage"] = merged_df["memory_usage"].fillna(0.0)
    merged_df["monthly_cost"] = (merged_df["hourly_cost"] * 730).round(2)

    # Search & Filter bar
    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        search_query = st.text_input("🔍 Search VM by Name, ID, or OS:", placeholder="e.g. prod, web, ubuntu")
    with f2:
        status_filter = st.selectbox("Status Filter", ["All", "Active", "Stopped", "Under Review"])
    with f3:
        sort_by = st.selectbox("Sort By", ["Cost (High to Low)", "CPU Usage", "RAM Usage", "VM Name"])

    filtered_df = merged_df.copy()
    if search_query:
        filtered_df = filtered_df[
            filtered_df["name"].str.contains(search_query, case=False, na=False) |
            filtered_df["id"].str.contains(search_query, case=False, na=False) |
            filtered_df["os"].str.contains(search_query, case=False, na=False)
        ]
    if status_filter != "All":
        filtered_df = filtered_df[filtered_df["status"] == status_filter]

    if sort_by == "Cost (High to Low)":
        filtered_df = filtered_df.sort_values("monthly_cost", ascending=False)
    elif sort_by == "CPU Usage":
        filtered_df = filtered_df.sort_values("cpu_usage", ascending=False)
    elif sort_by == "RAM Usage":
        filtered_df = filtered_df.sort_values("memory_usage", ascending=False)
    elif sort_by == "VM Name":
        filtered_df = filtered_df.sort_values("name")

    # Display Table
    st.markdown(f"**Displaying {len(filtered_df)} of {len(merged_df)} Virtual Machines**")
    
    display_table = filtered_df[[
        "id", "name", "os", "allocated_cpu", "allocated_ram", "allocated_storage",
        "cpu_usage", "memory_usage", "monthly_cost", "status", "assigned_user"
    ]].copy()
    display_table.columns = [
        "VM ID", "VM Name", "Operating System", "vCPUs", "RAM (GB)", "Disk (GB)",
        "CPU (%)", "RAM (%)", "Est. Monthly ($)", "Status", "Assigned To"
    ]

    st.dataframe(display_table, use_container_width=True, hide_index=True)

    # Admin Operations Section
    can_admin = has_permission(user_role, "add_vm")
    if can_admin:
        st.markdown("---")
        st.markdown("### Administrator Controls: Provision, Update, & Terminate Instances")
        
        tab_add, tab_edit, tab_del = st.tabs(["Provision New VM", "Modify Existing VM", "Terminate VM"])

        with tab_add:
            with st.form("add_vm_form"):
                c_a1, c_a2 = st.columns(2)
                with c_a1:
                    new_id = st.text_input("VM Identifier (Unique)", placeholder="vm-staging-auth-01")
                    new_name = st.text_input("Instance Name", placeholder="Auth Service Sandbox")
                    new_os = st.selectbox("Operating System", ["Ubuntu 22.04 LTS", "Debian 12", "RHEL 9.1", "CentOS Stream 9", "Windows Server 2022", "Alpine Linux"])
                    assigned_dev = st.selectbox("Assign to Developer", users_df["username"].tolist())
                with c_a2:
                    new_cpu = st.number_input("vCPU Allocation", min_value=1, max_value=128, value=4)
                    new_ram = st.number_input("Memory Allocation (GB)", min_value=1.0, max_value=512.0, value=16.0, step=2.0)
                    new_storage = st.number_input("Storage Allocation (GB)", min_value=10.0, max_value=4096.0, value=100.0, step=10.0)
                    new_cost = st.number_input("Hourly Estimated Rate ($)", min_value=0.01, max_value=50.0, value=0.25, step=0.01)

                submit_add = st.form_submit_button("Provision Virtual Machine")
                if submit_add:
                    if not new_id or not new_name:
                        st.error("VM ID and VM Name are required.")
                    else:
                        conn = get_db_connection()
                        cur = conn.cursor()
                        cur.execute("SELECT id FROM virtual_machines WHERE id = ?", (new_id.strip(),))
                        if cur.fetchone():
                            st.error(f"VM with ID '{new_id}' already exists.")
                            conn.close()
                        else:
                            # Find assigned user id
                            target_user_id = users_df[users_df["username"] == assigned_dev]["id"].values[0]
                            cur.execute("""
                                INSERT INTO virtual_machines (id, name, os, allocated_cpu, allocated_ram, allocated_storage, hourly_cost, status, assigned_to)
                                VALUES (?, ?, ?, ?, ?, ?, ?, 'Active', ?)
                            """, (new_id.strip(), new_name.strip(), new_os, new_cpu, new_ram, new_storage, new_cost, int(target_user_id)))
                            conn.commit()
                            conn.close()
                            log_activity(username, "CREATE_VM", f"Provisioned VM {new_id} ({new_name})", user_id)
                            st.success(f"Virtual Machine '{new_name}' ({new_id}) successfully provisioned!")
                            st.rerun()

        with tab_edit:
            selected_vm_to_edit = st.selectbox("Select VM to Modify", vms_df["id"].tolist())
            vm_data = vms_df[vms_df["id"] == selected_vm_to_edit].iloc[0]
            
            with st.form("edit_vm_form"):
                e1, e2 = st.columns(2)
                with e1:
                    edit_name = st.text_input("Instance Name", value=vm_data["name"])
                    edit_os = st.selectbox("Operating System", ["Ubuntu 22.04 LTS", "Debian 12", "RHEL 9.1", "CentOS Stream 9", "Windows Server 2022", "Alpine Linux"], index=0)
                    edit_status = st.selectbox("Status", ["Active", "Stopped", "Under Review"], index=["Active", "Stopped", "Under Review"].index(vm_data["status"]))
                with e2:
                    edit_cpu = st.number_input("vCPU Allocation", min_value=1, max_value=128, value=int(vm_data["allocated_cpu"]))
                    edit_ram = st.number_input("RAM (GB)", min_value=1.0, max_value=512.0, value=float(vm_data["allocated_ram"]))
                    edit_storage = st.number_input("Storage (GB)", min_value=10.0, max_value=4096.0, value=float(vm_data["allocated_storage"]))
                    edit_cost = st.number_input("Hourly Rate ($)", min_value=0.01, max_value=50.0, value=float(vm_data["hourly_cost"]))

                submit_edit = st.form_submit_button("Update VM Configuration")
                if submit_edit:
                    conn = get_db_connection()
                    cur = conn.cursor()
                    cur.execute("""
                        UPDATE virtual_machines
                        SET name = ?, os = ?, status = ?, allocated_cpu = ?, allocated_ram = ?, allocated_storage = ?, hourly_cost = ?
                        WHERE id = ?
                    """, (edit_name, edit_os, edit_status, edit_cpu, edit_ram, edit_storage, edit_cost, selected_vm_to_edit))
                    conn.commit()
                    conn.close()
                    log_activity(username, "UPDATE_VM", f"Updated configuration for VM {selected_vm_to_edit}", user_id)
                    st.success(f"VM '{selected_vm_to_edit}' updated successfully.")
                    st.rerun()

        with tab_del:
            selected_vm_to_del = st.selectbox("Select VM to Terminate", vms_df["id"].tolist(), key="del_select")
            st.warning(f"Warning: Terminating '{selected_vm_to_del}' will delete all historical telemetry records permanently.")
            if st.button("Permanently Terminate VM"):
                conn = get_db_connection()
                cur = conn.cursor()
                cur.execute("DELETE FROM virtual_machines WHERE id = ?", (selected_vm_to_del,))
                conn.commit()
                conn.close()
                log_activity(username, "DELETE_VM", f"Terminated VM {selected_vm_to_del}", user_id)
                st.success(f"VM '{selected_vm_to_del}' terminated successfully.")
                st.rerun()
