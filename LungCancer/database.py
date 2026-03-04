
import sqlite3
import os
import time
from datetime import datetime

# Using a new DB name to avoid caching issues or conflicts if delete failed
DB_NAME = "cancerscan.db"

def get_connection():
    """Returns a raw sqlite3 connection to the database."""
    return sqlite3.connect(DB_NAME)

def init_db():
    """Initializes the database and creates tests and users tables."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # Patients Table
        create_table_query = """
        CREATE TABLE IF NOT EXISTS patients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id TEXT UNIQUE,
            patient_name TEXT,
            age INTEGER,
            gender TEXT,
            smoking_history TEXT,
            diagnosis_date TEXT,
            hospital_name TEXT,
            pathologist_name TEXT,
            image_path TEXT,
            prediction_result TEXT,
            subtype_result TEXT,
            survival_rate TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
        cursor.execute(create_table_query)
        
        # Users Table (base)
        create_users_query = """
        CREATE TABLE IF NOT EXISTS users (
            username TEXT PRIMARY KEY,
            password TEXT,
            role TEXT
        )
        """
        cursor.execute(create_users_query)

        # Add extra registration columns if they don't exist yet (non-destructive)
        extra_cols = [
            ("full_name",   "TEXT"),
            ("email",       "TEXT"),
            ("mobile",      "TEXT"),
            ("hospital",    "TEXT"),
            ("license_id",  "TEXT"),
        ]
        existing_cols = [row[1] for row in cursor.execute("PRAGMA table_info(users)").fetchall()]
        for col, col_type in extra_cols:
            if col not in existing_cols:
                cursor.execute(f"ALTER TABLE users ADD COLUMN {col} {col_type}")
        
        # Check users
        cursor.execute("SELECT * FROM users")
        if not cursor.fetchone():
            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("admin", "admin123", "admin"))
            cursor.execute("INSERT INTO users (username, password, role) VALUES (?, ?, ?)", ("pathologist", "patho123", "pathologist"))
            print("Default users created: admin/admin123, pathologist/patho123")
        
        conn.commit()
        conn.close()
        print("Database initialized successfully.")
    except Exception as e:
        print(f"Error initializing database: {e}")

def add_user(data):
    """
    Registers a new user.
    data: dict with keys: username, password, role, and optionally
          full_name, email, mobile, hospital, license_id
    Returns True on success, False on failure (e.g. duplicate username).
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO users (username, password, role, full_name, email, mobile, hospital, license_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            data.get("username"),
            data.get("password"),
            data.get("role", "pathologist"),
            data.get("full_name", ""),
            data.get("email", ""),
            data.get("mobile", ""),
            data.get("hospital", ""),
            data.get("license_id", ""),
        ))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        print("User already exists.")
        return False
    except Exception as e:
        print(f"Error adding user: {e}")
        return False


def add_patient(data):
    """
    Adds a new patient record.
    data: dict with patient details.
    """
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        
        # Generate a unique string for patient_id column (P-{timestamp})
        # This satisfies the requirement for a unique ID while using auto-inc for ordering.
        p_id = f"P-{int(time.time())}"
        
        sql = """
        INSERT INTO patients (
            patient_id, patient_name, age, gender, smoking_history, 
            diagnosis_date, hospital_name, pathologist_name, image_path, 
            prediction_result, subtype_result, survival_rate
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        values = (
            p_id,
            data.get('patient_name'),
            data.get('age'),
            data.get('gender'),
            data.get('smoking_history'),
            data.get('diagnosis_date'),
            data.get('hospital_name'),
            data.get('pathologist_name'),
            data.get('image_path'),
            data.get('prediction_result'),
            data.get('subtype_result'),
            data.get('survival_rate')
        )
        
        cursor.execute(sql, values)
        conn.commit()
        conn.close()
        return p_id
    except Exception as e:
        print(f"Error adding patient: {e}")
        return None

def get_all_patients():
    """Fetches all patient records ordered by ID (Ascending -> Latest at bottom)."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM patients ORDER BY id ASC")
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        print(f"Error fetching patients: {e}")
        return []

def delete_patient(record_id):
    """Deletes by ID."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM patients WHERE id = ?", (record_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"Error deleting patient: {e}")
        return False

def verify_user(username, password):
    """Returns 'admin', 'pathologist', or None."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        cursor.execute("SELECT role FROM users WHERE username = ? AND password = ?", (username, password))
        result = cursor.fetchone()
        conn.close()
        return result[0] if result else None
    except Exception as e:
        print(f"Error verifying user: {e}")
        return None

def search_patients(query):
    """Searches by ID, Name, Date."""
    try:
        conn = sqlite3.connect(DB_NAME)
        cursor = conn.cursor()
        sql = """
        SELECT * FROM patients 
        WHERE patient_id LIKE ? 
           OR patient_name LIKE ? 
           OR diagnosis_date LIKE ?
        ORDER BY id ASC
        """
        pattern = f"%{query}%"
        cursor.execute(sql, (pattern, pattern, pattern))
        rows = cursor.fetchall()
        conn.close()
        return rows
    except Exception as e:
        print(f"Error searching patients: {e}")
        return []

if __name__ == "__main__":
    init_db()
