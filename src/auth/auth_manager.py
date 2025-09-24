#!/usr/bin/env python3
"""
Authentication Manager - Handles user authentication with email and password
"""

import hashlib
import secrets
import json
from pathlib import Path
from typing import Optional, Dict, Tuple
from datetime import datetime, timedelta
import re


class AuthenticationManager:
    """Manages user authentication and session handling"""
    
    def __init__(self, auth_directory: str = "data/auth"):
        """Initialize authentication manager"""
        self.auth_dir = Path(auth_directory)
        self.auth_dir.mkdir(parents=True, exist_ok=True)
        
        # Authentication files
        self.users_file = self.auth_dir / "users.json"
        self.sessions_file = self.auth_dir / "sessions.json"
        
        # Session settings
        self.session_lifetime_hours = 24 * 7  # 7 days
        
    def _load_users(self) -> Dict[str, Dict]:
        """Load user credentials from file"""
        if not self.users_file.exists():
            return {}
        
        try:
            with open(self.users_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load users file: {e}")
            return {}
    
    def _save_users(self, users: Dict[str, Dict]) -> bool:
        """Save user credentials to file"""
        try:
            with open(self.users_file, 'w', encoding='utf-8') as f:
                json.dump(users, f, indent=2, ensure_ascii=False)
            return True
        except IOError as e:
            print(f"Error saving users file: {e}")
            return False
    
    def _load_sessions(self) -> Dict[str, Dict]:
        """Load active sessions from file"""
        if not self.sessions_file.exists():
            return {}
        
        try:
            with open(self.sessions_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load sessions file: {e}")
            return {}
    
    def _save_sessions(self, sessions: Dict[str, Dict]) -> bool:
        """Save active sessions to file"""
        try:
            with open(self.sessions_file, 'w', encoding='utf-8') as f:
                json.dump(sessions, f, indent=2, ensure_ascii=False)
            return True
        except IOError as e:
            print(f"Error saving sessions file: {e}")
            return False
    
    def _hash_password(self, password: str, salt: bytes = None) -> Tuple[str, bytes]:
        """Hash a password with salt using PBKDF2"""
        if salt is None:
            salt = secrets.token_bytes(32)
        
        # Use PBKDF2 with SHA256
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt,
            100000  # 100,000 iterations
        )
        
        return password_hash.hex(), salt
    
    def _verify_password(self, password: str, stored_hash: str, salt: bytes) -> bool:
        """Verify a password against stored hash"""
        password_hash, _ = self._hash_password(password, salt)
        return secrets.compare_digest(password_hash, stored_hash)
    
    def _validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(pattern, email) is not None
    
    def _validate_password(self, password: str) -> Tuple[bool, str]:
        """Validate password strength"""
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        
        if not re.search(r'[A-Z]', password):
            return False, "Password must contain at least one uppercase letter"
        
        if not re.search(r'[a-z]', password):
            return False, "Password must contain at least one lowercase letter"
        
        if not re.search(r'\d', password):
            return False, "Password must contain at least one number"
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', password):
            return False, "Password must contain at least one special character"
        
        return True, "Password is valid"
    
    def _generate_session_token(self) -> str:
        """Generate a secure session token"""
        return secrets.token_urlsafe(32)
    
    def _cleanup_expired_sessions(self):
        """Remove expired sessions"""
        sessions = self._load_sessions()
        current_time = datetime.now()
        
        expired_sessions = []
        for session_token, session_data in sessions.items():
            expires_at = datetime.fromisoformat(session_data['expires_at'])
            if current_time > expires_at:
                expired_sessions.append(session_token)
        
        for session_token in expired_sessions:
            del sessions[session_token]
        
        if expired_sessions:
            self._save_sessions(sessions)
    
    def register_user(self, email: str, password: str, confirm_password: str) -> Tuple[bool, str]:
        """Register a new user"""
        # Validate email
        if not self._validate_email(email):
            return False, "Invalid email format"
        
        # Validate passwords match
        if password != confirm_password:
            return False, "Passwords do not match"
        
        # Validate password strength
        is_valid, message = self._validate_password(password)
        if not is_valid:
            return False, message
        
        # Check if user already exists
        users = self._load_users()
        if email.lower() in users:
            return False, "User with this email already exists"
        
        # Hash password
        password_hash, salt = self._hash_password(password)
        
        # Store user
        users[email.lower()] = {
            'email': email,
            'password_hash': password_hash,
            'salt': salt.hex(),
            'created_at': datetime.now().isoformat(),
            'last_login': None,
            'is_active': True
        }
        
        if self._save_users(users):
            return True, "User registered successfully"
        else:
            return False, "Error saving user data"
    
    def authenticate_user(self, email: str, password: str) -> Tuple[bool, str, Optional[str]]:
        """Authenticate a user and return session token"""
        if not self._validate_email(email):
            return False, "Invalid email format", None
        
        users = self._load_users()
        email_lower = email.lower()
        
        if email_lower not in users:
            return False, "Invalid email or password", None
        
        user_data = users[email_lower]
        
        if not user_data.get('is_active', False):
            return False, "Account is deactivated", None
        
        # Verify password
        stored_hash = user_data['password_hash']
        salt = bytes.fromhex(user_data['salt'])
        
        if not self._verify_password(password, stored_hash, salt):
            return False, "Invalid email or password", None
        
        # Create session
        session_token = self._generate_session_token()
        expires_at = datetime.now() + timedelta(hours=self.session_lifetime_hours)
        
        # Update last login
        users[email_lower]['last_login'] = datetime.now().isoformat()
        self._save_users(users)
        
        # Store session
        sessions = self._load_sessions()
        sessions[session_token] = {
            'user_email': email_lower,
            'created_at': datetime.now().isoformat(),
            'expires_at': expires_at.isoformat(),
            'last_activity': datetime.now().isoformat()
        }
        
        self._save_sessions(sessions)
        
        return True, "Login successful", session_token
    
    def validate_session(self, session_token: str) -> Tuple[bool, Optional[str]]:
        """Validate a session token and return user email if valid"""
        if not session_token:
            return False, None
        
        # Cleanup expired sessions first
        self._cleanup_expired_sessions()
        
        sessions = self._load_sessions()
        
        if session_token not in sessions:
            return False, None
        
        session_data = sessions[session_token]
        expires_at = datetime.fromisoformat(session_data['expires_at'])
        
        if datetime.now() > expires_at:
            # Session expired, remove it
            del sessions[session_token]
            self._save_sessions(sessions)
            return False, None
        
        # Update last activity
        sessions[session_token]['last_activity'] = datetime.now().isoformat()
        self._save_sessions(sessions)
        
        return True, session_data['user_email']
    
    def logout_user(self, session_token: str) -> bool:
        """Logout a user by removing their session"""
        if not session_token:
            return False
        
        sessions = self._load_sessions()
        
        if session_token in sessions:
            del sessions[session_token]
            return self._save_sessions(sessions)
        
        return True  # Already logged out
    
    def change_password(self, email: str, current_password: str, new_password: str) -> Tuple[bool, str]:
        """Change user password"""
        users = self._load_users()
        email_lower = email.lower()
        
        if email_lower not in users:
            return False, "User not found"
        
        user_data = users[email_lower]
        
        # Verify current password
        stored_hash = user_data['password_hash']
        salt = bytes.fromhex(user_data['salt'])
        
        if not self._verify_password(current_password, stored_hash, salt):
            return False, "Current password is incorrect"
        
        # Validate new password
        is_valid, message = self._validate_password(new_password)
        if not is_valid:
            return False, message
        
        # Hash new password
        new_hash, new_salt = self._hash_password(new_password)
        
        # Update user data
        users[email_lower]['password_hash'] = new_hash
        users[email_lower]['salt'] = new_salt.hex()
        users[email_lower]['password_changed_at'] = datetime.now().isoformat()
        
        if self._save_users(users):
            return True, "Password changed successfully"
        else:
            return False, "Error saving password change"
    
    def get_user_info(self, email: str) -> Optional[Dict]:
        """Get user information (without sensitive data)"""
        users = self._load_users()
        email_lower = email.lower()
        
        if email_lower not in users:
            return None
        
        user_data = users[email_lower]
        
        return {
            'email': user_data['email'],
            'created_at': user_data['created_at'],
            'last_login': user_data.get('last_login'),
            'is_active': user_data.get('is_active', False)
        }
    
    def deactivate_user(self, email: str) -> bool:
        """Deactivate a user account"""
        users = self._load_users()
        email_lower = email.lower()
        
        if email_lower not in users:
            return False
        
        users[email_lower]['is_active'] = False
        users[email_lower]['deactivated_at'] = datetime.now().isoformat()
        
        # Remove all sessions for this user
        sessions = self._load_sessions()
        sessions_to_remove = []
        
        for session_token, session_data in sessions.items():
            if session_data['user_email'] == email_lower:
                sessions_to_remove.append(session_token)
        
        for session_token in sessions_to_remove:
            del sessions[session_token]
        
        return self._save_users(users) and self._save_sessions(sessions)
    
    def list_active_sessions(self, email: str) -> list:
        """List active sessions for a user"""
        sessions = self._load_sessions()
        email_lower = email.lower()
        
        user_sessions = []
        for session_token, session_data in sessions.items():
            if session_data['user_email'] == email_lower:
                user_sessions.append({
                    'session_token': session_token[:8] + "...",  # Partial token for security
                    'created_at': session_data['created_at'],
                    'last_activity': session_data['last_activity'],
                    'expires_at': session_data['expires_at']
                })
        
        return user_sessions