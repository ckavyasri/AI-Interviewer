from dataclasses import dataclass

from supabase import Client, create_client
from supabase_auth.errors import AuthError, AuthRetryableError

from config import Settings


class AuthServiceError(RuntimeError):
    pass


class AuthConfigurationError(AuthServiceError):
    pass


class InvalidCredentialsError(AuthServiceError):
    pass


class AuthSessionExpiredError(AuthServiceError):
    pass


@dataclass(frozen=True)
class AuthSession:
    access_token: str
    refresh_token: str
    email: str


@dataclass(frozen=True)
class SignUpResult:
    session: AuthSession | None


class SupabaseAuthService:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    @property
    def is_configured(self) -> bool:
        return bool(self._settings.supabase_url and self._settings.supabase_anon_key)

    def sign_up(
        self,
        email: str,
        password: str,
        display_name: str,
    ) -> SignUpResult:
        client = self._client()
        try:
            response = client.auth.sign_up(
                {
                    "email": email.strip().lower(),
                    "password": password,
                    "options": {"data": {"display_name": display_name.strip()}},
                }
            )
        except AuthRetryableError as exc:
            raise AuthServiceError(
                "The account service is temporarily unavailable. Please retry."
            ) from exc
        except AuthError as exc:
            raise AuthServiceError(_signup_error_message(exc)) from exc

        provider_session = response.session
        if provider_session is None:
            return SignUpResult(session=None)
        provider_user = response.user
        session_email = (
            provider_user.email.strip().lower()
            if provider_user is not None and provider_user.email
            else email.strip().lower()
        )
        return SignUpResult(
            session=AuthSession(
                access_token=provider_session.access_token,
                refresh_token=provider_session.refresh_token,
                email=session_email,
            )
        )

    def sign_in(self, email: str, password: str) -> AuthSession:
        client = self._client()
        try:
            response = client.auth.sign_in_with_password(
                {"email": email.strip().lower(), "password": password}
            )
        except AuthRetryableError as exc:
            raise AuthServiceError(
                "The account service is temporarily unavailable. Please retry."
            ) from exc
        except AuthError as exc:
            raise InvalidCredentialsError(
                "That email and password combination wasn't recognized."
            ) from exc

        if response.session is None or response.user is None or not response.user.email:
            raise InvalidCredentialsError(
                "That email and password combination wasn't recognized."
            )
        return AuthSession(
            access_token=response.session.access_token,
            refresh_token=response.session.refresh_token,
            email=response.user.email.strip().lower(),
        )

    def validate_session(self, session: AuthSession) -> AuthSession:
        client = self._client()
        try:
            user_response = client.auth.get_user(session.access_token)
        except AuthRetryableError as exc:
            raise AuthServiceError(
                "The account service is temporarily unavailable. Please retry."
            ) from exc
        except AuthError as exc:
            if _auth_status(exc) in (400, 401, 403):
                try:
                    refreshed = client.auth.set_session(
                        session.access_token,
                        session.refresh_token,
                    )
                except AuthRetryableError as refresh_error:
                    raise AuthServiceError(
                        "The account service is temporarily unavailable. Please retry."
                    ) from refresh_error
                except AuthError as refresh_error:
                    if _auth_status(refresh_error) in (400, 401, 403):
                        raise AuthSessionExpiredError(
                            "Your sign-in expired. Please log in again."
                        ) from refresh_error
                    raise AuthServiceError(
                        "We couldn't verify your sign-in. Please try again."
                    ) from refresh_error
                if refreshed.session is None or refreshed.user is None:
                    raise AuthSessionExpiredError(
                        "Your sign-in expired. Please log in again."
                    )
                return AuthSession(
                    access_token=refreshed.session.access_token,
                    refresh_token=refreshed.session.refresh_token,
                    email=(refreshed.user.email or session.email).strip().lower(),
                )
            raise AuthServiceError(
                "We couldn't verify your sign-in. Please try again."
            ) from exc
        user = user_response.user if user_response is not None else None
        if user is None or not user.email:
            raise AuthSessionExpiredError("Your sign-in expired. Please log in again.")
        return AuthSession(
            access_token=session.access_token,
            refresh_token=session.refresh_token,
            email=user.email.strip().lower(),
        )

    def sign_out(self, session: AuthSession) -> None:
        client = self._client()
        try:
            client.auth.set_session(session.access_token, session.refresh_token)
            client.auth.sign_out({"scope": "local"})
        except AuthRetryableError as exc:
            raise AuthServiceError(
                "We couldn't reach the account service to revoke this session."
            ) from exc
        except AuthError as exc:
            if _auth_status(exc) in (400, 401, 403):
                return
            raise AuthServiceError(
                "We couldn't revoke the provider session. Please try signing out again."
            ) from exc

    def _client(self) -> Client:
        if not self.is_configured:
            raise AuthConfigurationError(
                "Authentication isn't configured yet. Add SUPABASE_URL and SUPABASE_ANON_KEY to Streamlit secrets."
            )
        try:
            return create_client(
                self._settings.supabase_url,
                self._settings.supabase_anon_key,
            )
        except (ValueError, RuntimeError) as exc:
            raise AuthConfigurationError(
                "Supabase authentication configuration is invalid. Check SUPABASE_URL and SUPABASE_ANON_KEY."
            ) from exc


def _auth_status(error: AuthError) -> int | None:
    status = getattr(error, "status", None)
    return status if isinstance(status, int) else None


def _signup_error_message(error: AuthError) -> str:
    messages = {
        "email_address_not_authorized": (
            "Supabase's default email service only sends confirmation emails to "
            "addresses on your Supabase organization team. Configure custom SMTP "
            "in Supabase Auth settings to allow sign-ups from other email addresses."
        ),
        "weak_password": (
            "Supabase rejected this password. Check the password requirements "
            "configured for the Email provider in Supabase Auth settings."
        ),
        "email_provider_disabled": (
            "Email sign-ups are disabled for this Supabase project. Enable the "
            "Email provider in Supabase Auth settings."
        ),
        "signup_disabled": (
            "New account registration is disabled for this Supabase project. "
            "Enable sign-ups in Supabase Auth settings."
        ),
        "email_exists": (
            "An account already exists for this email address. Log in instead."
        ),
        "user_already_exists": (
            "An account already exists for this email address. Log in instead."
        ),
        "over_email_send_rate_limit": (
            "Supabase's email sending limit has been reached. Wait before trying "
            "again, or configure a custom SMTP provider."
        ),
        "over_request_rate_limit": (
            "Supabase is receiving too many requests. Wait a little, then try again."
        ),
    }
    code = error.code
    if code in messages:
        return messages[code]
    if code:
        return (
            "Supabase couldn't create the account (error code: "
            f"{code}). Check the Auth logs in your Supabase dashboard."
        )
    return (
        "Supabase couldn't create the account. Check the Auth logs in your "
        "Supabase dashboard for the exact reason."
    )
