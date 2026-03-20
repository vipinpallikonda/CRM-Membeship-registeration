"""
Reports — Attendance & membership reports with Excel/CSV export
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import io
from datetime import date, timedelta
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth import require_login, show_user_info_sidebar, has_role, current_campus_id
from database import (
    get_all_members, get_all_events, get_attendance_for_event,
    get_absent_members, get_attendance_count, get_all_campuses,
    get_recent_attendance_summary, get_visitors_for_event, get_connection
)

st.set_page_config(page_title="Reports | Church CRM", page_icon="📑", layout="wide")
require_login()
show_user_info_sidebar()

campuses = get_all_campuses()
campus_map = {c["name"]: c["id"] for c in campuses}

st.markdown("## 📑 Reports & Analytics")
st.markdown("---")

tab_attend, tab_members, tab_trends, tab_export = st.tabs([
    "📊 Attendance Report", "👥 Member Report", "📈 Trends", "⬇️ Export Data"
])


def to_excel(df: pd.DataFrame) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Report")
    return buf.getvalue()


def to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


# Campus filter helper
def campus_filter_widget(key):
    if has_role("Bishop"):
        opts = ["All Campuses"] + [c["name"] for c in campuses]
        sel = st.selectbox("Campus", opts, key=key)
        return None if sel == "All Campuses" else campus_map[sel]
    return current_campus_id()


# ═══════════════════════════════════════════════════════════════
# TAB 1: ATTENDANCE REPORT
# ═══════════════════════════════════════════════════════════════
with tab_attend:
    st.markdown("### 📊 Attendance by Event")

    selected_campus = campus_filter_widget("att_campus")
    events = get_all_events(campus_id=selected_campus)

    if events:
        event_labels = [f"{e['event_date']} — {e['name']} ({e['event_type']})" for e in events]
        sel_event_label = st.selectbox("Select Event", event_labels, key="rpt_event_sel")
        sel_event = events[event_labels.index(sel_event_label)]
        event_id = sel_event["id"]

        attendance = get_attendance_for_event(event_id)
        absent = get_absent_members(event_id, sel_event["campus_id"])

        mc1, mc2, mc3 = st.columns(3)
        mc1.metric("✅ Attended", len(attendance))
        mc2.metric("❌ Absent", len(absent))
        if len(attendance) + len(absent) > 0:
            pct = round(len(attendance) / (len(attendance) + len(absent)) * 100, 1)
            mc3.metric("📊 Attendance Rate", f"{pct}%")

        sub1, sub2 = st.tabs(["Attended", "Absent"])

        with sub1:
            if attendance:
                df_att = pd.DataFrame(attendance)
                df_att_show = df_att[["first_name", "last_name", "rfid_card_id",
                                       "method", "check_in_time"]].copy()
                df_att_show.columns = ["First Name", "Last Name", "RFID", "Method", "Check-In Time"]
                df_att_show["Check-In Time"] = df_att_show["Check-In Time"].str[:19]
                st.dataframe(df_att_show, use_container_width=True, height=320)

                col_dl1, col_dl2 = st.columns(2)
                col_dl1.download_button(
                    "⬇️ Download Excel",
                    data=to_excel(df_att_show),
                    file_name=f"attendance_{sel_event['event_date']}_{event_id}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="att_excel"
                )
                col_dl2.download_button(
                    "⬇️ Download CSV",
                    data=to_csv(df_att_show),
                    file_name=f"attendance_{sel_event['event_date']}_{event_id}.csv",
                    mime="text/csv",
                    key="att_csv"
                )
            else:
                st.info("No attendance recorded for this event.")

        with sub2:
            if absent:
                df_abs = pd.DataFrame(absent)
                df_abs_show = df_abs[["first_name", "last_name", "phone", "campus_name"]].copy()
                df_abs_show.columns = ["First Name", "Last Name", "Phone", "Campus"]
                st.dataframe(df_abs_show, use_container_width=True, height=320)

                col_dl3, col_dl4 = st.columns(2)
                col_dl3.download_button(
                    "⬇️ Download Excel (Absent)",
                    data=to_excel(df_abs_show),
                    file_name=f"absent_{sel_event['event_date']}_{event_id}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    key="abs_excel"
                )
                col_dl4.download_button(
                    "⬇️ Download CSV (Absent)",
                    data=to_csv(df_abs_show),
                    file_name=f"absent_{sel_event['event_date']}_{event_id}.csv",
                    mime="text/csv",
                    key="abs_csv"
                )
            else:
                st.success("All members attended this event!")
    else:
        st.info("No events found.")


# ═══════════════════════════════════════════════════════════════
# TAB 2: MEMBER REPORT
# ═══════════════════════════════════════════════════════════════
with tab_members:
    st.markdown("### 👥 Member Report")

    selected_campus_m = campus_filter_widget("mem_rpt_campus")
    status_filter = st.selectbox("Status Filter", ["All", "Approved", "Pending", "Verified", "Rejected"],
                                  key="mem_rpt_status")

    members = get_all_members(
        campus_id=selected_campus_m,
        status=None if status_filter == "All" else status_filter
    )

    if members:
        df_mem = pd.DataFrame(members)
        display_cols = ["id", "first_name", "last_name", "email", "phone",
                        "date_of_birth", "gender", "campus_name",
                        "status", "rfid_card_id", "life_group_leader", "created_at"]
        df_mem_show = df_mem[display_cols].copy()
        df_mem_show.columns = ["ID", "First Name", "Last Name", "Email", "Phone",
                                "DOB", "Gender", "Campus", "Status", "RFID Card",
                                "Life Group Leader", "Registered"]
        df_mem_show["Registered"] = df_mem_show["Registered"].str[:10]

        # Stats
        stat_cols = st.columns(4)
        status_counts = df_mem["status"].value_counts()
        stat_cols[0].metric("Total", len(members))
        stat_cols[1].metric("Approved", status_counts.get("Approved", 0))
        stat_cols[2].metric("Pending", status_counts.get("Pending", 0))
        stat_cols[3].metric("Rejected", status_counts.get("Rejected", 0))

        # Gender breakdown
        if "gender" in df_mem.columns:
            gc = df_mem["gender"].value_counts().reset_index()
            gc.columns = ["Gender", "Count"]
            fig_gender = px.bar(gc, x="Gender", y="Count",
                                color="Gender", title="Members by Gender",
                                color_discrete_sequence=["#1a237e", "#c62828", "#2e7d32"])
            fig_gender.update_layout(height=250, showlegend=False)
            st.plotly_chart(fig_gender, use_container_width=True)

        st.dataframe(df_mem_show, use_container_width=True, height=350)

        dl1, dl2 = st.columns(2)
        dl1.download_button(
            "⬇️ Download Excel",
            data=to_excel(df_mem_show),
            file_name="members_report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="mem_excel"
        )
        dl2.download_button(
            "⬇️ Download CSV",
            data=to_csv(df_mem_show),
            file_name="members_report.csv",
            mime="text/csv",
            key="mem_csv"
        )
    else:
        st.info("No members found.")


# ═══════════════════════════════════════════════════════════════
# TAB 3: TRENDS
# ═══════════════════════════════════════════════════════════════
with tab_trends:
    st.markdown("### 📈 Attendance Trends")

    selected_campus_t = campus_filter_widget("trend_campus")
    limit = st.slider("Number of recent events to show", 5, 30, 10, key="trend_limit")

    summary = get_recent_attendance_summary(campus_id=selected_campus_t, limit=limit)

    if summary:
        df_trend = pd.DataFrame(summary)
        df_trend["event_date"] = pd.to_datetime(df_trend["event_date"])
        df_trend = df_trend.sort_values("event_date")

        # Line chart — overall trend
        fig_line = px.line(
            df_trend, x="event_date", y="attended",
            markers=True, title="Attendance Over Time",
            labels={"event_date": "Date", "attended": "Attendance"},
            color_discrete_sequence=["#1a237e"]
        )
        fig_line.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                                xaxis_tickformat="%d %b", height=300)
        st.plotly_chart(fig_line, use_container_width=True)

        # Bar chart — by event type
        type_summary = df_trend.groupby("event_type")["attended"].mean().reset_index()
        type_summary.columns = ["Event Type", "Avg Attendance"]
        fig_type = px.bar(
            type_summary, x="Event Type", y="Avg Attendance",
            color="Event Type", title="Average Attendance by Event Type",
            color_discrete_sequence=px.colors.qualitative.Set2,
            text="Avg Attendance"
        )
        fig_type.update_traces(texttemplate="%{text:.0f}", textposition="outside")
        fig_type.update_layout(showlegend=False, height=300, plot_bgcolor="white")
        st.plotly_chart(fig_type, use_container_width=True)

        # Summary table
        st.dataframe(
            df_trend[["event_date", "name", "event_type", "attended"]].rename(columns={
                "event_date": "Date", "name": "Event", "event_type": "Type", "attended": "Attendance"
            }),
            use_container_width=True,
            height=250
        )
    else:
        st.info("No attendance data to show trends. Mark attendance for events first.")


# ═══════════════════════════════════════════════════════════════
# TAB 4: EXPORT DATA
# ═══════════════════════════════════════════════════════════════
with tab_export:
    st.markdown("### ⬇️ Full Data Export")

    selected_campus_e = campus_filter_widget("export_campus")

    st.markdown("#### All Members")
    all_members_export = get_all_members(campus_id=selected_campus_e)
    if all_members_export:
        df_export = pd.DataFrame(all_members_export)
        cols_to_drop = ["password_hash"] if "password_hash" in df_export.columns else []
        df_export = df_export.drop(columns=cols_to_drop, errors="ignore")
        ec1, ec2 = st.columns(2)
        ec1.download_button(
            "⬇️ All Members — Excel",
            data=to_excel(df_export),
            file_name="all_members.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="export_all_excel"
        )
        ec2.download_button(
            "⬇️ All Members — CSV",
            data=to_csv(df_export),
            file_name="all_members.csv",
            mime="text/csv",
            key="export_all_csv"
        )
        st.caption(f"{len(all_members_export)} total member records")

    st.markdown("#### All Events with Attendance Summary")
    all_events_export = get_all_events(campus_id=selected_campus_e)
    if all_events_export:
        df_events = pd.DataFrame(all_events_export)
        df_events["attendance_count"] = df_events["id"].apply(get_attendance_count)
        df_events_show = df_events[["id", "name", "event_type", "event_date",
                                     "event_time", "campus_name", "attendance_count"]].copy()
        df_events_show.columns = ["ID", "Name", "Type", "Date", "Time", "Campus", "Attendance"]
        ec3, ec4 = st.columns(2)
        ec3.download_button(
            "⬇️ All Events — Excel",
            data=to_excel(df_events_show),
            file_name="all_events.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            key="export_evt_excel"
        )
        ec4.download_button(
            "⬇️ All Events — CSV",
            data=to_csv(df_events_show),
            file_name="all_events.csv",
            mime="text/csv",
            key="export_evt_csv"
        )

    st.markdown("---")
    st.info("PDF export: Use your browser's **Print → Save as PDF** feature on any report page.")
