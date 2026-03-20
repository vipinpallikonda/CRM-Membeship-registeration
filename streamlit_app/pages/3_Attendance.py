"""
Attendance — RFID check-in, manual check-in, visitor/seeker log
"""

import streamlit as st
import pandas as pd
from datetime import date
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth import require_login, show_user_info_sidebar, current_user, has_role, current_campus_id
from database import (
    get_all_events, get_todays_events, get_all_members,
    mark_attendance, get_attendance_for_event, get_absent_members,
    get_attendance_count, add_visitor, get_visitors_for_event,
    count_new_seekers, get_attendance_history, get_all_campuses,
    get_member_by_rfid, get_member_by_id
)

st.set_page_config(page_title="Attendance | Church CRM", page_icon="✅", layout="wide")
require_login()
show_user_info_sidebar()

user = current_user()
campuses = get_all_campuses()
campus_map = {c["name"]: c["id"] for c in campuses}

st.markdown("## ✅ Attendance Management")
st.markdown("---")

tab_checkin, tab_rfid, tab_view, tab_visitor, tab_history = st.tabs([
    "✋ Manual Check-In", "📡 RFID Check-In", "📋 View Attendance", "🌟 Visitors / Seekers", "📜 Member History"
])


# ── Shared: select event ─────────────────────────────────────────────────────
def event_selector(key_prefix, campus_id=None):
    events = get_all_events(campus_id=campus_id)
    if not events:
        st.warning("No events found. Please create an event first.")
        return None
    event_labels = [f"{e['event_date']} — {e['name']} ({e['event_type']})" for e in events]
    sel = st.selectbox("Select Event", event_labels, key=f"{key_prefix}_event_sel")
    idx = event_labels.index(sel)
    return events[idx]


# ═══════════════════════════════════════════════════════════════
# TAB 1: MANUAL CHECK-IN
# ═══════════════════════════════════════════════════════════════
with tab_checkin:
    st.markdown("### ✋ Manual Attendance Entry")

    campus_id_filter = current_campus_id() if not has_role("Bishop") else None
    selected_event = event_selector("manual", campus_id=campus_id_filter)

    if selected_event:
        event_id = selected_event["id"]
        event_campus = selected_event["campus_id"]

        # Current attendance count
        current_count = get_attendance_count(event_id)
        st.metric("Current Attendance", current_count)

        # Member selector
        approved_members = get_all_members(campus_id=event_campus, status="Approved")
        if not approved_members:
            st.warning("No approved members for this campus.")
        else:
            member_labels = [f"{m['first_name']} {m['last_name']} ({m['phone'] or 'no phone'})"
                             for m in approved_members]
            search = st.text_input("🔍 Search member name / phone", key="manual_search")

            filtered = approved_members
            if search:
                filtered = [m for m in approved_members
                            if search.lower() in (m["first_name"] + " " + m["last_name"]).lower()
                            or search in (m["phone"] or "")]

            if filtered:
                labels = [f"{m['id']} — {m['first_name']} {m['last_name']}" for m in filtered]
                sel_str = st.selectbox("Select Member", labels, key="manual_member_sel")
                sel_member_id = int(sel_str.split(" — ")[0])

                if st.button("✅ Mark Attendance", key="manual_mark_btn", type="primary"):
                    success = mark_attendance(
                        sel_member_id, event_id, "Manual",
                        event_campus, user["id"]
                    )
                    if success:
                        st.success("Attendance marked successfully!")
                        st.rerun()
                    else:
                        st.warning("This member is already marked for this event.")
            else:
                st.info("No members match your search.")


