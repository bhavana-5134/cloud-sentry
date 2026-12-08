from werkzeug.security import generate_password_hash, check_password_hash
from database import get_db_connection, log_activity

def hash_password(password: str) -> str:
    """Hashes a password using Werkzeug's secure pbkdf2:sha256."""
    return generate_password_hash(password, method='pbkdf2:sha256')

def verify_password(password: str, hashed: str) -> bool:
    """Verifies a password against its hash."""
    return check_password_hash(hashed, password)

def authenticate_user(username: str, password: str):
    """
    Authenticates a user against SQLite users table.
    Returns user dict on success, None on failure.
    """
    if not username or not password:
        return None, "Username and password are required."

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE username = ?", (username.strip(),))
    user = cursor.fetchone()
    conn.close()

    if user is None:
        return None, "Invalid credentials."

    if not user["is_active"]:
        return None, "This account has been deactivated. Please contact your administrator."

    if verify_password(password, user["password_hash"]):
        log_activity(user["username"], "USER_LOGIN", f"User {user['username']} logged in successfully.", user["id"])
        return dict(user), "Login successful."
    else:
        log_activity(username, "FAILED_LOGIN", f"Failed login attempt for username {username}.")
        return None, "Invalid credentials."

def seed_demo_users():
    """Seeds the 3 required demonstration accounts if they do not already exist."""
    demo_accounts = [
        ("admin", "Admin@123", "System Administrator", "ADMINISTRATOR"),
        ("manager", "Manager@123", "Cloud Operations Manager", "CLOUD MANAGER"),
        ("developer", "Developer@123", "Senior DevOps Engineer", "DEVELOPER")
    ]

    conn = get_db_connection()
    cursor = conn.cursor()

    for username, raw_pass, full_name, role in demo_accounts:
        cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
        existing = cursor.fetchone()
        if not existing:
            hashed = hash_password(raw_pass)
            cursor.execute(
                "INSERT INTO users (username, password_hash, full_name, role, is_active) VALUES (?, ?, ?, ?, 1)",
                (username, hashed, full_name, role)
            )

    conn.commit()
    conn.close()
