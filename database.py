"""
Database & State Management Layer for Traffic Signal Recognition.
Uses SQLite for zero-configuration, robust persistence.
Handles:
1. Prediction logs & system inference metrics
2. Live traffic signal junction states & admin overrides
3. Admin authentication & credential verification
"""

import sqlite3
import hashlib
import os
import json
from datetime import datetime

DB_PATH = "traffic_system.db"


def hash_password(password, salt="traffic_ml_2026"):
    """
    Computes secure salted SHA-256 hash for admin authentication.
    """
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def get_db_connection():
    """
    Creates and configures a thread-safe connection to the SQLite database.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Initializes database tables if they do not exist, and inserts default admin & junction.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. Prediction Logs Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS prediction_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            client_ip TEXT,
            source TEXT NOT NULL,
            image_name TEXT,
            predicted_class TEXT NOT NULL,
            confidence REAL NOT NULL,
            model_used TEXT NOT NULL,
            latency_ms REAL NOT NULL,
            action_recommended TEXT
        )
    """)

    # 2. Traffic Signal Junction State Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS signal_junctions (
            junction_id TEXT PRIMARY KEY,
            junction_name TEXT NOT NULL,
            north_south_state TEXT NOT NULL,
            east_west_state TEXT NOT NULL,
            pedestrian_state TEXT NOT NULL,
            timer_remaining INTEGER NOT NULL,
            green_duration INTEGER NOT NULL,
            mode TEXT NOT NULL,
            emergency_mode INTEGER NOT NULL,
            last_updated TEXT NOT NULL
        )
    """)

    # 3. Admin Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS admin_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # 4. Indian Road Signs Gallery Management Table (Admin Controlled)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gallery_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE NOT NULL,
            class_key TEXT NOT NULL,
            display_name TEXT NOT NULL,
            marathi_name TEXT,
            hindi_name TEXT,
            category TEXT NOT NULL,
            action TEXT NOT NULL,
            meaning TEXT,
            penalty TEXT,
            irc_code TEXT,
            mva_section TEXT,
            shape TEXT,
            color TEXT,
            is_active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL
        )
    """)

    # Ensure marathi_name column exists if upgraded from older schema
    cursor.execute("PRAGMA table_info(gallery_items)")
    cols = [c[1] for c in cursor.fetchall()]
    if "marathi_name" not in cols:
        try:
            cursor.execute("ALTER TABLE gallery_items ADD COLUMN marathi_name TEXT")
        except sqlite3.OperationalError:
            pass

    # Insert default admin if not exists (Username: admin, Password: admin)
    cursor.execute("SELECT id FROM admin_users WHERE username = ?", ("admin",))
    if cursor.fetchone() is None:
        default_pwd_hash = hash_password("admin")
        cursor.execute("""
            INSERT INTO admin_users (username, password_hash, role, created_at)
            VALUES (?, ?, ?, ?)
        """, ("admin", default_pwd_hash, "superadmin", datetime.now().isoformat()))

    # Insert requested admin credentials (Username: srushti@123, Password: 12345)
    cursor.execute("SELECT id FROM admin_users WHERE username = ?", ("srushti@123",))
    if cursor.fetchone() is None:
        srushti_hash = hash_password("12345")
        cursor.execute("""
            INSERT INTO admin_users (username, password_hash, role, created_at)
            VALUES (?, ?, ?, ?)
        """, ("srushti@123", srushti_hash, "superadmin", datetime.now().isoformat()))

    # Insert multiple urban traffic junctions for junction-wise control
    default_junctions = [
        (
            "JN-MAIN",
            "Central Hub (Connaught Place / MG Road Crossing)",
            "GREEN", "RED", "DONOTWALK", 25, 30, "AUTO", 0
        ),
        (
            "JN-EXPRESS",
            "North Ring Expressway (Interchange Sector 9)",
            "RED", "GREEN", "DONOTWALK", 40, 45, "AUTO", 0
        ),
        (
            "JN-TECH",
            "Tech Park Corridor (Cyber Gateway Blvd)",
            "GREEN", "RED", "DONOTWALK", 18, 30, "AUTO", 0
        ),
        (
            "JN-HERITAGE",
            "Old City Crossing (Clock Tower Market Square)",
            "YELLOW", "RED", "WALK", 5, 20, "AUTO", 0
        )
    ]

    for j_id, j_name, ns, ew, ped, timer, dur, mode, emerg in default_junctions:
        cursor.execute("SELECT junction_id FROM signal_junctions WHERE junction_id = ?", (j_id,))
        if cursor.fetchone() is None:
            cursor.execute("""
                INSERT INTO signal_junctions (
                    junction_id, junction_name, north_south_state, east_west_state,
                    pedestrian_state, timer_remaining, green_duration, mode, emergency_mode, last_updated
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (j_id, j_name, ns, ew, ped, timer, dur, mode, emerg, datetime.now().isoformat()))

    # Seed full Indian traffic signs gallery (including Marathi translations) if empty or missing translations
    cursor.execute("SELECT COUNT(*) AS cnt FROM gallery_items")
    total_gallery = cursor.fetchone()["cnt"]
    cursor.execute("SELECT COUNT(*) AS cnt FROM gallery_items WHERE marathi_name IS NOT NULL AND marathi_name != ''")
    marathi_gallery = cursor.fetchone()["cnt"]
    if total_gallery == 0 or marathi_gallery == 0:
        from populate_database import seed_gallery_from_catalog
        seed_gallery_from_catalog(conn)
        samples_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "samples")
        if os.path.exists(samples_dir):
            from ml_pipeline.dataset_generator import CLASSES
            for fname in sorted(os.listdir(samples_dir)):
                if fname.lower().endswith(('.jpg', '.png')) and not fname.endswith('_real.jpg'):
                    key = fname.replace('.jpg', '').replace('.png', '')
                    meta = CLASSES.get(key, {})
                    cursor.execute("""
                        INSERT OR IGNORE INTO gallery_items (
                            filename, class_key, display_name, marathi_name, hindi_name, category,
                            action, meaning, penalty, irc_code, mva_section, shape, color, is_active, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """, (
                        fname,
                        key,
                        meta.get("display_name", key.replace('_', ' ')),
                        meta.get("marathi_name", ""),
                        meta.get("hindi_name", ""),
                        meta.get("category", "mandatory"),
                        meta.get("action", "PROCEED WITH CAUTION"),
                        meta.get("meaning", "Indian traffic regulatory notification."),
                        meta.get("penalty", "Standard MVA Fine"),
                        meta.get("irc_code", "IRC:67"),
                        meta.get("mva_section", "Sec 119 MVA"),
                        meta.get("shape", "Standard Indian Sign"),
                        meta.get("color", "#3b82f6"),
                        datetime.now().isoformat()
                    ))

    conn.commit()
    conn.close()


def verify_admin_login(username, password):
    """
    Verifies admin credentials against database.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    pwd_hash = hash_password(password)
    cursor.execute(
        "SELECT id, username, role FROM admin_users WHERE username = ? AND password_hash = ?",
        (username, pwd_hash)
    )
    user = cursor.fetchone()
    conn.close()
    if user:
        return dict(user)
    return None


def update_admin_credentials(current_username, current_password, new_username=None, new_password=None):
    """
    Validates current admin credentials and updates username, password, or both.
    """
    if not current_password:
        return False, "Current password is required to authorize changes.", current_username

    conn = get_db_connection()
    cursor = conn.cursor()
    curr_hash = hash_password(current_password)
    cursor.execute("SELECT id, username FROM admin_users WHERE username = ? AND password_hash = ?", (current_username, curr_hash))
    user = cursor.fetchone()
    if not user:
        conn.close()
        return False, "Current password does not match. Please enter your correct current password.", current_username

    updates = []
    params = []
    final_username = current_username
    changes_made = []

    # 1. Update username if provided and different
    if new_username and new_username.strip() and new_username.strip() != current_username:
        clean_new_user = new_username.strip()
        if len(clean_new_user) < 3:
            conn.close()
            return False, "New username must be at least 3 characters long.", current_username
        cursor.execute("SELECT id FROM admin_users WHERE username = ? AND id != ?", (clean_new_user, user["id"]))
        if cursor.fetchone():
            conn.close()
            return False, f"Username '{clean_new_user}' is already taken. Please choose another username.", current_username
        updates.append("username = ?")
        params.append(clean_new_user)
        final_username = clean_new_user
        changes_made.append("username")

    # 2. Update password if provided
    if new_password and new_password.strip():
        clean_new_pwd = new_password.strip()
        if len(clean_new_pwd) < 4:
            conn.close()
            return False, "New password must be at least 4 characters long.", current_username
        new_hash = hash_password(clean_new_pwd)
        updates.append("password_hash = ?")
        params.append(new_hash)
        changes_made.append("password")

    if not updates:
        conn.close()
        return False, "No changes provided. Please enter a new username or new password.", current_username

    params.append(user["id"])
    cursor.execute(f"UPDATE admin_users SET {', '.join(updates)} WHERE id = ?", params)
    conn.commit()
    conn.close()

    change_desc = " and ".join(changes_made)
    return True, f"Admin {change_desc} updated successfully.", final_username


def change_admin_password(username, current_password, new_password):
    """
    Validates current admin credentials and updates to new password.
    Maintained for direct backward compatibility.
    """
    res = update_admin_credentials(username, current_password, new_password=new_password)
    if res[0]:
        return True, res[1]
    return False, res[1]


def log_prediction(client_ip, source, image_name, predicted_class, confidence, model_used, latency_ms, action):
    """
    Logs an inference event to database.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO prediction_logs (
            timestamp, client_ip, source, image_name, predicted_class,
            confidence, model_used, latency_ms, action_recommended
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        client_ip,
        source,
        image_name,
        predicted_class,
        confidence,
        model_used,
        latency_ms,
        action
    ))
    conn.commit()
    log_id = cursor.lastrowid
    conn.close()
    return log_id


def get_all_prediction_logs(limit=100):
    """
    Fetches recent prediction logs for the Admin panel.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT * FROM prediction_logs
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_system_analytics():
    """
    Computes summary metrics for the Admin Dashboard.
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) AS total_inferences FROM prediction_logs")
    total_inferences = cursor.fetchone()["total_inferences"]

    cursor.execute("SELECT AVG(confidence) AS avg_confidence FROM prediction_logs")
    avg_conf_row = cursor.fetchone()["avg_confidence"]
    avg_conf = float(avg_conf_row) if avg_conf_row else 0.0

    cursor.execute("SELECT AVG(latency_ms) AS avg_latency FROM prediction_logs")
    avg_lat_row = cursor.fetchone()["avg_latency"]
    avg_latency = float(avg_lat_row) if avg_lat_row else 0.0

    cursor.execute("""
        SELECT predicted_class, COUNT(*) as count
        FROM prediction_logs
        GROUP BY predicted_class
        ORDER BY count DESC
        LIMIT 6
    """)
    top_classes = [dict(r) for r in cursor.fetchall()]

    conn.close()
    return {
        "total_inferences": total_inferences,
        "avg_confidence_pct": round(avg_conf * 100, 1),
        "avg_latency_ms": round(avg_latency, 1),
        "top_classes": top_classes
    }


def get_junction_state(junction_id="JN-MAIN"):
    """
    Retrieves current state of a traffic signal junction.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM signal_junctions WHERE junction_id = ?", (junction_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return dict(row)
    return None


def update_junction_state(
    junction_id="JN-MAIN",
    ns_state=None,
    ew_state=None,
    ped_state=None,
    timer=None,
    mode=None,
    emergency=None,
    green_duration=None
):
    """
    Updates the junction signal status (e.g., from Admin signal controller).
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    current = get_junction_state(junction_id)
    if not current:
        conn.close()
        return None

    new_ns = ns_state if ns_state is not None else current["north_south_state"]
    new_ew = ew_state if ew_state is not None else current["east_west_state"]
    new_ped = ped_state if ped_state is not None else current["pedestrian_state"]
    new_timer = timer if timer is not None else current["timer_remaining"]
    new_mode = mode if mode is not None else current["mode"]
    new_emergency = emergency if emergency is not None else current["emergency_mode"]
    new_dur = green_duration if green_duration is not None else current["green_duration"]

    cursor.execute("""
        UPDATE signal_junctions
        SET north_south_state = ?, east_west_state = ?, pedestrian_state = ?,
            timer_remaining = ?, green_duration = ?, mode = ?, emergency_mode = ?,
            last_updated = ?
        WHERE junction_id = ?
    """, (
        new_ns, new_ew, new_ped, new_timer, new_dur, new_mode, new_emergency,
        datetime.now().isoformat(), junction_id
    ))
    conn.commit()
    conn.close()
    return get_junction_state(junction_id)


def get_all_junctions():
    """
    Retrieves list of all managed traffic junctions in the city network.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM signal_junctions ORDER BY junction_id ASC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def emergency_all_red_all_junctions():
    """
    Triggers emergency all-red stop at all urban junctions simultaneously.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE signal_junctions
        SET north_south_state = 'RED', east_west_state = 'RED', pedestrian_state = 'DONOTWALK',
            timer_remaining = 60, mode = 'MANUAL', emergency_mode = 1,
            last_updated = ?
    """, (datetime.now().isoformat(),))
    conn.commit()
    conn.close()
    return get_all_junctions()


def restore_all_junctions_auto():
    """
    Restores all urban traffic junctions to coordinated automated cycling.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE signal_junctions
        SET mode = 'AUTO', emergency_mode = 0, last_updated = ?
    """, (datetime.now().isoformat(),))
    conn.commit()
    conn.close()
    return get_all_junctions()


