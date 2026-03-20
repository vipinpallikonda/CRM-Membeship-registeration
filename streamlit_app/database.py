"""
database.py — SQLite database setup and all CRUD operations
for the Church CRM Membership & Attendance System
"""

import sqlite3
import hashlib
import os
from datetime import datetime, date

DB_PATH = os.path.join(os.path.dirname(__file__), "church_crm.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # allows dict-like access
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


# ─────────────────────────────────────────────
# SCHEMA SETUP
# ─────────────────────────────────────────────

def init_db():
    conn = get_connection()
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS campuses (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            name      TEXT    NOT NULL UNIQUE,
            location  TEXT,
            created_at TEXT   DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            username      TEXT    NOT NULL UNIQUE,
            password_hash TEXT    NOT NULL,
            full_name     TEXT    NOT NULL,
            role          TEXT    NOT NULL CHECK(role IN ('Bishop','Pastor','Staff','Life Group Leader')),
            campus_id     INTEGER REFERENCES campuses(id),
            is_active     INTEGER DEFAULT 1,
            created_at    TEXT    DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS members (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name        TEXT NOT NULL,
            last_name         TEXT NOT NULL,
            email             TEXT UNIQUE,
            phone             TEXT,
            date_of_birth     TEXT,
            gender            TEXT,
            address           TEXT,
            city              TEXT,
            campus_id         INTEGER REFERENCES campuses(id),
            life_group_leader TEXT,
            occupation        TEXT,
            marital_status    TEXT,
            emergency_contact TEXT,
            emergency_phone   TEXT,
            rfid_card_id      TEXT UNIQUE,
            status            TEXT DEFAULT 'Pending' CHECK(status IN ('Pending','Verified','Approved','Rejected')),
            registration_step INTEGER DEFAULT 1,
            photo_path        TEXT,
            registered_by     INTEGER REFERENCES users(id),
            approved_by       INTEGER REFERENCES users(id),
            notes             TEXT,
            created_at        TEXT DEFAULT (datetime('now')),
            approved_at       TEXT
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS events (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            event_type  TEXT NOT NULL CHECK(event_type IN ('Sunday Service','Midweek Service','Prayer Meeting','Youth Service','Special Event','Life Group')),
            event_date  TEXT NOT NULL,
            event_time  TEXT,
            campus_id   INTEGER REFERENCES campuses(id),
            description TEXT,
            created_by  INTEGER REFERENCES users(id),
            created_at  TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id     INTEGER REFERENCES members(id),
            event_id      INTEGER REFERENCES events(id),
            check_in_time TEXT DEFAULT (datetime('now')),
            method        TEXT DEFAULT 'Manual' CHECK(method IN ('RFID','Facial','Manual')),
            campus_id     INTEGER REFERENCES campuses(id),
            recorded_by   INTEGER REFERENCES users(id),
            UNIQUE(member_id, event_id)
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS testimonials (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            member_id  INTEGER REFERENCES members(id),
            content    TEXT NOT NULL,
            added_by   INTEGER REFERENCES users(id),
            created_at TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS visitors (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name  TEXT NOT NULL,
            phone      TEXT,
            email      TEXT,
            event_id   INTEGER REFERENCES events(id),
            campus_id  INTEGER REFERENCES campuses(id),
            is_seeker  INTEGER DEFAULT 0,
            notes      TEXT,
            visited_at TEXT DEFAULT (datetime('now'))
        )
    """)

    conn.commit()
    conn.close()
    _seed_defaults()


def _seed_defaults():
    """Insert default campuses and admin user if not present."""
    conn = get_connection()
    c = conn.cursor()

    default_campuses = [
        ("Main Campus", "Downtown"),
        ("North Campus", "North District"),
        ("South Campus", "South District"),
        ("East Campus", "East District"),
    ]
    for name, loc in default_campuses:
        c.execute("INSERT OR IGNORE INTO campuses (name, location) VALUES (?,?)", (name, loc))

    # Default admin: bishop / password: admin123
    pw_hash = hash_password("admin123")
    c.execute("""
        INSERT OR IGNORE INTO users (username, password_hash, full_name, role, campus_id)
        VALUES ('bishop', ?, 'Bishop Admin', 'Bishop', 1)
    """, (pw_hash,))

    # Demo pastor
    pw_hash2 = hash_password("pastor123")
    c.execute("""
        INSERT OR IGNORE INTO users (username, password_hash, full_name, role, campus_id)
        VALUES ('pastor1', ?, 'Pastor John', 'Pastor', 1)
    """, (pw_hash2,))

    # Demo staff
    pw_hash3 = hash_password("staff123")
    c.execute("""
        INSERT OR IGNORE INTO users (username, password_hash, full_name, role, campus_id)
        VALUES ('staff1', ?, 'Jane Staff', 'Staff', 1)
    """, (pw_hash3,))

    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# AUTH
# ─────────────────────────────────────────────

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def authenticate_user(username: str, password: str):
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        SELECT u.*, ca.name as campus_name
        FROM users u
        LEFT JOIN campuses ca ON u.campus_id = ca.id
        WHERE u.username = ? AND u.password_hash = ? AND u.is_active = 1
    """, (username, hash_password(password)))
    row = c.fetchone()
    conn.close()
    return dict(row) if row else None


# ─────────────────────────────────────────────
# CAMPUSES
# ─────────────────────────────────────────────

def get_all_campuses():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM campuses ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_campus(name, location):
    conn = get_connection()
    conn.execute("INSERT INTO campuses (name, location) VALUES (?,?)", (name, location))
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# MEMBERS
# ─────────────────────────────────────────────

def add_member(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO members (
            first_name, last_name, email, phone, date_of_birth, gender,
            address, city, campus_id, life_group_leader, occupation,
            marital_status, emergency_contact, emergency_phone,
            rfid_card_id, status, registration_step, registered_by, notes
        ) VALUES (
            :first_name, :last_name, :email, :phone, :date_of_birth, :gender,
            :address, :city, :campus_id, :life_group_leader, :occupation,
            :marital_status, :emergency_contact, :emergency_phone,
            :rfid_card_id, :status, :registration_step, :registered_by, :notes
        )
    """, data)
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def update_member(member_id: int, data: dict):
    conn = get_connection()
    fields = ", ".join(f"{k} = :{k}" for k in data if k != "id")
    data["member_id"] = member_id
    conn.execute(f"UPDATE members SET {fields} WHERE id = :member_id", data)
    conn.commit()
    conn.close()


def get_member_by_id(member_id: int):
    conn = get_connection()
    row = conn.execute("""
        SELECT m.*, c.name as campus_name
        FROM members m
        LEFT JOIN campuses c ON m.campus_id = c.id
        WHERE m.id = ?
    """, (member_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_member_by_rfid(rfid: str):
    conn = get_connection()
    row = conn.execute("SELECT * FROM members WHERE rfid_card_id = ?", (rfid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_all_members(campus_id=None, status=None):
    conn = get_connection()
    query = """
        SELECT m.*, c.name as campus_name
        FROM members m
        LEFT JOIN campuses c ON m.campus_id = c.id
        WHERE 1=1
    """
    params = []
    if campus_id:
        query += " AND m.campus_id = ?"
        params.append(campus_id)
    if status:
        query += " AND m.status = ?"
        params.append(status)
    query += " ORDER BY m.created_at DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def approve_member(member_id: int, approved_by: int):
    conn = get_connection()
    conn.execute("""
        UPDATE members
        SET status = 'Approved', approved_by = ?, approved_at = datetime('now')
        WHERE id = ?
    """, (approved_by, member_id))
    conn.commit()
    conn.close()


def reject_member(member_id: int):
    conn = get_connection()
    conn.execute("UPDATE members SET status = 'Rejected' WHERE id = ?", (member_id,))
    conn.commit()
    conn.close()


def count_members(campus_id=None):
    conn = get_connection()
    q = "SELECT COUNT(*) FROM members WHERE status = 'Approved'"
    params = []
    if campus_id:
        q += " AND campus_id = ?"
        params.append(campus_id)
    count = conn.execute(q, params).fetchone()[0]
    conn.close()
    return count


# ─────────────────────────────────────────────
# EVENTS
# ─────────────────────────────────────────────

def add_event(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO events (name, event_type, event_date, event_time, campus_id, description, created_by)
        VALUES (:name, :event_type, :event_date, :event_time, :campus_id, :description, :created_by)
    """, data)
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_all_events(campus_id=None):
    conn = get_connection()
    query = """
        SELECT e.*, c.name as campus_name, u.full_name as created_by_name
        FROM events e
        LEFT JOIN campuses c ON e.campus_id = c.id
        LEFT JOIN users u ON e.created_by = u.id
        WHERE 1=1
    """
    params = []
    if campus_id:
        query += " AND e.campus_id = ?"
        params.append(campus_id)
    query += " ORDER BY e.event_date DESC, e.event_time DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_event_by_id(event_id: int):
    conn = get_connection()
    row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_todays_events(campus_id=None):
    today = date.today().isoformat()
    conn = get_connection()
    query = "SELECT * FROM events WHERE event_date = ?"
    params = [today]
    if campus_id:
        query += " AND campus_id = ?"
        params.append(campus_id)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# ATTENDANCE
# ─────────────────────────────────────────────

def mark_attendance(member_id: int, event_id: int, method: str, campus_id: int, recorded_by: int) -> bool:
    """Returns True if new record inserted, False if duplicate."""
    conn = get_connection()
    try:
        conn.execute("""
            INSERT INTO attendance (member_id, event_id, method, campus_id, recorded_by)
            VALUES (?, ?, ?, ?, ?)
        """, (member_id, event_id, method, campus_id, recorded_by))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # duplicate
    finally:
        conn.close()


def get_attendance_for_event(event_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT a.*, m.first_name, m.last_name, m.rfid_card_id, c.name as campus_name
        FROM attendance a
        JOIN members m ON a.member_id = m.id
        LEFT JOIN campuses c ON a.campus_id = c.id
        WHERE a.event_id = ?
        ORDER BY a.check_in_time DESC
    """, (event_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_absent_members(event_id: int, campus_id=None):
    """Members who did NOT attend a specific event."""
    conn = get_connection()
    query = """
        SELECT m.id, m.first_name, m.last_name, m.phone, m.rfid_card_id, c.name as campus_name
        FROM members m
        LEFT JOIN campuses c ON m.campus_id = c.id
        WHERE m.status = 'Approved'
          AND m.id NOT IN (SELECT member_id FROM attendance WHERE event_id = ?)
    """
    params = [event_id]
    if campus_id:
        query += " AND m.campus_id = ?"
        params.append(campus_id)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_attendance_count(event_id: int):
    conn = get_connection()
    count = conn.execute(
        "SELECT COUNT(*) FROM attendance WHERE event_id = ?", (event_id,)
    ).fetchone()[0]
    conn.close()
    return count


def get_attendance_history(member_id: int):
    conn = get_connection()
    rows = conn.execute("""
        SELECT a.*, e.name as event_name, e.event_date, e.event_type
        FROM attendance a
        JOIN events e ON a.event_id = e.id
        WHERE a.member_id = ?
        ORDER BY a.check_in_time DESC
    """, (member_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_recent_attendance_summary(campus_id=None, limit=10):
    conn = get_connection()
    query = """
        SELECT e.name, e.event_date, e.event_type,
               COUNT(a.id) as attended,
               c.name as campus_name
        FROM events e
        LEFT JOIN attendance a ON e.id = a.event_id
        LEFT JOIN campuses c ON e.campus_id = c.id
        WHERE 1=1
    """
    params = []
    if campus_id:
        query += " AND e.campus_id = ?"
        params.append(campus_id)
    query += " GROUP BY e.id ORDER BY e.event_date DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# VISITORS / SEEKERS
# ─────────────────────────────────────────────

def add_visitor(data: dict) -> int:
    conn = get_connection()
    c = conn.cursor()
    c.execute("""
        INSERT INTO visitors (full_name, phone, email, event_id, campus_id, is_seeker, notes)
        VALUES (:full_name, :phone, :email, :event_id, :campus_id, :is_seeker, :notes)
    """, data)
    new_id = c.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_visitors_for_event(event_id: int):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM visitors WHERE event_id = ? ORDER BY visited_at DESC", (event_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def count_new_seekers(event_id: int):
    conn = get_connection()
    count = conn.execute(
        "SELECT COUNT(*) FROM visitors WHERE event_id = ? AND is_seeker = 1", (event_id,)
    ).fetchone()[0]
    conn.close()
    return count


# ─────────────────────────────────────────────
# TESTIMONIALS
# ─────────────────────────────────────────────

def add_testimonial(member_id: int, content: str, added_by: int):
    conn = get_connection()
    conn.execute(
        "INSERT INTO testimonials (member_id, content, added_by) VALUES (?,?,?)",
        (member_id, content, added_by)
    )
    conn.commit()
    conn.close()


def get_testimonials(campus_id=None, limit=20):
    conn = get_connection()
    query = """
        SELECT t.*, m.first_name, m.last_name, u.full_name as added_by_name
        FROM testimonials t
        JOIN members m ON t.member_id = m.id
        LEFT JOIN users u ON t.added_by = u.id
        WHERE 1=1
    """
    params = []
    if campus_id:
        query += " AND m.campus_id = ?"
        params.append(campus_id)
    query += " ORDER BY t.created_at DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────
# USERS (Admin)
# ─────────────────────────────────────────────

def get_all_users():
    conn = get_connection()
    rows = conn.execute("""
        SELECT u.*, c.name as campus_name
        FROM users u
        LEFT JOIN campuses c ON u.campus_id = c.id
        ORDER BY u.role, u.full_name
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_user(data: dict):
    data["password_hash"] = hash_password(data.pop("password"))
    conn = get_connection()
    conn.execute("""
        INSERT INTO users (username, password_hash, full_name, role, campus_id)
        VALUES (:username, :password_hash, :full_name, :role, :campus_id)
    """, data)
    conn.commit()
    conn.close()


def toggle_user_active(user_id: int, active: bool):
    conn = get_connection()
    conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if active else 0, user_id))
    conn.commit()
    conn.close()


def change_password(user_id: int, new_password: str):
    conn = get_connection()
    conn.execute(
        "UPDATE users SET password_hash = ? WHERE id = ?",
        (hash_password(new_password), user_id)
    )
    conn.commit()
    conn.close()


# ─────────────────────────────────────────────
# DASHBOARD STATS
# ─────────────────────────────────────────────

def get_dashboard_stats(campus_id=None):
    conn = get_connection()
    params_campus = [campus_id] if campus_id else []
    campus_filter = " AND campus_id = ?" if campus_id else ""

    total_members = conn.execute(
        f"SELECT COUNT(*) FROM members WHERE status='Approved'{campus_filter}", params_campus
    ).fetchone()[0]

    pending_approvals = conn.execute(
        f"SELECT COUNT(*) FROM members WHERE status='Pending'{campus_filter}", params_campus
    ).fetchone()[0]

    today = date.today().isoformat()
    today_events = conn.execute(
        f"SELECT id FROM events WHERE event_date=?{' AND campus_id=?' if campus_id else ''}",
        [today] + params_campus
    ).fetchall()
    today_event_ids = [r[0] for r in today_events]

    today_attendance = 0
    missing_members = 0
    new_seekers = 0
    if today_event_ids:
        placeholders = ",".join("?" * len(today_event_ids))
        today_attendance = conn.execute(
            f"SELECT COUNT(DISTINCT member_id) FROM attendance WHERE event_id IN ({placeholders})",
            today_event_ids
        ).fetchone()[0]
        new_seekers = conn.execute(
            f"SELECT COUNT(*) FROM visitors WHERE is_seeker=1 AND event_id IN ({placeholders})",
            today_event_ids
        ).fetchone()[0]
        if today_event_ids:
            missing_members = total_members - today_attendance

    conn.close()
    return {
        "total_members": total_members,
        "pending_approvals": pending_approvals,
        "today_attendance": today_attendance,
        "missing_members": max(missing_members, 0),
        "new_seekers": new_seekers,
        "today_events": len(today_event_ids),
    }


# Initialize on import
init_db()
