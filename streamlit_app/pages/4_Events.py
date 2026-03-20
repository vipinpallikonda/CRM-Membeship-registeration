"""
Events — Create and manage church events/services
"""

import streamlit as st
import pandas as pd
from datetime import date, time
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth import require_login, show_user_info_sidebar, current_user, can_manage_events, has_role, current_campus_id
from database import add_event, get_all_events, get_event_by_id, get_all_campuses, get_attendance_count

st.set_page_config(page_title="Events | Church CRM", page_icon="📅", layout="wide")
require_login()
show_user_info_sidebar()

user = current_user()
campuses = get_all_campuses()
campus_map = {c["name"]: c["id"] for c in campuses}

st.markdown("## 📅 Event Management")
st.markdown("---")

tab_list, tab_create = st.tabs(["📋 All Events", "➕ Create Event"])


# ═══════════════════════════════════════════════════════════════
# TAB 1: EVENT LIST
# ═══════════════════════════════════════════════════════════════
with tab_list:
    st.markdown("### 📋 All Events")

    filter_col1, filter_col2 = st.columns(2)
    with filter_col1:
        if has_role("Bishop"):
            campus_options = ["All Campuses"] + [c["name"] for c in campuses]
            sel_campus_name = st.selectbox("Campus", campus_options, key="evt_campus")
            sel_campus_id = None if sel_campus_name == "All Campuses" else campus_map[sel_campus_name]
        else:
            sel_campus_id = current_campus_id()
    with filter_col2:
        event_types = ["All Types", "Sunday Service", "Midweek Service", "Prayer Meeting",
                       "Youth Service", "Special Event", "Life Group"]
        sel_type = st.selectbox("Event Type", event_types, key="evt_type")

    events = get_all_events(campus_id=sel_campus_id)
    if sel_type != "All Types":
        events = [e for e in events if e["event_type"] == sel_type]

    if events:
        # Summary cards for upcoming events
        today_str = date.today().isoformat()
        upcoming = [e for e in events if e["event_date"] >= today_str]
        past = [e for e in events if e["event_date"] < today_str]

        if upcoming:
            st.markdown("#### 🔜 Upcoming Events")
            up_cols = st.columns(min(len(upcoming), 3))
            for i, ev in enumerate(upcoming[:6]):
                with up_cols[i % 3]:
                    att_count = get_attendance_count(ev["id"])
                    st.markdown(f"""
                    <div style='background:#e8eaf6;padding:1rem;border-radius:10px;
                                border-top:4px solid #1a237e;margin-bottom:1rem'>
                        <b>{ev['name']}</b><br>
                        <small>📅 {ev['event_date']} &nbsp; 🕐 {ev['event_time'] or 'TBD'}</small><br>
                        <small>🏛 {ev['campus_name']} &nbsp; | &nbsp; 🏷 {ev['event_type']}</small><br>
                        <small>✅ {att_count} attended</small>
                    </div>
                    """, unsafe_allow_html=True)

        st.markdown("#### 📋 Event Table")
        df = pd.DataFrame(events)
        df["attendance"] = df["id"].apply(get_attendance_count)
        display_cols = ["id", "name", "event_type", "event_date", "event_time",
                        "campus_name", "attendance", "created_by_name"]
        df_show = df[display_cols].copy()
        df_show.columns = ["ID", "Name", "Type", "Date", "Time", "Campus", "Attendance", "Created By"]

        type_colors = {
            "Sunday Service":   "background-color:#e8f5e9",
            "Midweek Service":  "background-color:#e3f2fd",
            "Prayer Meeting":   "background-color:#fce4ec",
            "Youth Service":    "background-color:#f3e5f5",
            "Special Event":    "background-color:#fff8e1",
            "Life Group":       "background-color:#e0f7fa",
        }

        def style_type(val):
            return type_colors.get(val, "")

        st.dataframe(
            df_show.style.applymap(style_type, subset=["Type"]),
            use_container_width=True,
            height=400
        )
        st.caption(f"Total events: {len(events)} | Upcoming: {len(upcoming)} | Past: {len(past)}")
    else:
        st.info("No events found. Create your first event using the 'Create Event' tab.")


# ═══════════════════════════════════════════════════════════════
# TAB 2: CREATE EVENT
# ═══════════════════════════════════════════════════════════════
with tab_create:
    st.markdown("### ➕ Create New Event")

    if not can_manage_events():
        st.warning("Only Staff, Pastors, and Bishops can create events.")
    else:
        with st.form("create_event_form"):
            ec1, ec2 = st.columns(2)
            event_name = ec1.text_input("Event Name *", placeholder="e.g. Sunday Morning Service")
            event_type = ec2.selectbox("Event Type *", [
                "Sunday Service", "Midweek Service", "Prayer Meeting",
                "Youth Service", "Special Event", "Life Group"
            ])

            ec3, ec4 = st.columns(2)
            event_date = ec3.date_input("Event Date *", value=date.today())
            event_time = ec4.time_input("Event Time", value=time(9, 0))

            if has_role("Bishop"):
                campus_names = [c["name"] for c in campuses]
                campus_sel = st.selectbox("Campus *", campus_names)
                event_campus_id = campus_map[campus_sel]
            else:
                event_campus_id = current_campus_id()
                campus_display = next((c["name"] for c in campuses if c["id"] == event_campus_id), "—")
                st.info(f"Campus: **{campus_display}**")

            description = st.text_area("Description / Notes", placeholder="Optional event description...")

            submitted = st.form_submit_button("📅 Create Event", type="primary")
            if submitted:
                if not event_name.strip():
                    st.error("Event name is required.")
                else:
                    try:
                        new_id = add_event({
                            "name": event_name.strip(),
                            "event_type": event_type,
                            "event_date": str(event_date),
                            "event_time": str(event_time),
                            "campus_id": event_campus_id,
                            "description": description.strip(),
                            "created_by": user["id"],
                        })
                        st.success(f"Event **{event_name}** created successfully! (ID: {new_id})")
                        st.balloons()
                    except Exception as e:
                        st.error(f"Failed to create event: {e}")

        # Quick event creation tips
        st.markdown("---")
        st.markdown("""
        **Event Type Guide:**
        - **Sunday Service** — Regular weekly worship service
        - **Midweek Service** — Wednesday or mid-week gathering
        - **Prayer Meeting** — Dedicated prayer sessions
        - **Youth Service** — Services for youth/young adults
        - **Special Event** — Conferences, crusades, dedications
        - **Life Group** — Small group meetings
        """)
