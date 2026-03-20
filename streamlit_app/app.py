"""
app.py — Main entry point: Login page for Church CRM System
"""

import streamlit as st
from auth import login, is_logged_in, show_user_info_sidebar

st.set_page_config(
    page_title="Church CRM System",
    page_icon="⛪",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-header {
        text-align: center;
        padding: 2rem 0 1rem 0;
        color: #1a237e;
    }
    .login-card {
        background: #f8f9ff;
        padding: 2rem;
        border-radius: 12px;
        border: 1px solid #e3e8ff;
    }
    .stButton > button {
        width: 100%;
        background-color: #1a237e;
        color: white;
        border: none;
        padding: 0.6rem;
        border-radius: 8px;
        font-size: 1rem;
        font-weight: 600;
    }
    .stButton > button:hover {
        background-color: #283593;
    }
    .demo-creds {
        background: #e8f5e9;
        padding: 1rem;
        border-radius: 8px;
        font-size: 0.85rem;
        margin-top: 1rem;
    }
</style>
""", unsafe_allow_html=True)

# ── If already logged in, show welcome ──────────────────────────────────────
if is_logged_in():
    show_user_info_sidebar()
    st.markdown("<h1 class='main-header'>⛪ Church CRM System</h1>", unsafe_allow_html=True)
    st.success(f"Welcome back! Use the sidebar to navigate.")
    st.info("👈 Select a page from the left sidebar to get started.")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        ### 📊 Dashboard
        Real-time attendance insights, member counts, and key metrics.
        """)
    with col2:
        st.markdown("""
        ### 👥 Members
        Register new members, manage profiles, and track approvals.
        """)
    with col3:
        st.markdown("""
        ### ✅ Attendance
        Mark attendance via RFID, manual entry, or visitor check-in.
        """)
    st.stop()

# ── Login Page ───────────────────────────────────────────────────────────────
st.markdown("<h1 class='main-header'>⛪ Church CRM & Membership System</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;color:#555;margin-bottom:2rem'>Membership Registration & Attendance Management</p>",
            unsafe_allow_html=True)

col_left, col_center, col_right = st.columns([1, 1.2, 1])

with col_center:
    with st.container():
        st.markdown("<div class='login-card'>", unsafe_allow_html=True)
        st.markdown("### 🔐 Sign In")

        username = st.text_input("Username", placeholder="Enter your username")
        password = st.text_input("Password", type="password", placeholder="Enter your password")

        if st.button("Login", key="login_btn"):
            if not username or not password:
                st.error("Please enter both username and password.")
            else:
                if login(username, password):
                    st.success("Login successful! Redirecting...")
                    st.rerun()
                else:
                    st.error("Invalid username or password. Please try again.")

        st.markdown("""
        <div class='demo-creds'>
        <b>Demo Credentials:</b><br>
        🟣 Bishop: <code>bishop</code> / <code>admin123</code><br>
        🔵 Pastor: <code>pastor1</code> / <code>pastor123</code><br>
        🟢 Staff: <code>staff1</code> / <code>staff123</code>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("</div>", unsafe_allow_html=True)
