# ⛪ Church CRM — Membership & Attendance System

A beginner-friendly Python/Streamlit application for managing church membership registrations and attendance tracking.

## Features

| Module | What it does |
|--------|-------------|
| **Dashboard** | Real-time metrics: total members, today's attendance, missing members, new seekers |
| **Member Registration** | 4-step wizard to register new members; approval workflow for Pastors/Bishops |
| **Attendance** | RFID card check-in (simulated), manual check-in, bulk RFID, visitor/seeker log |
| **Events** | Create and manage church events (Sunday Service, Prayer Meeting, Youth Service, etc.) |
| **Reports** | Attendance & member reports with Excel and CSV download |
| **Admin** | User management, campus management, password change |

## Tech Stack

- **Python 3.9+**
- **Streamlit** — UI framework
- **SQLite** — local database (no server needed)
- **Pandas** — data tables and export
- **Plotly** — charts and graphs
- **openpyxl** — Excel export

## Setup & Run

### 1. Install Python dependencies

```bash
cd streamlit_app
pip install -r requirements.txt
```

### 2. Run the app

```bash
streamlit run app.py
```

The app opens automatically at `http://localhost:8501`

### 3. Log in with demo credentials

| Role | Username | Password |
|------|----------|----------|
| Bishop | `bishop` | `admin123` |
| Pastor | `pastor1` | `pastor123` |
| Staff  | `staff1`  | `staff123` |

## File Structure

```
streamlit_app/
├── app.py                  # Main entry point (login page)
├── auth.py                 # Authentication & role helpers
├── database.py             # SQLite schema + all database operations
├── requirements.txt        # Python dependencies
├── church_crm.db           # SQLite database (auto-created on first run)
└── pages/
    ├── 1_Dashboard.py      # Real-time metrics & charts
    ├── 2_Member_Registration.py  # 4-step registration wizard
    ├── 3_Attendance.py     # RFID + manual attendance
    ├── 4_Events.py         # Event management
    ├── 5_Reports.py        # Reports + Excel/CSV export
    └── 6_Admin.py          # User & campus management
```

## Roles & Permissions

| Action | Bishop | Pastor | Staff | Life Group Leader |
|--------|--------|--------|-------|------------------|
| View Dashboard | ✅ | ✅ | ✅ | ✅ |
| Register Members | ✅ | ✅ | ✅ | ✅ |
| Approve Members | ✅ | ✅ | ❌ | ❌ |
| Create Events | ✅ | ✅ | ✅ | ❌ |
| Mark Attendance | ✅ | ✅ | ✅ | ✅ |
| View Reports | ✅ | ✅ | ✅ | ✅ |
| Manage Users | ✅ | ❌ | ❌ | ❌ |
| Manage Campuses | ✅ | ❌ | ❌ | ❌ |

## How to Use

### Register a Member
1. Go to **Members** → **Register New Member**
2. Fill in 4 steps: Personal Info → Contact → Church Info → Review
3. Submit — member is now **Pending**
4. A Pastor or Bishop goes to **Pending Approvals** to approve

### Track Attendance
1. Go to **Events** → create today's service
2. Go to **Attendance** → select the event
3. Use **RFID Check-In** (enter card ID) or **Manual Check-In** (select from list)
4. Visitors can be logged under **Visitors / Seekers**

### Generate Reports
1. Go to **Reports** → select event or date range
2. Click **Download Excel** or **Download CSV**
3. For PDF: use browser Print → Save as PDF

## Notes for Freshers

- The database (`church_crm.db`) is automatically created when you first run the app
- No external server or database installation needed — SQLite is built into Python
- All data is stored locally in the `streamlit_app/` folder
- To reset the database, simply delete `church_crm.db` and restart the app