# ═══════════════════════════════════════════════════════════════
# TAB 2: RFID CHECK-IN
# ═══════════════════════════════════════════════════════════════
with tab_rfid:
    st.markdown("### 📡 RFID Card Check-In")
    st.info("In a live system, RFID readers send card IDs automatically. Enter the card ID below to simulate.")

    campus_id_filter = current_campus_id() if not has_role("Bishop") else None
    selected_event_rfid = event_selector("rfid", campus_id=campus_id_filter)

    if selected_event_rfid:
        event_id_rfid = selected_event_rfid["id"]
        event_campus_rfid = selected_event_rfid["campus_id"]

        col_rfid, col_count = st.columns([2, 1])
        with col_rfid:
            rfid_input = st.text_input(
                "📡 RFID Card ID",
                placeholder="Scan or type RFID card number...",
                key="rfid_input",
                label_visibility="visible"
            )
        with col_count:
            st.metric("Attendance Count", get_attendance_count(event_id_rfid))

        if st.button("✅ Check In by RFID", key="rfid_checkin_btn", type="primary"):
            if not rfid_input.strip():
                st.error("Please enter an RFID card ID.")
            else:
                member = get_member_by_rfid(rfid_input.strip())
                if not member:
                    st.error(f"No approved member found with RFID: **{rfid_input}**")
                    st.info("The member may not have an RFID card issued, or the card ID is wrong.")
                elif member["status"] != "Approved":
                    st.warning(f"Member **{member['first_name']} {member['last_name']}** is not yet approved.")
                else:
                    success = mark_attendance(
                        member["id"], event_id_rfid, "RFID",
                        event_campus_rfid, user["id"]
                    )
                    if success:
                        st.success(f"✅ Welcome, **{member['first_name']} {member['last_name']}**!")
                        st.balloons()
                    else:
                        st.warning(f"**{member['first_name']} {member['last_name']}** is already checked in.")

        # Bulk RFID (comma-separated)
        st.markdown("---")
        st.markdown("#### Bulk RFID Check-In")
        bulk_rfids = st.text_area(
            "Enter multiple RFID IDs (comma-separated)",
            placeholder="e.g. RFID001, RFID002, RFID003",
            key="bulk_rfid"
        )
        if st.button("⚡ Process Bulk Check-In", key="bulk_rfid_btn"):
            ids = [x.strip() for x in bulk_rfids.split(",") if x.strip()]
            success_count, dup_count, notfound_count = 0, 0, 0
            for rid in ids:
                m = get_member_by_rfid(rid)
                if not m:
                    notfound_count += 1
                else:
                    ok = mark_attendance(m["id"], event_id_rfid, "RFID", event_campus_rfid, user["id"])
                    if ok:
                        success_count += 1
                    else:
                        dup_count += 1
            st.success(f"✅ Checked in: **{success_count}** | Already in: {dup_count} | Not found: {notfound_count}")


# ═══════════════════════════════════════════════════════════════
# TAB 3: VIEW ATTENDANCE
# ═══════════════════════════════════════════════════════════════
with tab_view:
    st.markdown("### 📋 Event Attendance Records")

    campus_id_filter = current_campus_id() if not has_role("Bishop") else None
    selected_event_view = event_selector("view", campus_id=campus_id_filter)

    if selected_event_view:
        event_id_view = selected_event_view["id"]
        event_campus_view = selected_event_view["campus_id"]

        col_a, col_b = st.columns(2)
        attendance_list = get_attendance_for_event(event_id_view)
        absent_list = get_absent_members(event_id_view, event_campus_view)

        col_a.metric("✅ Attended", len(attendance_list))
        col_b.metric("❌ Absent", len(absent_list))

        sub_tab_attended, sub_tab_absent = st.tabs(["✅ Attended", "❌ Absent Members"])

        with sub_tab_attended:
            if attendance_list:
                df_att = pd.DataFrame(attendance_list)
                df_show = df_att[["first_name", "last_name", "rfid_card_id",
                                   "method", "check_in_time"]].copy()
                df_show.columns = ["First Name", "Last Name", "RFID", "Method", "Check-In Time"]
                df_show["Check-In Time"] = df_show["Check-In Time"].str[:19]
                st.dataframe(df_show, use_container_width=True, height=350)
            else:
                st.info("No attendance recorded for this event yet.")

        with sub_tab_absent:
            if absent_list:
                df_abs = pd.DataFrame(absent_list)
                df_abs_show = df_abs[["first_name", "last_name", "phone", "campus_name"]].copy()
                df_abs_show.columns = ["First Name", "Last Name", "Phone", "Campus"]
                st.dataframe(df_abs_show, use_container_width=True, height=350)
                st.caption(f"{len(absent_list)} member(s) absent")
            else:
                st.success("All approved members attended this event!")


