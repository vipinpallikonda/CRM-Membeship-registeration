"""
Member Registration — 4-step wizard + member list + approval workflow
"""

import streamlit as st
import pandas as pd
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from auth import require_login, show_user_info_sidebar, current_user, can_approve, has_role, current_campus_id
from database import (
    add_member, update_member, get_member_by_id, get_all_members,
    approve_member, reject_member, get_all_campuses, add_testimonial
)

st.set_page_config(page_title="Members | Church CRM", page_icon="👥", layout="wide")
require_login()
show_user_info_sidebar()

user = current_user()
campuses = get_all_campuses()
campus_map = {c["name"]: c["id"] for c in campuses}
campus_id_to_name = {c["id"]: c["name"] for c in campuses}

tab_list, tab_register, tab_pending = st.tabs(["👥 All Members", "➕ Register New Member", "⏳ Pending Approvals"])


# ═══════════════════════════════════════════════════════════════
# TAB 1: ALL MEMBERS
# ═══════════════════════════════════════════════════════════════
with tab_list:
    st.markdown("### 👥 Member Directory")

    filter_col1, filter_col2, filter_col3 = st.columns(3)
    with filter_col1:
        if has_role("Bishop"):
            campus_filter_options = ["All Campuses"] + [c["name"] for c in campuses]
            sel_campus_name = st.selectbox("Campus", campus_filter_options, key="mem_campus")
            sel_campus_id = None if sel_campus_name == "All Campuses" else campus_map[sel_campus_name]
        else:
            sel_campus_id = current_campus_id()
    with filter_col2:
        sel_status = st.selectbox("Status", ["All", "Approved", "Pending", "Verified", "Rejected"], key="mem_status")
    with filter_col3:
        search_term = st.text_input("🔍 Search by name / phone", key="mem_search")

    members = get_all_members(
        campus_id=sel_campus_id,
        status=None if sel_status == "All" else sel_status
    )

    if search_term:
        members = [
            m for m in members
            if search_term.lower() in (m["first_name"] + " " + m["last_name"]).lower()
            or search_term in (m["phone"] or "")
        ]

    if members:
        df = pd.DataFrame(members)
        display_cols = ["id", "first_name", "last_name", "email", "phone",
                        "campus_name", "status", "rfid_card_id", "created_at"]
        df_display = df[display_cols].copy()
        df_display.columns = ["ID", "First Name", "Last Name", "Email", "Phone",
                               "Campus", "Status", "RFID Card", "Registered"]
        df_display["Registered"] = df_display["Registered"].str[:10]

        # Colour-coded status
        def style_status(val):
            colors = {
                "Approved": "background-color:#c8e6c9;color:#1b5e20",
                "Pending": "background-color:#fff3e0;color:#e65100",
                "Verified": "background-color:#e3f2fd;color:#0d47a1",
                "Rejected": "background-color:#ffebee;color:#b71c1c",
            }
            return colors.get(val, "")

        st.dataframe(
            df_display.style.applymap(style_status, subset=["Status"]),
            use_container_width=True,
            height=400,
        )

        st.caption(f"Showing {len(members)} member(s)")

        # Member detail expander
        st.markdown("#### 🔍 View Member Details")
        member_ids = [f"{m['id']} — {m['first_name']} {m['last_name']}" for m in members]
        sel_member_str = st.selectbox("Select Member", member_ids, key="mem_detail_sel")
        if sel_member_str:
            sel_id = int(sel_member_str.split(" — ")[0])
            m = get_member_by_id(sel_id)
            if m:
                d1, d2, d3 = st.columns(3)
                with d1:
                    st.markdown(f"**Name:** {m['first_name']} {m['last_name']}")
                    st.markdown(f"**Email:** {m['email'] or '—'}")
                    st.markdown(f"**Phone:** {m['phone'] or '—'}")
                    st.markdown(f"**DOB:** {m['date_of_birth'] or '—'}")
                    st.markdown(f"**Gender:** {m['gender'] or '—'}")
                with d2:
                    st.markdown(f"**Campus:** {m['campus_name'] or '—'}")
                    st.markdown(f"**Address:** {m['address'] or '—'}, {m['city'] or ''}")
                    st.markdown(f"**Occupation:** {m['occupation'] or '—'}")
                    st.markdown(f"**Marital Status:** {m['marital_status'] or '—'}")
                    st.markdown(f"**Life Group Leader:** {m['life_group_leader'] or '—'}")
                with d3:
                    st.markdown(f"**RFID Card:** {m['rfid_card_id'] or 'Not Issued'}")
                    st.markdown(f"**Status:** {m['status']}")
                    st.markdown(f"**Emergency Contact:** {m['emergency_contact'] or '—'}")
                    st.markdown(f"**Emergency Phone:** {m['emergency_phone'] or '—'}")
                    st.markdown(f"**Registered:** {(m['created_at'] or '')[:10]}")

                # Add Testimonial
                if has_role("Bishop", "Pastor"):
                    with st.expander("Add Testimonial"):
                        test_text = st.text_area("Testimonial", key=f"test_{sel_id}")
                        if st.button("Save Testimonial", key=f"save_test_{sel_id}"):
                            if test_text.strip():
                                add_testimonial(sel_id, test_text.strip(), user["id"])
                                st.success("Testimonial saved!")
                                st.rerun()
    else:
        st.info("No members found with the selected filters.")


