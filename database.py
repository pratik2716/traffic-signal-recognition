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

    # Insert default admin if not exists (Username: admin, Password: admin)
    cursor.execute("SELECT id FROM admin_users WHERE username = ?", ("admin",))
    if cursor.fetchone() is None:
        default_pwd_hash = hash_password("admin")
        cursor.execute("""
            INSERT INTO admin_users (username, password_hash, role, created_at)
            VALUES (?, ?, ?, ?)
        """, ("admin", default_pwd_hash, "superadmin", datetime.now().isoformat()))

    # Insert default main junction if not exists
    cursor.execute("SELECT junction_id FROM signal_junctions WHERE junction_id = ?", ("JN-MAIN",))
    if cursor.fetchone() is None:
        cursor.execute("""
            INSERT INTO signal_junctions (
                junction_id, junction_name, north_south_state, east_west_state,
                pedestrian_state, timer_remaining, green_duration, mode, emergency_mode, last_updated
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "JN-MAIN",
            "Connaught Place Central Hub (Intersection A1)",
            "GREEN",
            "RED",
            "DONOTWALK",
            25,
            30,
            "AUTO",
            0,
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


# Auto-initialize database schema when imported
init_db()
