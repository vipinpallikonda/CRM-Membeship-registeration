"""
auth.py — Session management and role-based access control helpers
"""

import streamlit as st
from database import authenticate_user

ROLE_HIERARCHY = {
    "Bishop": 4,
    "Pastor": 3,
    "Staff": 2,
    "Life Group Leader": 1,
}


def login(username: str, password: str) -> bool:
    user = authenticate_user(username, password)
    if user:
        st.session_state["user"] = user
        st.session_state["logged_in"] = True
        return True
    return False


def logout():
    st.session_state.clear()


def is_logged_in() -> bool:
    return st.session_state.get("logged_in", False)


def current_user() -> dict:
    return st.session_state.get("user", {})


def current_role() -> str:
    return current_user().get("role", "")


def current_campus_id():
    return current_user().get("campus_id")


def has_role(*roles) -> bool:
    """Check if the current user has one of the given roles."""
    return current_role() in roles


def require_login():
    """Call at top of every page — redirects to login if not authenticated."""
    if not is_logged_in():
        st.warning("Please log in to access this page.")
        st.stop()


def require_role(*roles):
    """Call after require_login — stops page if user lacks required role."""
    require_login()
    if not has_role(*roles):
        st.error(f"Access denied. This page requires one of: {', '.join(roles)}")
        st.stop()


def can_approve() -> bool:
    return has_role("Bishop", "Pastor")


def can_manage_events() -> bool:
    return has_role("Bishop", "Pastor", "Staff")


def can_manage_users() -> bool:
    return has_role("Bishop")


def role_badge_color(role: str) -> str:
    colors = {
        "Bishop": "#7B2D8B",
        "Pastor": "#1565C0",
        "Staff": "#2E7D32",
        "Life Group Leader": "#E65100",
    }
    return colors.get(role, "#555")


def show_user_info_sidebar():
    user = current_user()
    if not user:
        return
    role = user.get("role", "")
    color = role_badge_color(role)
    st.sidebar.markdown("---")
    st.sidebar.markdown(
        f"**{user.get('full_name', '')}**  \n"
        f"<span style='background:{color};color:white;padding:2px 8px;"
        f"border-radius:4px;font-size:12px'>{role}</span>  \n"
        f"📍 {user.get('campus_name', 'All Campuses')}",
        unsafe_allow_html=True,
    )
    if st.sidebar.button("🚪 Logout", key="logout_btn"):
        logout()
        st.rerun()
