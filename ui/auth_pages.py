from pathlib import Path

import streamlit as st

from services.auth_service import (
    AuthServiceError,
    AuthSession,
    SupabaseAuthService,
)


def _save_session(session: AuthSession) -> None:
    st.session_state["auth_session"] = session
    st.session_state["app_access"] = "account"
    st.session_state["app_demo_active"] = False
    st.session_state["app_view"] = "dashboard"
    st.session_state["auth_feedback"] = ""


def _handle_sign_in(service: SupabaseAuthService) -> None:
    email = str(st.session_state.get("login_email", "")).strip()
    password = str(st.session_state.get("login_password", ""))
    try:
        if not email or not password:
            raise AuthServiceError("Enter your email and password.")
        _save_session(service.sign_in(email, password))
    except AuthServiceError as exc:
        st.session_state["auth_feedback"] = str(exc)
    finally:
        st.session_state.pop("login_password", None)


def _handle_sign_up(service: SupabaseAuthService) -> None:
    name = str(st.session_state.get("signup_name", "")).strip()
    email = str(st.session_state.get("signup_email", "")).strip()
    password = str(st.session_state.get("signup_password", ""))
    confirmation = str(st.session_state.get("signup_password_confirmation", ""))
    try:
        if len(name) < 2:
            raise AuthServiceError("Enter your name to create an account.")
        if "@" not in email or email.startswith("@") or email.endswith("@"):
            raise AuthServiceError("Enter a valid email address.")
        if len(password) < 8:
            raise AuthServiceError("Use a password with at least 8 characters.")
        if password != confirmation:
            raise AuthServiceError("The passwords don't match.")
        result = service.sign_up(email, password, name)
        if result.session is not None:
            _save_session(result.session)
        else:
            st.session_state["auth_feedback"] = (
                "Your account was created. Check your inbox to confirm your email, "
                "then log in."
            )
            st.session_state["auth_view"] = "login"
    except AuthServiceError as exc:
        st.session_state["auth_feedback"] = str(exc)
    finally:
        st.session_state.pop("signup_password", None)
        st.session_state.pop("signup_password_confirmation", None)


def _render_brand_panel() -> None:
    st.html(
        '<div class="auth-brand-panel">'
        '<div class="auth-brand-lockup"><span class="auth-brand-mark">AI</span>'
        "<span>AI Interviewer</span></div>"
        '<span class="auth-panel-eyebrow">Practice with purpose</span>'
        "<h1>A little practice can change your next opportunity.</h1>"
        "<p>Build confidence with role-specific interviews and clear, useful feedback "
        "that helps you prepare for what's next.</p>"
        '<div class="auth-panel-points">'
        "<span><i>✓</i> Practice at your own pace</span>"
        "<span><i>✓</i> Get feedback you can act on</span>"
        "<span><i>✓</i> Keep your progress in your session</span>"
        "</div></div>"
    )


def _render_live_demo_button(key: str) -> bool:
    return st.button(
        "Try Demo — open the live interview",
        key=key,
        type="secondary",
        width="stretch",
        wrap=True,
        icon=":material/play_circle:",
    )


def render_auth(view: str, service: SupabaseAuthService) -> None:
    stylesheet_path = Path(__file__).resolve().parent.parent / "styles" / "auth.css"
    st.html(f"<style>{stylesheet_path.read_text(encoding='utf-8')}</style>")
    if not service.is_configured:
        st.error(
            "Account sign-in is not configured. Add SUPABASE_URL and "
            "SUPABASE_ANON_KEY to your local .env or hosted Streamlit secrets. "
            "The demo options below are still available."
        )
    with st.container(key="auth_shell"):
        left_column, right_column = st.columns([1, 1], gap="large")
        with left_column:
            _render_brand_panel()
        with right_column, st.container(key="auth_card"):
            if view == "signup":
                _render_signup(service)
            else:
                _render_login(service)