# ═══════════════════════════════════════════════════════════════
# TAB 2: 4-STEP REGISTRATION WIZARD
# ═══════════════════════════════════════════════════════════════
with tab_register:
    st.markdown("### ➕ New Member Registration")

    # Wizard step tracker
    if "reg_step" not in st.session_state:
        st.session_state.reg_step = 1
    if "reg_data" not in st.session_state:
        st.session_state.reg_data = {}

    step = st.session_state.reg_step

    # Progress bar
    progress_labels = ["Step 1: Personal Info", "Step 2: Contact & Address",
                       "Step 3: Church Info", "Step 4: Review & Submit"]
    cols = st.columns(4)
    for i, label in enumerate(progress_labels, 1):
        bg = "#1a237e" if i == step else ("#c8e6c9" if i < step else "#e0e0e0")
        fg = "white" if i <= step else "#555"
        cols[i - 1].markdown(
            f"<div style='background:{bg};color:{fg};padding:0.5rem;border-radius:6px;"
            f"text-align:center;font-size:0.8rem;font-weight:600'>{label}</div>",
            unsafe_allow_html=True
        )
    st.markdown("<br>", unsafe_allow_html=True)

    # ── STEP 1: Personal Information ────────────────────────────
    if step == 1:
        st.markdown("#### 👤 Personal Information")
        with st.form("step1_form"):
            c1, c2 = st.columns(2)
            first_name = c1.text_input("First Name *", value=st.session_state.reg_data.get("first_name", ""))
            last_name  = c2.text_input("Last Name *",  value=st.session_state.reg_data.get("last_name", ""))
            c3, c4 = st.columns(2)
            dob    = c3.date_input("Date of Birth")
            gender = c4.selectbox("Gender", ["", "Male", "Female", "Other"],
                                  index=["", "Male", "Female", "Other"].index(
                                      st.session_state.reg_data.get("gender", "")))
            c5, c6 = st.columns(2)
            marital_status = c5.selectbox("Marital Status",
                                          ["", "Single", "Married", "Widowed", "Divorced"])
            occupation = c6.text_input("Occupation", value=st.session_state.reg_data.get("occupation", ""))

            submitted = st.form_submit_button("Next →")
            if submitted:
                if not first_name.strip() or not last_name.strip():
                    st.error("First name and last name are required.")
                else:
                    st.session_state.reg_data.update({
                        "first_name": first_name.strip(),
                        "last_name": last_name.strip(),
                        "date_of_birth": str(dob),
                        "gender": gender,
                        "marital_status": marital_status,
                        "occupation": occupation.strip(),
                    })
                    st.session_state.reg_step = 2
                    st.rerun()

    # ── STEP 2: Contact & Address ────────────────────────────────
    elif step == 2:
        st.markdown("#### 📞 Contact & Address")
        with st.form("step2_form"):
            c1, c2 = st.columns(2)
            phone = c1.text_input("Phone Number *", value=st.session_state.reg_data.get("phone", ""))
            email = c2.text_input("Email Address",  value=st.session_state.reg_data.get("email", ""))
            address = st.text_area("Home Address",  value=st.session_state.reg_data.get("address", ""))
            c3, c4 = st.columns(2)
            city = c3.text_input("City", value=st.session_state.reg_data.get("city", ""))
            c5, c6 = st.columns(2)
            emergency_contact = c5.text_input("Emergency Contact Name",
                                               value=st.session_state.reg_data.get("emergency_contact", ""))
            emergency_phone = c6.text_input("Emergency Contact Phone",
                                             value=st.session_state.reg_data.get("emergency_phone", ""))

            bc1, bc2 = st.columns(2)
            back = bc1.form_submit_button("← Back")
            nxt  = bc2.form_submit_button("Next →")

            if back:
                st.session_state.reg_step = 1
                st.rerun()
            if nxt:
                if not phone.strip():
                    st.error("Phone number is required.")
                else:
                    st.session_state.reg_data.update({
                        "phone": phone.strip(),
                        "email": email.strip() or None,
                        "address": address.strip(),
                        "city": city.strip(),
                        "emergency_contact": emergency_contact.strip(),
                        "emergency_phone": emergency_phone.strip(),
                    })
                    st.session_state.reg_step = 3
                    st.rerun()

    # ── STEP 3: Church Information ──────────────────────────────
    elif step == 3:
        st.markdown("#### ⛪ Church Information")
        with st.form("step3_form"):
            campus_names = [c["name"] for c in campuses]
            campus_name_sel = st.selectbox("Campus *", campus_names)

            life_group_leader = st.text_input("Life Group Leader Name",
                                               value=st.session_state.reg_data.get("life_group_leader", ""))
            rfid_card_id = st.text_input("RFID Card ID (if issued)",
                                          value=st.session_state.reg_data.get("rfid_card_id", ""),
                                          placeholder="Leave blank if not yet issued")
            notes = st.text_area("Additional Notes", value=st.session_state.reg_data.get("notes", ""))

            bc1, bc2 = st.columns(2)
            back = bc1.form_submit_button("← Back")
            nxt  = bc2.form_submit_button("Next →")

            if back:
                st.session_state.reg_step = 2
                st.rerun()
            if nxt:
                st.session_state.reg_data.update({
                    "campus_id": campus_map[campus_name_sel],
                    "life_group_leader": life_group_leader.strip(),
                    "rfid_card_id": rfid_card_id.strip() or None,
                    "notes": notes.strip(),
                    "status": "Pending",
                    "registration_step": 3,
                    "registered_by": user["id"],
                })
                st.session_state.reg_step = 4
                st.rerun()

    # ── STEP 4: Review & Submit ──────────────────────────────────
    elif step == 4:
        st.markdown("#### ✅ Review & Submit")
        d = st.session_state.reg_data

        st.markdown(f"""
        | Field | Value |
        |-------|-------|
        | **Name** | {d.get('first_name','')} {d.get('last_name','')} |
        | **DOB** | {d.get('date_of_birth','')} |
        | **Gender** | {d.get('gender','')} |
        | **Marital Status** | {d.get('marital_status','')} |
        | **Phone** | {d.get('phone','')} |
        | **Email** | {d.get('email','—')} |
        | **Address** | {d.get('address','—')}, {d.get('city','—')} |
        | **Campus** | {campus_id_to_name.get(d.get('campus_id'),'—')} |
        | **Life Group Leader** | {d.get('life_group_leader','—')} |
        | **RFID Card** | {d.get('rfid_card_id','Not issued')} |
        | **Occupation** | {d.get('occupation','—')} |
        """)

        bc1, bc2 = st.columns(2)
        if bc1.button("← Back to Edit"):
            st.session_state.reg_step = 3
            st.rerun()

        if bc2.button("✅ Submit Registration", type="primary"):
            try:
                new_id = add_member(d)
                st.success(f"Member registered successfully! Member ID: **{new_id}**")
                st.info("The member is now **Pending** approval by a Pastor or Bishop.")
                st.session_state.reg_step = 1
                st.session_state.reg_data = {}
                st.balloons()
            except Exception as e:
                if "UNIQUE constraint" in str(e):
                    st.error("A member with this email or RFID card already exists.")
                else:
                    st.error(f"Error saving member: {e}")


