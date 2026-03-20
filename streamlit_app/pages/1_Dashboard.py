"""
Dashboard — real-time metrics, attendance trends, quick actions
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth import require_login, show_user_info_sidebar, current_campus_id, has_role
from database import (
    get_dashboard_stats, get_recent_attendance_summary,
    get_all_events, get_todays_events, get_testimonials,
    get_all_members, get_all_campuses
)

st.set_page_config(page_title="Dashboard | Church CRM", page_icon="📊", layout="wide")
require_login()
show_user_info_sidebar()

st.markdown("## 📊 Dashboard")
st.markdown("---")

# Campus filter (Bishop sees all, others see their campus)
campuses = get_all_campuses()
campus_map = {c["name"]: c["id"] for c in campuses}

if has_role("Bishop"):
    campus_options = ["All Campuses"] + [c["name"] for c in campuses]
    selected_campus_name = st.selectbox("Filter by Campus", campus_options, key="dash_campus")
    selected_campus_id = None if selected_campus_name == "All Campuses" else campus_map[selected_campus_name]
else:
    selected_campus_id = current_campus_id()
    campus_name = next((c["name"] for c in campuses if c["id"] == selected_campus_id), "My Campus")
    st.info(f"Showing data for: **{campus_name}**")

# ── Key Metrics ──────────────────────────────────────────────────────────────
stats = get_dashboard_stats(selected_campus_id)

col1, col2, col3, col4, col5, col6 = st.columns(6)

def metric_card(col, icon, label, value, color="#1a237e"):
    col.markdown(f"""
    <div style='background:{color};color:white;padding:1rem;border-radius:10px;text-align:center;'>
        <div style='font-size:1.8rem'>{icon}</div>
        <div style='font-size:2rem;font-weight:700'>{value}</div>
        <div style='font-size:0.8rem;opacity:0.9'>{label}</div>
    </div>
    """, unsafe_allow_html=True)

metric_card(col1, "👥", "Total Members",    stats["total_members"],    "#1a237e")
metric_card(col2, "✅", "Today's Attendance", stats["today_attendance"], "#2e7d32")
metric_card(col3, "❌", "Missing Members",   stats["missing_members"],  "#c62828")
metric_card(col4, "⏳", "Pending Approvals", stats["pending_approvals"], "#e65100")
metric_card(col5, "🌟", "New Seekers Today", stats["new_seekers"],        "#6a1b9a")
metric_card(col6, "📅", "Events Today",      stats["today_events"],      "#00695c")

st.markdown("<br>", unsafe_allow_html=True)

# ── Attendance Trend Chart ───────────────────────────────────────────────────
st.markdown("### 📈 Recent Attendance Trend")
summary = get_recent_attendance_summary(campus_id=selected_campus_id, limit=10)

if summary:
    df_trend = pd.DataFrame(summary)
    df_trend["event_date"] = pd.to_datetime(df_trend["event_date"])
    df_trend = df_trend.sort_values("event_date")

    fig = px.bar(
        df_trend,
        x="event_date",
        y="attended",
        color="event_type",
        text="attended",
        labels={"event_date": "Date", "attended": "Attendance", "event_type": "Event Type"},
        color_discrete_sequence=px.colors.qualitative.Set2,
        title="Attendance by Event",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        xaxis_tickformat="%d %b",
        legend_title="Event Type",
        height=350,
    )
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No attendance data yet. Create events and mark attendance to see trends.")

# ── Two Column Section ───────────────────────────────────────────────────────
left_col, right_col = st.columns(2)

# Today's Events
with left_col:
    st.markdown("### 📅 Today's Events")
    today_events = get_todays_events(selected_campus_id)
    if today_events:
        for ev in today_events:
            attended = 0
            from database import get_attendance_count
            attended = get_attendance_count(ev["id"])
            st.markdown(f"""
            <div style='background:#f3f4ff;padding:0.8rem;border-radius:8px;
                        border-left:4px solid #1a237e;margin-bottom:0.5rem'>
                <b>{ev['name']}</b> — {ev['event_type']}<br>
                <small>🕐 {ev['event_time'] or 'TBD'} &nbsp;|&nbsp; ✅ {attended} attended</small>
            </div>
            """, unsafe_allow_html=True)
    else:
        st.info("No events scheduled for today.")

# Member Status Breakdown
with right_col:
    st.markdown("### 👥 Member Status Overview")
    all_members = get_all_members(campus_id=selected_campus_id)
    if all_members:
        df_members = pd.DataFrame(all_members)
        status_counts = df_members["status"].value_counts().reset_index()
        status_counts.columns = ["Status", "Count"]

        color_map = {
            "Approved": "#2e7d32",
            "Pending": "#e65100",
            "Verified": "#1565c0",
            "Rejected": "#c62828",
        }
        fig_pie = px.pie(
            status_counts,
            names="Status",
            values="Count",
            color="Status",
            color_discrete_map=color_map,
            hole=0.4,
        )
        fig_pie.update_layout(height=280, showlegend=True, margin=dict(t=10, b=10))
        st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.info("No members registered yet.")

# ── Testimonials ─────────────────────────────────────────────────────────────
st.markdown("### 💬 Recent Testimonials")
testimonials = get_testimonials(campus_id=selected_campus_id, limit=5)
if testimonials:
    for t in testimonials:
        st.markdown(f"""
        <div style='background:#fff9e6;padding:1rem;border-radius:8px;
                    border-left:4px solid #f9a825;margin-bottom:0.5rem'>
            <i>"{t['content']}"</i><br>
            <small>— <b>{t['first_name']} {t['last_name']}</b> &nbsp;|&nbsp;
            Added by {t['added_by_name']} &nbsp;|&nbsp; {t['created_at'][:10]}</small>
        </div>
        """, unsafe_allow_html=True)
else:
    st.info("No testimonials yet.")
