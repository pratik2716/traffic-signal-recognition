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

    # Insert default admin if not exists (Username: admin, Password: admin)
    cursor.execute("SELECT id FROM admin_users WHERE username = ?", ("admin",))
    if cursor.fetchone() is None:
        default_pwd_hash = hash_password("admin")
        cursor.execute("""
            INSERT INTO admin_users (username, password_hash, role, created_at)
            VALUES (?, ?, ?, ?)
        """, ("admin", default_pwd_hash, "superadmin", datetime.now().isoformat()))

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

    # Seed default gallery items if empty
    cursor.execute("SELECT COUNT(*) AS cnt FROM gallery_items")
    if cursor.fetchone()["cnt"] == 0:
        samples_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "samples")
        if os.path.exists(samples_dir):
            from ml_pipeline.dataset_generator import CLASSES
            for fname in sorted(os.listdir(samples_dir)):
                if fname.lower().endswith(('.jpg', '.png')) and not fname.endswith('_real.jpg'):
                    key = fname.replace('.jpg', '').replace('.png', '')
                    meta = CLASSES.get(key, {})
                    cursor.execute("""
                        INSERT OR IGNORE INTO gallery_items (
                            filename, class_key, display_name, hindi_name, category,
                            action, meaning, penalty, irc_code, mva_section, shape, color, is_active, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                    """, (
                        fname,
                        key,
                        meta.get("display_name", key.replace('_', ' ')),
                        meta.get("hindi_name", ""),
                        meta.get("category", "mandatory"),
                        meta.get("action", "PROCEED WITH CAUTION"),
                        meta.get("meaning", "Indian traffic regulatory notification."),
                        meta.get("penalty", "Standard MVA Fine"),
                        meta.get("irc_code", "IRC:67"),
                        meta.get("mva_section", "Sec 119 MVA"),
                        meta.get("shape", "Standard Indian Sign"),
                        meta.get("color", meta.get("color", "#3b82f6")),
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
    Adds a new Indian traffic sign to the public gallery.
    """
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO gallery_items (
            filename, class_key, display_name, hindi_name, category,
            action, meaning, penalty, irc_code, mva_section, shape, color, is_active, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
    """, (
        filename, class_key, display_name, hindi_name, category,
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
