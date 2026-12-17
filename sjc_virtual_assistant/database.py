"""Database helpers: creates the SQLite file and the 9 tables, and runs queries."""
import os
import sqlite3
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "database", "sjc_virtual_assistant.db")

SCHEMA = """
CREATE TABLE IF NOT EXISTS departments (
    department_id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT NOT NULL UNIQUE,
    department_description TEXT, hod_name TEXT, contact_email TEXT,
    source_url TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS faculty (
    faculty_id INTEGER PRIMARY KEY AUTOINCREMENT,
    faculty_name TEXT NOT NULL,
    department_id INTEGER REFERENCES departments(department_id) ON DELETE SET NULL,
    designation TEXT, qualifications TEXT, specialization TEXT,
    official_email TEXT, profile_url TEXT, source_url TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS courses (
    course_id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id INTEGER REFERENCES departments(department_id) ON DELETE SET NULL,
    course_name TEXT NOT NULL, course_level TEXT, duration TEXT, eligibility TEXT,
    source_url TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS college_information (
    info_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category TEXT NOT NULL, title TEXT, description TEXT, source_url TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS admissions (
    admission_id INTEGER PRIMARY KEY AUTOINCREMENT,
    programme_name TEXT, eligibility TEXT, application_process TEXT, fee_details TEXT,
    source_url TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS facilities (
    facility_id INTEGER PRIMARY KEY AUTOINCREMENT,
    facility_name TEXT NOT NULL, description TEXT, contact_information TEXT,
    source_url TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS faqs (
    faq_id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL, answer TEXT NOT NULL, category TEXT, keywords TEXT, source_url TEXT);
CREATE TABLE IF NOT EXISTS chat_history (
    chat_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_question TEXT, assistant_response TEXT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS admins (
    admin_id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL);
"""

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row          # rows behave like dictionaries
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def query(sql, params=()):
    """Run a SELECT and return a list of rows. Always pass values in params (parameterized)."""
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()

def execute(sql, params=()):
    """Run INSERT / UPDATE / DELETE."""
    conn = get_connection()
    try:
        conn.execute(sql, params)
        conn.commit()
    finally:
        conn.close()          # always closed, even if the SQL fails (avoids "database is locked")

def init_db():
    """Create tables and a default admin (admin / ChangeMe@123) if none exists."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0] == 0:
        conn.execute("INSERT INTO admins (username, password_hash) VALUES (?, ?)",
                     ("admin", generate_password_hash("ChangeMe@123")))
    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database ready:", DB_PATH)
