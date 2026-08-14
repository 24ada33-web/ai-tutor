import hashlib
import os
import secrets
from datetime import datetime
import database

# Active sessions are stored and verified directly in SQLite database

def hash_password(password: str, salt: str = None) -> tuple[str, str]:
    """
    Hash a password using SHA-256 with a salt.
    If salt is not provided, generate a new random salt.
    Returns: (hex_hash, salt)
    """
    if salt is None:
        salt = secrets.token_hex(16)
    
    # Simple, secure local hash using native libraries
    salted = password.encode('utf-8') + salt.encode('utf-8')
    h = hashlib.sha256(salted)
    return h.hexdigest(), salt

def register_user(username, password, role):
    """
    Register a new user with a hashed password.
    Returns the user_id if successful, None if username already exists.
    """
    if not username or not password or role not in ('teacher', 'student'):
        return None
    
    hashed_pwd, salt = hash_password(password)
    # Store salt and hash together as "hash:salt"
    password_hash = f"{hashed_pwd}:{salt}"
    
    user_id = database.create_user(username, password_hash, role)
    return user_id

def authenticate_user(username, password):
    """
    Authenticate user credentials.
    Returns a session token and the user dict if successful, None otherwise.
    """
    user = database.get_user_by_username(username)
    if not user:
        return None
    
    stored_hash = user["password_hash"]
    try:
        hashed_pwd, salt = stored_hash.split(":")
    except ValueError:
        # Fallback if somehow hash format is invalid
        return None
        
    check_hash, _ = hash_password(password, salt)
    
    if check_hash == hashed_pwd:
        # Create a session token
        token = secrets.token_hex(32)
        user_info = {
            "id": user["id"],
            "username": user["username"],
            "role": user["role"]
        }
        database.add_active_token(token, user["id"], user["username"], user["role"])
        return token, user_info
    
    return None

def verify_session(token: str) -> dict:
    """
    Verifies if a session token is active.
    Returns user details if active, None otherwise.
    """
    return database.get_active_token_user(token)

def logout_user(token: str):
    """
    Removes session token from active sessions.
    """
    database.delete_active_token(token)
    return True

# Create default users on startup
def create_default_accounts():
    # Make sure database is initialized first
    database.init_db()
    
    # Check if default teacher exists
    teacher = database.get_user_by_username("teacher")
    if not teacher:
        register_user("teacher", "teacher123", "teacher")
        print("Created default teacher account: teacher / teacher123")
        
    # Check if default student exists
    student = database.get_user_by_username("student")
    if not student:
        register_user("student", "student123", "student")
        print("Created default student account: student / student123")

# Initialize default accounts
create_default_accounts()