# ═══════════════════════════════════════════════════════════════
# TAB 3: PENDING APPROVALS
# ═══════════════════════════════════════════════════════════════
with tab_pending:
    st.markdown("### ⏳ Pending Member Approvals")

    if not can_approve():
        st.warning("Only Pastors and Bishops can approve members.")
    else:
        pending = get_all_members(
            campus_id=None if has_role("Bishop") else current_campus_id(),
            status="Pending"
        )
        verified = get_all_members(
            campus_id=None if has_role("Bishop") else current_campus_id(),
            status="Verified"
        )
        all_pending = pending + verified

        if not all_pending:
            st.success("No pending approvals. All members are processed.")
        else:
            st.caption(f"{len(all_pending)} member(s) awaiting approval")
            for m in all_pending:
                status_color = "#e65100" if m["status"] == "Pending" else "#1565c0"
                st.markdown(f"""
                <div style='background:#f8f9ff;border:1px solid #c5cae9;border-left:5px solid {status_color};
                            border-radius:10px;padding:1rem 1.2rem;margin-bottom:0.5rem'>
                    <b style='font-size:1.05rem'>👤 {m['first_name']} {m['last_name']}</b>
                    &nbsp;<span style='background:{status_color};color:white;padding:2px 10px;
                    border-radius:12px;font-size:0.8rem'>{m['status']}</span>
                    &nbsp;<span style='color:#555;font-size:0.85rem'>📍 {m['campus_name'] or '—'}</span>
                </div>
                """, unsafe_allow_html=True)

                pc1, pc2, pc3 = st.columns(3)
                with pc1:
                    st.markdown(f"**Phone:** {m['phone'] or '—'}")
                    st.markdown(f"**Email:** {m['email'] or '—'}")
                    st.markdown(f"**Gender:** {m['gender'] or '—'}")
                    st.markdown(f"**Date of Birth:** {m['date_of_birth'] or '—'}")
                with pc2:
                    st.markdown(f"**Address:** {m['address'] or '—'}, {m['city'] or '—'}")
                    st.markdown(f"**Marital Status:** {m['marital_status'] or '—'}")
                    st.markdown(f"**Occupation:** {m['occupation'] or '—'}")
                    st.markdown(f"**Life Group Leader:** {m['life_group_leader'] or '—'}")
                with pc3:
                    st.markdown(f"**RFID Card:** {m['rfid_card_id'] or 'Not Issued'}")
                    st.markdown(f"**Emergency Contact:** {m['emergency_contact'] or '—'}")
                    st.markdown(f"**Emergency Phone:** {m['emergency_phone'] or '—'}")
                    st.markdown(f"**Registered:** {(m['created_at'] or '')[:10]}")
                    if m.get("notes"):
                        st.markdown(f"**Notes:** {m['notes']}")

                ac1, ac2, ac3 = st.columns(3)
                if ac1.button("✅ Approve", key=f"approve_{m['id']}"):
                    approve_member(m["id"], user["id"])
                    st.success(f"{m['first_name']} {m['last_name']} approved!")
                    st.rerun()
                if ac2.button("🔍 Mark Verified", key=f"verify_{m['id']}"):
                    update_member(m["id"], {"status": "Verified"})
                    st.info("Marked as Verified. Awaiting final approval.")
                    st.rerun()
                if ac3.button("❌ Reject", key=f"reject_{m['id']}"):
                    reject_member(m["id"])
                    st.warning(f"{m['first_name']} {m['last_name']} rejected.")
                    st.rerun()
                st.markdown("---")
