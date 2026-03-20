"""
Admin Panel — User management, campus management, system settings
"""

import streamlit as st
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth import require_login, show_user_info_sidebar, can_manage_users, current_user, has_role
from database import (
    get_all_users, add_user, toggle_user_active, change_password,
    get_all_campuses, add_campus, get_all_members, get_all_events,
    get_attendance_count
)

st.set_page_config(page_title="Admin | Church CRM", page_icon="⚙️", layout="wide")
require_login()
show_user_info_sidebar()

user = current_user()

st.markdown("## ⚙️ Administration Panel")
st.markdown("---")

# Change own password is always available
tab_users, tab_campus, tab_system, tab_password = st.tabs([
    "👤 User Management", "🏛 Campus Management", "🔧 System Overview", "🔑 Change Password"
])


# ═══════════════════════════════════════════════════════════════
# TAB 1: USER MANAGEMENT (Bishop only)
# ═══════════════════════════════════════════════════════════════
with tab_users:
    if not can_manage_users():
        st.warning("Only Bishops can manage system users.")
    else:
        st.markdown("### 👤 System Users")

        users = get_all_users()
        if users:
            df_users = pd.DataFrame(users)
            df_show = df_users[["id", "full_name", "username", "role",
                                  "campus_name", "is_active", "created_at"]].copy()
            df_show.columns = ["ID", "Full Name", "Username", "Role",
                                "Campus", "Active", "Created"]
            df_show["Active"] = df_show["Active"].map({1: "✅ Yes", 0: "❌ No"})
            df_show["Created"] = df_show["Created"].str[:10]

            def style_role(val):
                colors = {
                    "Bishop": "background-color:#e8d5f0;color:#4a0070",
                    "Pastor": "background-color:#dce8ff;color:#0d2f8b",
                    "Staff": "background-color:#d8f5e0;color:#1b5e20",
                    "Life Group Leader": "background-color:#fff3e0;color:#bf360c",
                }
                return colors.get(val, "")

            st.dataframe(
                df_show.style.applymap(style_role, subset=["Role"]),
                use_container_width=True,
                height=300
            )

        # Toggle active status
        st.markdown("#### Enable / Disable User")
        other_users = [u for u in users if u["id"] != user["id"]]
        if other_users:
            toggle_labels = [f"{u['id']} — {u['full_name']} ({u['role']})" for u in other_users]
            sel_str = st.selectbox("Select User", toggle_labels, key="toggle_user_sel")
            sel_uid = int(sel_str.split(" — ")[0])
            sel_user = next(u for u in other_users if u["id"] == sel_uid)
            current_active = sel_user["is_active"]

            tc1, tc2 = st.columns(2)
            if current_active:
                if tc1.button("🚫 Disable User", key="disable_btn"):
                    toggle_user_active(sel_uid, False)
                    st.warning(f"User {sel_user['full_name']} disabled.")
                    st.rerun()
            else:
                if tc2.button("✅ Enable User", key="enable_btn"):
                    toggle_user_active(sel_uid, True)
                    st.success(f"User {sel_user['full_name']} enabled.")
                    st.rerun()

        # Add new user
        st.markdown("#### ➕ Create New User")
        with st.form("add_user_form"):
            campuses = get_all_campuses()
            campus_map = {c["name"]: c["id"] for c in campuses}

            uc1, uc2 = st.columns(2)
            new_full_name = uc1.text_input("Full Name *")
            new_username  = uc2.text_input("Username *")
            uc3, uc4 = st.columns(2)
            new_role     = uc3.selectbox("Role *", ["Pastor", "Staff", "Life Group Leader"])
            new_campus   = uc4.selectbox("Campus *", [c["name"] for c in campuses])
            uc5, uc6 = st.columns(2)
            new_password  = uc5.text_input("Password *", type="password")
            confirm_pass  = uc6.text_input("Confirm Password *", type="password")

            if st.form_submit_button("➕ Create User", type="primary"):
                if not all([new_full_name, new_username, new_password, confirm_pass]):
                    st.error("All fields are required.")
                elif new_password != confirm_pass:
                    st.error("Passwords do not match.")
                elif len(new_password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    try:
                        add_user({
                            "full_name": new_full_name.strip(),
                            "username": new_username.strip(),
                            "role": new_role,
                            "campus_id": campus_map[new_campus],
                            "password": new_password,
                        })
                        st.success(f"User **{new_full_name}** created successfully!")
                        st.rerun()
                    except Exception as e:
                        if "UNIQUE constraint" in str(e):
                            st.error("Username already exists.")
                        else:
                            st.error(f"Error: {e}")


# ═══════════════════════════════════════════════════════════════
# TAB 2: CAMPUS MANAGEMENT
# ═══════════════════════════════════════════════════════════════
with tab_campus:
    if not has_role("Bishop"):
        st.warning("Only Bishops can manage campuses.")
    else:
        st.markdown("### 🏛 Campus Management")
        campuses = get_all_campuses()

        df_camps = pd.DataFrame(campuses)
        if not df_camps.empty:
            df_camps_show = df_camps[["id", "name", "location", "created_at"]].copy()
            df_camps_show.columns = ["ID", "Campus Name", "Location", "Created"]
            df_camps_show["Created"] = df_camps_show["Created"].str[:10]
            st.dataframe(df_camps_show, use_container_width=True)

        st.markdown("#### ➕ Add New Campus")
        with st.form("add_campus_form"):
            cc1, cc2 = st.columns(2)
            campus_name = cc1.text_input("Campus Name *", placeholder="e.g. West Campus")
            campus_loc  = cc2.text_input("Location", placeholder="e.g. West District")
            if st.form_submit_button("➕ Add Campus", type="primary"):
                if not campus_name.strip():
                    st.error("Campus name is required.")
                else:
                    try:
                        add_campus(campus_name.strip(), campus_loc.strip())
                        st.success(f"Campus **{campus_name}** added!")
                        st.rerun()
                    except Exception as e:
                        if "UNIQUE constraint" in str(e):
                            st.error("A campus with this name already exists.")
                        else:
                            st.error(f"Error: {e}")


# ═══════════════════════════════════════════════════════════════
# TAB 3: SYSTEM OVERVIEW
# ═══════════════════════════════════════════════════════════════
with tab_system:
    st.markdown("### 🔧 System Overview")

    campuses = get_all_campuses()
    all_users = get_all_users()
    all_members = get_all_members()
    all_events = get_all_events()

    oc1, oc2, oc3, oc4 = st.columns(4)
    oc1.metric("Campuses", len(campuses))
    oc2.metric("System Users", len(all_users))
    oc3.metric("Total Members", len(all_members))
    oc4.metric("Total Events", len(all_events))

    st.markdown("#### Member Breakdown by Campus")
    if all_members:
        df_m = pd.DataFrame(all_members)
        campus_breakdown = df_m.groupby(["campus_name", "status"]).size().reset_index(name="count")
        if not campus_breakdown.empty:
            fig = px.bar(
                campus_breakdown,
                x="campus_name", y="count", color="status",
                barmode="group",
                labels={"campus_name": "Campus", "count": "Members", "status": "Status"},
                title="Members by Campus and Status",
                color_discrete_map={
                    "Approved": "#2e7d32",
                    "Pending":  "#e65100",
                    "Verified": "#1565c0",
                    "Rejected": "#c62828",
                }
            )
            fig.update_layout(height=300, plot_bgcolor="white")
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("#### User Roles Distribution")
    if all_users:
        df_u = pd.DataFrame(all_users)
        role_counts = df_u["role"].value_counts().reset_index()
        role_counts.columns = ["Role", "Count"]
        fig_roles = px.pie(
            role_counts, names="Role", values="Count",
            color="Role",
            color_discrete_map={
                "Bishop": "#7b2d8b",
                "Pastor": "#1565c0",
                "Staff":  "#2e7d32",
                "Life Group Leader": "#e65100",
            },
            hole=0.4,
            title="Users by Role"
        )
        fig_roles.update_layout(height=280)
        st.plotly_chart(fig_roles, use_container_width=True)

    # Database info
    import os as _os
    from database import DB_PATH
    if _os.path.exists(DB_PATH):
        size_kb = round(_os.path.getsize(DB_PATH) / 1024, 1)
        st.info(f"Database: `{DB_PATH}` — Size: **{size_kb} KB**")


# ═══════════════════════════════════════════════════════════════
# TAB 4: CHANGE OWN PASSWORD (available to all)
# ═══════════════════════════════════════════════════════════════
with tab_password:
    st.markdown("### 🔑 Change Your Password")
    st.info(f"Changing password for: **{user.get('full_name')}** ({user.get('username')})")

    with st.form("change_pw_form"):
        old_pw  = st.text_input("Current Password *", type="password")
        new_pw  = st.text_input("New Password *", type="password")
        conf_pw = st.text_input("Confirm New Password *", type="password")

        if st.form_submit_button("🔑 Update Password", type="primary"):
            from database import authenticate_user
            valid = authenticate_user(user["username"], old_pw)
            if not valid:
                st.error("Current password is incorrect.")
            elif new_pw != conf_pw:
                st.error("New passwords do not match.")
            elif len(new_pw) < 6:
                st.error("Password must be at least 6 characters.")
            else:
                change_password(user["id"], new_pw)
                st.success("Password updated successfully! Please log in again.")
                from auth import logout
                logout()
                st.rerun()
