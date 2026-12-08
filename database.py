import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cloudsentry.db")

def get_db_connection():
    """Returns a connection to the SQLite database with dictionary cursor row factory."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Initializes all database tables with proper constraints and relationships."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # 1. users table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('ADMINISTRATOR', 'CLOUD MANAGER', 'DEVELOPER')),
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # 2. virtual_machines table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS virtual_machines (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            os TEXT NOT NULL,
            allocated_cpu INTEGER NOT NULL,
            allocated_ram REAL NOT NULL,
            allocated_storage REAL NOT NULL,
            hourly_cost REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active' CHECK(status IN ('Active', 'Stopped', 'Under Review')),
            assigned_to INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (assigned_to) REFERENCES users(id) ON DELETE SET NULL
        );
    """)

    # 3. vm_metrics table (historical utilization)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS vm_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vm_id TEXT NOT NULL,
            timestamp TIMESTAMP NOT NULL,
            cpu_usage REAL NOT NULL,
            memory_usage REAL NOT NULL,
            FOREIGN KEY (vm_id) REFERENCES virtual_machines(id) ON DELETE CASCADE
        );
    """)

    # Index for fast metrics lookup and ordering
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_metrics_vm_time ON vm_metrics(vm_id, timestamp);
    """)

    # 4. recommendations table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS recommendations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vm_id TEXT NOT NULL,
            issue TEXT NOT NULL,
            recommended_action TEXT NOT NULL,
            expected_improvement TEXT NOT NULL,
            estimated_monthly_savings REAL NOT NULL,
            priority TEXT NOT NULL CHECK(priority IN ('Low', 'Medium', 'High', 'Critical')),
            status TEXT NOT NULL DEFAULT 'Pending' CHECK(status IN ('Pending', 'Reviewed', 'Applied')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (vm_id) REFERENCES virtual_machines(id) ON DELETE CASCADE
        );
    """)

    # 5. alerts table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            vm_id TEXT,
            alert_type TEXT NOT NULL,
            severity TEXT NOT NULL CHECK(severity IN ('INFO', 'WARNING', 'CRITICAL')),
            message TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_resolved INTEGER NOT NULL DEFAULT 0,
            FOREIGN KEY (vm_id) REFERENCES virtual_machines(id) ON DELETE CASCADE
        );
    """)

    # 6. activity_logs table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        );
    """)

    conn.commit()
    conn.close()

def log_activity(username: str, action: str, details: str = "", user_id: int = None):
    """Utility function to log user and system actions in the database."""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO activity_logs (user_id, username, action, details, timestamp) VALUES (?, ?, ?, ?, ?)",
            (user_id, username, action, details, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print(f"Failed to log activity: {e}")