def add_junction(junction_id, junction_name, green_duration=30, mode="AUTO"):
    """
    Creates and registers a new urban traffic junction in the control network.
    """
    clean_id = junction_id.strip().upper()
    if not clean_id.startswith("JN-"):
        clean_id = f"JN-{clean_id}"

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT junction_id FROM signal_junctions WHERE junction_id = ?", (clean_id,))
    if cursor.fetchone() is not None:
        conn.close()
        return None, f"Junction ID '{clean_id}' already exists."

    green_dur = max(10, min(180, int(green_duration)))
    initial_mode = "MANUAL" if mode == "MANUAL" else "AUTO"

    cursor.execute("""
        INSERT INTO signal_junctions (
            junction_id, junction_name, north_south_state, east_west_state,
            pedestrian_state, timer_remaining, green_duration, mode, emergency_mode, last_updated
        ) VALUES (?, ?, 'GREEN', 'RED', 'DONOTWALK', ?, ?, ?, 0, ?)
    """, (clean_id, junction_name.strip(), green_dur, green_dur, initial_mode, datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return get_junction_state(clean_id), None


def update_junction_info(junction_id, junction_name=None, green_duration=None, mode=None):
    """
    Updates configuration attributes (name, green cycle duration, mode) of an existing junction.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM signal_junctions WHERE junction_id = ?", (junction_id,))
    current = cursor.fetchone()
    if not current:
        conn.close()
        return None, f"Junction '{junction_id}' not found."

    new_name = junction_name.strip() if junction_name else current["junction_name"]
    new_dur = max(10, min(180, int(green_duration))) if green_duration is not None else current["green_duration"]
    new_mode = mode if mode in ["AUTO", "MANUAL"] else current["mode"]
    new_emerg = 0 if new_mode == "AUTO" else current["emergency_mode"]

    cursor.execute("""
        UPDATE signal_junctions
        SET junction_name = ?, green_duration = ?, mode = ?, emergency_mode = ?, last_updated = ?
        WHERE junction_id = ?
    """, (new_name, new_dur, new_mode, new_emerg, datetime.now().isoformat(), junction_id))
    conn.commit()
    conn.close()
    return get_junction_state(junction_id), None


def delete_junction(junction_id):
    """
    Removes a junction from the urban control network.
    Guarantees at least 1 junction remains active in the city network.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) AS total FROM signal_junctions")
    total = cursor.fetchone()["total"]
    if total <= 1:
        conn.close()
        return False, "Cannot delete junction. At least one urban junction must remain active in the system."

    cursor.execute("DELETE FROM signal_junctions WHERE junction_id = ?", (junction_id,))
    deleted = cursor.rowcount > 0
    conn.commit()
    conn.close()
    if deleted:
        return True, f"Junction '{junction_id}' deleted successfully."
    return False, f"Junction '{junction_id}' not found."


def step_simulation_tick():
    """
    Lightweight simulation stepper that advances the signal countdown
    and cycles phases for all AUTO-mode junctions.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM signal_junctions WHERE mode = 'AUTO' AND emergency_mode = 0")
    auto_juncs = cursor.fetchall()
    now_iso = datetime.now().isoformat()

    for row in auto_juncs:
        j_id = row["junction_id"]
        timer = row["timer_remaining"]
        dur = row["green_duration"]
        ns = row["north_south_state"]
        ew = row["east_west_state"]

        if timer > 1:
            cursor.execute("UPDATE signal_junctions SET timer_remaining = timer_remaining - 1, last_updated = ? WHERE junction_id = ?", (now_iso, j_id))
        else:
            if ns == "GREEN":
                new_ns, new_ew, new_ped, new_timer = "YELLOW", "RED", "DONOTWALK", 4
            elif ns == "YELLOW":
                new_ns, new_ew, new_ped, new_timer = "RED", "GREEN", "DONOTWALK", dur
            elif ew == "GREEN":
                new_ns, new_ew, new_ped, new_timer = "RED", "YELLOW", "DONOTWALK", 4
            elif ew == "YELLOW":
                new_ns, new_ew, new_ped, new_timer = "GREEN", "RED", "DONOTWALK", dur
            else:
                new_ns, new_ew, new_ped, new_timer = "GREEN", "RED", "DONOTWALK", dur

            cursor.execute("""
                UPDATE signal_junctions
                SET north_south_state = ?, east_west_state = ?, pedestrian_state = ?,
                    timer_remaining = ?, last_updated = ?
                WHERE junction_id = ?
            """, (new_ns, new_ew, new_ped, new_timer, now_iso, j_id))

    conn.commit()
    conn.close()


# -------------------------------------------------------------
# GALLERY MANAGEMENT (ADMIN ADD & REMOVE SIGNS)
# -------------------------------------------------------------

def get_all_gallery_items(only_active=True):
    """
    Retrieves all Indian traffic signs registered in the public gallery.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    if only_active:
        cursor.execute("SELECT * FROM gallery_items WHERE is_active = 1 ORDER BY id DESC")
    else:
        cursor.execute("SELECT * FROM gallery_items ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_gallery_item(
    filename,
    class_key,
    display_name,
    marathi_name="",
    hindi_name="",
    category="mandatory",
    action="PROCEED WITH CAUTION",
    meaning="Traffic regulatory sign.",
    penalty="Standard MVA Fine",
    irc_code="IRC:67",
    mva_section="Sec 119 MVA",
    shape="Standard Sign",
    color="#3b82f6"
):
    """
    Adds a new Indian traffic sign to the public gallery with Marathi translation.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO gallery_items (
            filename, class_key, display_name, marathi_name, hindi_name, category,
            action, meaning, penalty, irc_code, mva_section, shape, color, is_active, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
    """, (
        filename, class_key, display_name, marathi_name, hindi_name, category,
        action, meaning, penalty, irc_code, mva_section, shape, color,
        datetime.now().isoformat()
    ))
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()
    return new_id


def delete_gallery_item(item_id):
    """
    Removes a sign from the gallery by ID (or marks inactive).
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT filename FROM gallery_items WHERE id = ?", (item_id,))
    row = cursor.fetchone()
    filename = row["filename"] if row else None

    cursor.execute("DELETE FROM gallery_items WHERE id = ?", (item_id,))
    conn.commit()
    conn.close()
    return filename


# Auto-initialize database schema when imported
init_db()
