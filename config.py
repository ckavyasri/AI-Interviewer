import os
from collections.abc import Mapping
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Settings:
    groq_api_key: str
    groq_model: str
    app_env: str
    max_upload_mb: int
    main_question_count: int
    max_follow_ups: int
    beyond_presence_api_key: str
    beyond_presence_avatar_id: str
    supabase_url: str = ""
    supabase_anon_key: str = ""

    @classmethod
    def from_environment(
        cls,
        secrets: Mapping[str, object] | None = None,
    ) -> "Settings":
        def get_setting(name: str) -> str:
            environment_value = os.getenv(name, "").strip()
            if environment_value:
                return environment_value
            if secrets is None:
                return ""
            direct_value = secrets.get(name, secrets.get(name.lower(), ""))
            if direct_value:
                return str(direct_value).strip()
            section = secrets.get(name.split("_", 1)[0].lower())
            if isinstance(section, Mapping):
                suffix = name.split("_", 1)[1] if "_" in name else name
                return str(section.get(suffix.lower(), "")).strip()
            return ""

        settings = cls(
            groq_api_key=get_setting("GROQ_API_KEY"),
            groq_model=get_setting("GROQ_MODEL"),
            app_env=get_setting("APP_ENV") or "development",
            max_upload_mb=int(get_setting("MAX_UPLOAD_MB") or "5"),
            main_question_count=int(get_setting("MAIN_QUESTION_COUNT") or "5"),
            max_follow_ups=int(get_setting("MAX_FOLLOW_UPS") or "2"),
            beyond_presence_api_key=get_setting("BEYOND_PRESENCE_API_KEY"),
            beyond_presence_avatar_id=get_setting("BEYOND_PRESENCE_AVATAR_ID"),
            supabase_url=get_setting("SUPABASE_URL"),
            supabase_anon_key=get_setting("SUPABASE_ANON_KEY"),
        )
        if settings.max_upload_mb <= 0:
            raise ValueError("MAX_UPLOAD_MB must be greater than zero.")
        if settings.main_question_count < 1:
            raise ValueError("MAIN_QUESTION_COUNT must be at least 1.")
        if settings.max_follow_ups < 0:
            raise ValueError("MAX_FOLLOW_UPS cannot be negative.")
        return settings
