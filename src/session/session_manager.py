#!/usr/bin/env python3
"""
Session Manager - Bridges authentication and user data management
"""

from typing import Optional
from src.auth.auth_manager import AuthenticationManager
from src.storage.data_manager import DataManager
from src.models.user_data import UserProfile


class SessionManager:
    """Manages user sessions and data integration"""
    
    def __init__(self):
        self.auth_manager = AuthenticationManager()
        self.data_manager = DataManager()
    
    def get_authenticated_user_profile(self, session_token: str) -> Optional[UserProfile]:
        """Get user profile for authenticated session"""
        if not session_token:
            return None
        
        # Validate session
        is_valid, user_email = self.auth_manager.validate_session(session_token)
        
        if not is_valid or not user_email:
            return None
        
        # Get user profile
        return self.data_manager.get_or_create_user_profile(user_email)
    
    def save_user_profile(self, profile: UserProfile) -> bool:
        """Save user profile (with authentication check via profile.user_id)"""
        return self.data_manager.save_user_profile(profile)
    
    def migrate_legacy_data_for_user(self, session_token: str, legacy_file_path: str) -> bool:
        """Migrate legacy data for the authenticated user"""
        if not session_token:
            return False
        
        # Validate session
        is_valid, user_email = self.auth_manager.validate_session(session_token)
        
        if not is_valid or not user_email:
            return False
        
        # Migrate data
        return self.data_manager.migrate_legacy_data(legacy_file_path, user_email)
    
    def backup_user_data(self, session_token: str) -> bool:
        """Create backup for the authenticated user"""
        if not session_token:
            return False
        
        # Validate session
        is_valid, user_email = self.auth_manager.validate_session(session_token)
        
        if not is_valid or not user_email:
            return False
        
        # Create backup
        return self.data_manager.backup_user_data(user_email)