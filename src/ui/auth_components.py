#!/usr/bin/env python3
"""
Authentication UI Components - Login and registration forms for Streamlit
"""

import streamlit as st
from typing import Optional, Tuple
from src.auth.auth_manager import AuthenticationManager


class AuthenticationUI:
    """Handles authentication UI components for Streamlit"""
    
    def __init__(self, auth_manager: AuthenticationManager):
        self.auth_manager = auth_manager
    
    def show_login_form(self) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Show login form and return (success, user_email, session_token)
        Returns (False, None, None) if not attempted or failed
        """
        st.title("🏠 Velkommen til Rede")
        st.markdown("*Logg inn for å få tilgang til din boligkjøpsanalyse*")
        
        with st.form("login_form"):
            st.subheader("📧 Logg inn")
            
            email = st.text_input(
                "E-post",
                placeholder="din.epost@eksempel.no"
            )
            
            password = st.text_input(
                "Passord",
                type="password",
                placeholder="Ditt passord"
            )
            
            col1, col2 = st.columns([1, 1])
            
            with col1:
                login_submitted = st.form_submit_button("Logg inn", type="primary")
            
            with col2:
                register_clicked = st.form_submit_button("Opprett konto")
            
            if login_submitted:
                if not email or not password:
                    st.error("Vennligst fyll ut alle feltene")
                    return False, None, None
                
                success, message, session_token = self.auth_manager.authenticate_user(email, password)
                
                if success:
                    st.success(message)
                    return True, email, session_token
                else:
                    st.error(message)
                    return False, None, None
            
            if register_clicked:
                st.session_state.show_register_form = True
                st.rerun()
        
        return False, None, None
    
    def show_registration_form(self) -> bool:
        """
        Show registration form and return True if successful registration
        """
        st.title("🏠 Opprett ny konto")
        st.markdown("*Registrer deg for å begynne å bruke Rede*")
        
        with st.form("register_form"):
            st.subheader("📝 Registrering")
            
            email = st.text_input(
                "E-post",
                placeholder="din.epost@eksempel.no",
                help="Vi bruker e-posten din som brukeridentitet"
            )
            
            password = st.text_input(
                "Passord",
                type="password",
                placeholder="Velg et sterkt passord",
                help="Minimum 8 tegn, med store og små bokstaver, tall og spesialtegn"
            )
            
            confirm_password = st.text_input(
                "Bekreft passord",
                type="password",
                placeholder="Gjenta passordet"
            )
            
            # Password requirements info
            with st.expander("📋 Passordkrav"):
                st.write("Passordet må inneholde:")
                st.write("• Minimum 8 tegn")
                st.write("• Minst én stor bokstav (A-Z)")
                st.write("• Minst én liten bokstav (a-z)")
                st.write("• Minst ett tall (0-9)")
                st.write("• Minst ett spesialtegn (!@#$%^&*())")
            
            col1, col2 = st.columns([1, 1])
            
            with col1:
                register_submitted = st.form_submit_button("Opprett konto", type="primary")
            
            with col2:
                back_clicked = st.form_submit_button("Tilbake til innlogging")
            
            if register_submitted:
                if not email or not password or not confirm_password:
                    st.error("Vennligst fyll ut alle feltene")
                    return False
                
                success, message = self.auth_manager.register_user(email, password, confirm_password)
                
                if success:
                    st.success(message)
                    st.info("Du kan nå logge inn med din nye konto")
                    st.session_state.show_register_form = False
                    st.rerun()
                else:
                    st.error(message)
                    return False
            
            if back_clicked:
                st.session_state.show_register_form = False
                st.rerun()
        
        return False
    
    def show_user_menu(self, user_email: str, session_token: str) -> bool:
        """
        Show user menu in sidebar and return True if logout requested
        """
        with st.sidebar:
            st.markdown("---")
            st.subheader("👤 Bruker")
            
            # Show user info
            user_info = self.auth_manager.get_user_info(user_email)
            if user_info:
                st.write(f"**Innlogget som:**")
                st.write(f"📧 {user_info['email']}")
                
                if user_info.get('last_login'):
                    from datetime import datetime
                    last_login = datetime.fromisoformat(user_info['last_login'])
                    st.caption(f"Siste innlogging: {last_login.strftime('%d.%m.%Y %H:%M')}")
            
            # User actions
            st.markdown("---")
            
            # Account settings
            if st.button("⚙️ Kontoinnstillinger"):
                st.session_state.show_account_settings = True
            
            # Logout button
            if st.button("🚪 Logg ut", type="secondary"):
                success = self.auth_manager.logout_user(session_token)
                if success:
                    # Clear all session state
                    for key in list(st.session_state.keys()):
                        del st.session_state[key]
                    st.success("Du er nå logget ut")
                    st.rerun()
                else:
                    st.error("Feil ved utlogging")
                return True
        
        return False
    
    def show_account_settings(self, user_email: str) -> None:
        """Show account settings modal"""
        st.title("⚙️ Kontoinnstillinger")
        
        # User info section
        st.subheader("📋 Kontoinformasjon")
        user_info = self.auth_manager.get_user_info(user_email)
        
        if user_info:
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**E-post:** {user_info['email']}")
                created = user_info['created_at'][:19].replace('T', ' ')
                st.write(f"**Opprettet:** {created}")
            
            with col2:
                if user_info.get('last_login'):
                    last_login = user_info['last_login'][:19].replace('T', ' ')
                    st.write(f"**Siste innlogging:** {last_login}")
                
                status = "✅ Aktiv" if user_info['is_active'] else "❌ Deaktivert"
                st.write(f"**Status:** {status}")
        
        st.divider()
        
        # Change password section
        st.subheader("🔐 Endre passord")
        
        with st.form("change_password_form"):
            current_password = st.text_input(
                "Nåværende passord",
                type="password"
            )
            
            new_password = st.text_input(
                "Nytt passord",
                type="password",
                help="Minimum 8 tegn, med store og små bokstaver, tall og spesialtegn"
            )
            
            col1, col2 = st.columns([1, 1])
            
            with col1:
                change_password_submitted = st.form_submit_button("Endre passord", type="primary")
            
            with col2:
                back_to_app = st.form_submit_button("Tilbake til app")
            
            if change_password_submitted:
                if not current_password or not new_password:
                    st.error("Vennligst fyll ut alle feltene")
                else:
                    success, message = self.auth_manager.change_password(
                        user_email, current_password, new_password
                    )
                    
                    if success:
                        st.success(message)
                        st.info("Vennligst logg inn på nytt med det nye passordet")
                    else:
                        st.error(message)
            
            if back_to_app:
                st.session_state.show_account_settings = False
                st.rerun()
        
        # Close button at the top
        if st.button("← Tilbake til app", key="close_settings_top"):
            st.session_state.show_account_settings = False
            st.rerun()
        
        st.divider()
        
        # Active sessions
        st.subheader("🔐 Aktive sesjoner")
        sessions = self.auth_manager.list_active_sessions(user_email)
        
        if sessions:
            for i, session in enumerate(sessions):
                with st.expander(f"Sesjon {i+1}: {session['session_token']}"):
                    created = session['created_at'][:19].replace('T', ' ')
                    last_activity = session['last_activity'][:19].replace('T', ' ')
                    expires = session['expires_at'][:19].replace('T', ' ')
                    
                    st.write(f"**Opprettet:** {created}")
                    st.write(f"**Siste aktivitet:** {last_activity}")
                    st.write(f"**Utløper:** {expires}")
        else:
            st.info("Ingen aktive sesjoner funnet")


def require_authentication() -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Require user authentication for the app
    Returns (is_authenticated, user_email, session_token)
    """
    # Initialize auth manager
    auth_manager = AuthenticationManager()
    auth_ui = AuthenticationUI(auth_manager)
    
    # Check if user is already authenticated
    session_token = st.session_state.get('session_token')
    
    if session_token:
        # Validate existing session
        is_valid, user_email = auth_manager.validate_session(session_token)
        
        if is_valid:
            # Show user menu and check for logout
            logout_requested = auth_ui.show_user_menu(user_email, session_token)
            
            if logout_requested:
                return False, None, None
            
            # Check if account settings should be shown
            if st.session_state.get('show_account_settings', False):
                auth_ui.show_account_settings(user_email)
                return True, user_email, session_token  # Still authenticated
            
            return True, user_email, session_token
        else:
            # Session expired or invalid
            st.session_state.clear()
    
    # Show login/register forms
    if st.session_state.get('show_register_form', False):
        auth_ui.show_registration_form()
        return False, None, None
    else:
        success, user_email, new_session_token = auth_ui.show_login_form()
        
        if success:
            st.session_state.session_token = new_session_token
            st.rerun()
        
        return False, None, None