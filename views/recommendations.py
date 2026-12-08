import streamlit as st
import pandas as pd
from database import get_db_connection, log_activity
from permissions import has_permission

def render_recommendations(user_role: str, username: str, user_id: int):
    st.markdown("## Cloud Optimization Recommendation Center")
    st.markdown("<p style='color: #6C7A72; margin-top: -10px; margin-bottom: 25px;'>Actionable engineering initiatives to eliminate waste, remediate performance risks, and right-size instances.</p>", unsafe_allow_html=True)

    conn = get_db_connection()
    recs_df = pd.read_sql_query("""
        SELECT r.*, v.name as vm_name
        FROM recommendations r
        LEFT JOIN virtual_machines v ON r.vm_id = v.id
        ORDER BY 
            CASE r.priority 
                WHEN 'Critical' THEN 1 
                WHEN 'High' THEN 2 
                WHEN 'Medium' THEN 3 
                ELSE 4 
            END,
            r.created_at DESC
    """, conn)
    conn.close()

    can_manage = has_permission(user_role, "manage_recommendations")

    # Filter Bar
    c1, c2 = st.columns(2)
    with c1:
        status_filter = st.selectbox("Status Filter", ["All", "Pending", "Reviewed", "Applied"])
    with c2:
        priority_filter = st.selectbox("Priority Filter", ["All", "Critical", "High", "Medium", "Low"])

    filtered = recs_df.copy()
    if not filtered.empty:
        if status_filter != "All":
            filtered = filtered[filtered["status"] == status_filter]
        if priority_filter != "All":
            filtered = filtered[filtered["priority"] == priority_filter]

    st.markdown(f"**Found {len(filtered)} recommendations matching filter.**")

    if filtered.empty:
        st.info("No recommendations found for the selected criteria. If you just deployed, trigger waste detection to analyze workload metrics.")
        return

    # Render Cards
    for _, rec in filtered.iterrows():
        rec_id = rec["id"]
        priority_color = {
            "Critical": "#D97770",
            "High": "#E9A15A",
            "Medium": "#C77B62",
            "Low": "#83A68B"
        }.get(rec["priority"], "#83A68B")

        st.markdown(f"""
        <div style="background-color: #FFFFFF; border: 1px solid #E2DED4; border-radius: 8px; padding: 16px; margin-bottom: 14px; border-left: 5px solid {priority_color}; box-shadow: 0 1px 3px rgba(48,58,52,0.05);">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                <span style="font-size: 1.05rem; font-weight: 700; color: #303A34;">{rec['vm_name']} ({rec['vm_id']})</span>
                <span style="background-color: {priority_color}; color: #FFFFFF; padding: 3px 10px; border-radius: 12px; font-size: 0.75rem; font-weight: 600;">{rec['priority']} Priority</span>
            </div>
            <div style="font-size: 0.92rem; color: #4B5A52; margin-bottom: 8px;"><strong>Issue:</strong> {rec['issue']}</div>
            <div style="font-size: 0.92rem; color: #244B3C; margin-bottom: 8px;"><strong>Recommended Action:</strong> {rec['recommended_action']}</div>
            <div style="display: flex; gap: 20px; font-size: 0.85rem; color: #6C7A72; border-top: 1px solid #F0EDE4; padding-top: 8px; margin-top: 8px;">
                <span>🎯 <strong>Expected Improvement:</strong> {rec['expected_improvement']}</span>
                <span>💵 <strong>Est. Monthly Savings:</strong> ${rec['estimated_monthly_savings']:,.2f}</span>
                <span>📌 <strong>Current State:</strong> {rec['status']}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

        if can_manage:
            btn_col1, btn_col2, _ = st.columns([1, 1, 3])
            with btn_col1:
                if rec["status"] != "Reviewed":
                    if st.button(f"Mark as Reviewed", key=f"rev_{rec_id}"):
                        conn = get_db_connection()
                        cur = conn.cursor()
                        cur.execute("UPDATE recommendations SET status = 'Reviewed' WHERE id = ?", (rec_id,))
                        conn.commit()
                        conn.close()
                        log_activity(username, "REVIEW_RECOMMENDATION", f"Marked recommendation #{rec_id} as Reviewed", user_id)
                        st.rerun()
            with btn_col2:
                if rec["status"] != "Applied":
                    if st.button(f"Mark as Applied", key=f"app_{rec_id}"):
                        conn = get_db_connection()
                        cur = conn.cursor()
                        cur.execute("UPDATE recommendations SET status = 'Applied' WHERE id = ?", (rec_id,))
                        conn.commit()
                        conn.close()
                        log_activity(username, "APPLY_RECOMMENDATION", f"Marked recommendation #{rec_id} as Applied", user_id)
                        st.rerun()