def _render_login(service: SupabaseAuthService) -> None:
    st.html(
        '<div class="auth-form-heading"><span class="landing-eyebrow">Welcome back</span>'
        "<h2>Log in to your account</h2>"
        "<p>Pick up your interview practice whenever you're ready.</p></div>"
    )
    feedback = st.session_state.get("auth_feedback", "")
    if feedback:
        if "created" in str(feedback).lower():
            st.success(feedback)
        else:
            st.error(feedback)

    with st.form("login_form"):
        st.text_input("Email address", key="login_email", autocomplete="email")
        st.text_input(
            "Password",
            type="password",
            key="login_password",
            autocomplete="current-password",
        )
        st.form_submit_button(
            "Log in",
            type="primary",
            width="stretch",
            disabled=not service.is_configured,
            on_click=_handle_sign_in,
            args=(service,),
        )
    st.html('<p class="auth-switch-prompt">New to AI Interviewer?</p>')
    if st.button(
        "Create an account",
        key="auth_go_signup",
        type="secondary",
        width="stretch",
    ):
        st.session_state["auth_view"] = "signup"
        st.session_state["auth_feedback"] = ""
        st.rerun()
    st.html('<div class="auth-divider"><span>or try it without an account</span></div>')
    if _render_live_demo_button("auth_login_demo"):
        st.session_state["app_access"] = "demo"
        st.session_state["app_demo_active"] = True
        st.session_state["app_view"] = "dashboard"
        st.rerun()
    if st.button(
        "View the sample walkthrough",
        key="auth_login_sample",
        width="stretch",
        icon=":material/analytics:",
    ):
        st.session_state["app_view"] = "sample_demo"
        st.rerun()
    _render_back_to_home()


def _render_signup(service: SupabaseAuthService) -> None:
    st.html(
        '<div class="auth-form-heading"><span class="landing-eyebrow">Get started</span>'
        "<h2>Create your account</h2>"
        "<p>Set up your account to start practicing with AI Interviewer.</p></div>"
    )
    feedback = st.session_state.get("auth_feedback", "")
    if feedback:
        if "created" in str(feedback).lower():
            st.success(feedback)
        else:
            st.error(feedback)

    with st.form("signup_form"):
        st.text_input("Your name", key="signup_name", autocomplete="name")
        st.text_input("Email address", key="signup_email", autocomplete="email")
        st.text_input(
            "Password",
            type="password",
            key="signup_password",
            help="Use at least 8 characters.",
            autocomplete="new-password",
        )
        st.text_input(
            "Confirm password",
            type="password",
            key="signup_password_confirmation",
            autocomplete="new-password",
        )
        st.form_submit_button(
            "Create account",
            type="primary",
            width="stretch",
            disabled=not service.is_configured,
            on_click=_handle_sign_up,
            args=(service,),
        )
    st.html('<p class="auth-switch-prompt">Already have an account?</p>')
    if st.button(
        "Log in",
        key="auth_go_login",
        type="secondary",
        width="stretch",
    ):
        st.session_state["auth_view"] = "login"
        st.session_state["auth_feedback"] = ""
        st.rerun()
    st.html('<div class="auth-divider"><span>or explore first</span></div>')
    if _render_live_demo_button("auth_signup_demo"):
        st.session_state["app_access"] = "demo"
        st.session_state["app_demo_active"] = True
        st.session_state["app_view"] = "dashboard"
        st.rerun()
    if st.button(
        "View the sample walkthrough",
        key="auth_signup_sample",
        width="stretch",
        icon=":material/analytics:",
    ):
        st.session_state["app_view"] = "sample_demo"
        st.rerun()
    _render_back_to_home()


def _render_back_to_home() -> None:
    if st.button(
        "Back to home",
        key="auth_back_home",
        type="tertiary",
        icon=":material/arrow_back:",
        width="stretch",
    ):
        st.session_state["app_view"] = "landing"
        st.session_state["auth_feedback"] = ""
        st.rerun()