# ═══════════════════════════════════════════════════════════════
# TAB 4: VISITORS / SEEKERS
# ═══════════════════════════════════════════════════════════════
with tab_visitor:
    st.markdown("### 🌟 Visitor & Seeker Registration")

    campus_id_filter = current_campus_id() if not has_role("Bishop") else None
    selected_event_vis = event_selector("visitor", campus_id=campus_id_filter)

    if selected_event_vis:
        event_id_vis = selected_event_vis["id"]
        event_campus_vis = selected_event_vis["campus_id"]

        seekers_count = count_new_seekers(event_id_vis)
        visitors = get_visitors_for_event(event_id_vis)
        col1, col2 = st.columns(2)
        col1.metric("Total Visitors", len(visitors))
        col2.metric("New Seekers", seekers_count)

        st.markdown("#### ➕ Add Visitor")
        with st.form("visitor_form"):
            vc1, vc2 = st.columns(2)
            vis_name  = vc1.text_input("Full Name *")
            vis_phone = vc2.text_input("Phone")
            vc3, vc4 = st.columns(2)
            vis_email  = vc3.text_input("Email")
            is_seeker  = vc4.checkbox("Is a New Seeker (First-time visitor seeking to know God)")
            vis_notes  = st.text_area("Notes")
            if st.form_submit_button("Add Visitor", type="primary"):
                if not vis_name.strip():
                    st.error("Full name is required.")
                else:
                    add_visitor({
                        "full_name": vis_name.strip(),
                        "phone": vis_phone.strip(),
                        "email": vis_email.strip(),
                        "event_id": event_id_vis,
                        "campus_id": event_campus_vis,
                        "is_seeker": 1 if is_seeker else 0,
                        "notes": vis_notes.strip(),
                    })
                    st.success(f"Visitor **{vis_name}** logged successfully!")
                    st.rerun()

        if visitors:
            st.markdown("#### 📋 Visitor List")
            df_vis = pd.DataFrame(visitors)
            df_vis_show = df_vis[["full_name", "phone", "email", "is_seeker", "notes", "visited_at"]].copy()
            df_vis_show.columns = ["Name", "Phone", "Email", "New Seeker?", "Notes", "Time"]
            df_vis_show["New Seeker?"] = df_vis_show["New Seeker?"].map({1: "Yes", 0: "No"})
            df_vis_show["Time"] = df_vis_show["Time"].str[:19]
            st.dataframe(df_vis_show, use_container_width=True)


# ═══════════════════════════════════════════════════════════════
# TAB 5: MEMBER ATTENDANCE HISTORY
# ═══════════════════════════════════════════════════════════════
with tab_history:
    st.markdown("### 📜 Member Attendance History")

    all_members = get_all_members(
        campus_id=current_campus_id() if not has_role("Bishop") else None,
        status="Approved"
    )
    if all_members:
        labels = [f"{m['id']} — {m['first_name']} {m['last_name']}" for m in all_members]
        sel = st.selectbox("Select Member", labels, key="hist_member_sel")
        sel_id = int(sel.split(" — ")[0])
        m_detail = get_member_by_id(sel_id)

        if m_detail:
            hc1, hc2 = st.columns([1, 2])
            with hc1:
                st.markdown(f"**{m_detail['first_name']} {m_detail['last_name']}**")
                st.markdown(f"📱 {m_detail['phone'] or '—'}")
                st.markdown(f"📍 {m_detail['campus_name'] or '—'}")
                st.markdown(f"🃏 RFID: {m_detail['rfid_card_id'] or 'Not issued'}")

            with hc2:
                history = get_attendance_history(sel_id)
                if history:
                    df_hist = pd.DataFrame(history)
                    df_hist_show = df_hist[["event_name", "event_date", "event_type", "method", "check_in_time"]].copy()
                    df_hist_show.columns = ["Event", "Date", "Type", "Method", "Check-In Time"]
                    df_hist_show["Check-In Time"] = df_hist_show["Check-In Time"].str[:19]
                    st.dataframe(df_hist_show, use_container_width=True, height=300)
                    st.caption(f"Total events attended: **{len(history)}**")
                else:
                    st.info("No attendance records for this member yet.")
    else:
        st.info("No approved members found.")
