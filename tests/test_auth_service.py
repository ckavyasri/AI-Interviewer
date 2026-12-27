from types import SimpleNamespace

import pytest
from supabase_auth.errors import AuthApiError, AuthInvalidCredentialsError

from config import Settings
from services.auth_service import (
    AuthConfigurationError,
    AuthServiceError,
    AuthSession,
    InvalidCredentialsError,
    SupabaseAuthService,
)


def make_settings(**overrides: str) -> Settings:
    values = {
        "groq_api_key": "",
        "groq_model": "",
        "app_env": "test",
        "max_upload_mb": 5,
        "main_question_count": 5,
        "max_follow_ups": 2,
        "beyond_presence_api_key": "",
        "beyond_presence_avatar_id": "",
        "supabase_url": "https://project.supabase.co",
        "supabase_anon_key": "public-anon-key",
    }
    values.update(overrides)
    return Settings(**values)


def test_requires_supabase_url_and_anon_key() -> None:
    service = SupabaseAuthService(make_settings(supabase_url=""))

    with pytest.raises(AuthConfigurationError, match="SUPABASE_URL"):
        service.sign_in("person@example.com", "a-password")


def test_signup_uses_supabase_email_password_api_and_returns_tokens(
    monkeypatch,
) -> None:
    calls: list[dict[str, object]] = []

    class FakeAuth:
        def sign_up(self, credentials: dict[str, object]) -> SimpleNamespace:
            calls.append(credentials)
            return SimpleNamespace(
                user=SimpleNamespace(email="person@example.com"),
                session=SimpleNamespace(
                    access_token="access",
                    refresh_token="refresh",
                ),
            )

    monkeypatch.setattr(
        "services.auth_service.create_client",
        lambda _url, _key: SimpleNamespace(auth=FakeAuth()),
    )
    result = SupabaseAuthService(make_settings()).sign_up(
        " Person@Example.com ",
        "strong-password",
        "Person",
    )

    assert calls == [
        {
            "email": "person@example.com",
            "password": "strong-password",
            "options": {"data": {"display_name": "Person"}},
        }
    ]
    assert result.session == AuthSession(
        access_token="access",
        refresh_token="refresh",
        email="person@example.com",
    )


def test_signup_explains_supabase_default_email_restriction(monkeypatch) -> None:
    class FakeAuth:
        def sign_up(self, _credentials: dict[str, object]) -> None:
            raise AuthApiError(
                "Email address not authorized",
                429,
                "email_address_not_authorized",
            )

    monkeypatch.setattr(
        "services.auth_service.create_client",
        lambda _url, _key: SimpleNamespace(auth=FakeAuth()),
    )

    with pytest.raises(AuthServiceError, match="default email service") as exc_info:
        SupabaseAuthService(make_settings()).sign_up(
            "new-person@example.com",
            "strong-password",
            "New Person",
        )

    assert "Configure custom SMTP" in str(exc_info.value)


def test_sign_in_rejects_unknown_email_password_pair(monkeypatch) -> None:
    class FakeAuth:
        def sign_in_with_password(self, _credentials: dict[str, str]) -> None:
            raise AuthInvalidCredentialsError("Invalid login credentials")

    monkeypatch.setattr(
        "services.auth_service.create_client",
        lambda _url, _key: SimpleNamespace(auth=FakeAuth()),
    )

    with pytest.raises(InvalidCredentialsError, match="wasn't recognized"):
        SupabaseAuthService(make_settings()).sign_in(
            "person@example.com",
            "incorrect-password",
        )


def test_sign_in_accepts_a_valid_supabase_session(monkeypatch) -> None:
    class FakeAuth:
        def sign_in_with_password(
            self,
            credentials: dict[str, str],
        ) -> SimpleNamespace:
            assert credentials == {
                "email": "person@example.com",
                "password": "correct-password",
            }
            return SimpleNamespace(
                user=SimpleNamespace(email="person@example.com"),
                session=SimpleNamespace(
                    access_token="validated-access-token",
                    refresh_token="refresh-token",
                ),
            )

    monkeypatch.setattr(
        "services.auth_service.create_client",
        lambda _url, _key: SimpleNamespace(auth=FakeAuth()),
    )

    session = SupabaseAuthService(make_settings()).sign_in(
        "Person@Example.com",
        "correct-password",
    )

    assert session == AuthSession(
        access_token="validated-access-token",
        refresh_token="refresh-token",
        email="person@example.com",
    )


def test_session_validation_uses_supabase_user_lookup(monkeypatch) -> None:
    class FakeAuth:
        def get_user(self, jwt: str) -> SimpleNamespace:
            assert jwt == "access-token"
            return SimpleNamespace(user=SimpleNamespace(email="verified@example.com"))

    monkeypatch.setattr(
        "services.auth_service.create_client",
        lambda _url, _key: SimpleNamespace(auth=FakeAuth()),
    )
    session = SupabaseAuthService(make_settings()).validate_session(
        AuthSession(
            access_token="access-token",
            refresh_token="refresh-token",
            email="cached@example.com",
        )
    )

    assert session.email == "verified@example.com"
    assert session.access_token == "access-token"
    assert session.refresh_token == "refresh-token"


def test_sign_out_revokes_only_the_current_provider_session(monkeypatch) -> None:
    calls: list[object] = []

    class FakeAuth:
        def set_session(self, access_token: str, refresh_token: str) -> None:
            calls.append((access_token, refresh_token))

        def sign_out(self, options: dict[str, str]) -> None:
            calls.append(options)

    monkeypatch.setattr(
        "services.auth_service.create_client",
        lambda _url, _key: SimpleNamespace(auth=FakeAuth()),
    )
    SupabaseAuthService(make_settings()).sign_out(
        AuthSession(
            access_token="access-token",
            refresh_token="refresh-token",
            email="person@example.com",
        )
    )

    assert calls == [
        ("access-token", "refresh-token"),
        {"scope": "local"},
    ]


def test_reads_supabase_settings_from_nested_hosted_secrets(monkeypatch) -> None:
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_ANON_KEY", raising=False)
    settings = Settings.from_environment(
        {
            "supabase": {
                "url": "https://hosted-project.supabase.co",
                "anon_key": "hosted-public-key",
            }
        }
    )

    assert settings.supabase_url == "https://hosted-project.supabase.co"
    assert settings.supabase_anon_key == "hosted-public-key"
