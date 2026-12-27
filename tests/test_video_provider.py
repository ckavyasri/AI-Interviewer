import json
from io import BytesIO
from urllib.request import Request

import pytest

from config import Settings
from models.schemas import (
    InterviewPlan,
    QuestionCategory,
    QuestionTopic,
    ResumeAnalysis,
)
from models.session import (
    InterviewMode,
    InterviewQuestion,
    InterviewSession,
)
from services.video_provider import (
    BeyondPresenceProvider,
    VideoProviderConfigurationError,
    VideoSessionNotCompletedError,
)


def make_settings(
    api_key: str = "test-api-key",
    avatar_id: str = "test-avatar-id",
) -> Settings:
    return Settings(
        groq_api_key="",
        groq_model="",
        app_env="test",
        max_upload_mb=5,
        main_question_count=2,
        max_follow_ups=0,
        beyond_presence_api_key=api_key,
        beyond_presence_avatar_id=avatar_id,
    )


def make_session() -> InterviewSession:
    return InterviewSession(
        candidate_name="Alex",
        target_role="Python developer",
        interview_mode=InterviewMode.VIDEO,
        resume_analysis=ResumeAnalysis(skills=["Python"]),
        plan=InterviewPlan(
            topics=[
                QuestionTopic(
                    category=QuestionCategory.ROLE_KNOWLEDGE,
                    topic="Python fundamentals",
                    objective="Assess Python knowledge.",
                )
            ]
        ),
        video_questions=[
            InterviewQuestion(
                question_id=1,
                question="How do you manage dependencies in Python?",
                category=QuestionCategory.ROLE_KNOWLEDGE,
            )
        ],
    )


def test_requires_api_key_and_avatar_id() -> None:
    with pytest.raises(
        VideoProviderConfigurationError, match="BEYOND_PRESENCE_API_KEY"
    ):
        BeyondPresenceProvider(make_settings(api_key=""))
    with pytest.raises(
        VideoProviderConfigurationError, match="BEYOND_PRESENCE_AVATAR_ID"
    ):
        BeyondPresenceProvider(make_settings(avatar_id=""))


def test_creates_agent_with_the_prepared_question_plan(monkeypatch) -> None:
    requests: list[Request] = []

    def fake_urlopen(request: Request, timeout: int) -> BytesIO:
        assert timeout == 20
        requests.append(request)
        return BytesIO(b'{"id":"agent-123"}')

    monkeypatch.setattr("services.video_provider.urlopen", fake_urlopen)
    provider = BeyondPresenceProvider(make_settings())

    video_session = provider.create_session(make_session())

    request_body = requests[0].data
    assert isinstance(request_body, bytes)
    body = json.loads(request_body)
    assert requests[0].full_url == "https://api.bey.dev/v1/agents"
    assert requests[0].get_method() == "POST"
    assert requests[0].get_header("X-api-key") == "test-api-key"
    assert body["avatar_id"] == "test-avatar-id"
    assert body["greeting"] == "How do you manage dependencies in Python?"
    assert "How do you manage dependencies in Python?" in body["system_prompt"]
    assert "resume_analysis" not in body["system_prompt"]
    assert video_session.agent_id == "agent-123"
    assert video_session.agent_url == "https://bey.chat/agent-123"


def test_imports_completed_transcript_pairs_from_documented_endpoints(
    monkeypatch,
) -> None:
    responses = iter(
        [
            b'{"data":[{"id":"call-1","agent_id":"agent-123","status":{"type":"completed"}}],"has_more":false}',
            b'[{"sender":"ai","message":"What is your approach?"},{"sender":"user","message":"I break it down."}]',
        ]
    )
    requested_urls: list[str] = []

    def fake_urlopen(request: Request, timeout: int) -> BytesIO:
        assert timeout == 20
        requested_urls.append(request.full_url)
        return BytesIO(next(responses))

    monkeypatch.setattr("services.video_provider.urlopen", fake_urlopen)
    provider = BeyondPresenceProvider(make_settings())

    transcript = provider.completed_transcript("agent-123")

    assert requested_urls == [
        "https://api.bey.dev/v1/conversations?limit=50",
        "https://api.bey.dev/v1/conversations/call-1/messages",
    ]
    assert [(item.question, item.answer) for item in transcript] == [
        ("What is your approach?", "I break it down.")
    ]


def test_searches_conversation_pages_for_the_agent(monkeypatch) -> None:
    responses = iter(
        [
            b'{"data":[],"has_more":true,"next_cursor":"page-2"}',
            b'{"data":[{"id":"call-1","agent_id":"agent-123","status":{"type":"completed"}}],"has_more":false}',
            b'[{"sender":"ai","message":"What is your approach?"},{"sender":"user","message":"I break it down."}]',
        ]
    )
    requested_urls: list[str] = []

    def fake_urlopen(request: Request, timeout: int) -> BytesIO:
        assert timeout == 20
        requested_urls.append(request.full_url)
        return BytesIO(next(responses))

    monkeypatch.setattr("services.video_provider.urlopen", fake_urlopen)
    provider = BeyondPresenceProvider(make_settings())

    provider.completed_transcript("agent-123")

    assert requested_urls[:2] == [
        "https://api.bey.dev/v1/conversations?limit=50",
        "https://api.bey.dev/v1/conversations?limit=50&cursor=page-2",
    ]


def test_does_not_import_transcript_before_call_is_completed(monkeypatch) -> None:
    def fake_urlopen(request: Request, timeout: int) -> BytesIO:
        assert request.full_url == "https://api.bey.dev/v1/conversations?limit=50"
        assert timeout == 20
        return BytesIO(
            b'{"data":[{"id":"call-1","agent_id":"agent-123","status":{"type":"ongoing"}}],"has_more":false}'
        )

    monkeypatch.setattr("services.video_provider.urlopen", fake_urlopen)
    provider = BeyondPresenceProvider(make_settings())

    with pytest.raises(VideoSessionNotCompletedError, match="still in progress"):
        provider.completed_transcript("agent-123")


def test_transcript_pairing_ignores_unprompted_user_text_and_unanswered_questions() -> (
    None
):
    messages = [
        {"sender": "user", "message": "Can you hear me?"},
        {"sender": "ai", "message": "Tell me about your project."},
        {"sender": "user", "message": "I built an API."},
        {"sender": "user", "message": "It used Python."},
        {"sender": "ai", "message": "How did you test it?"},
    ]

    pairs = BeyondPresenceProvider._pair_messages(messages)

    assert [(pair.question, pair.answer) for pair in pairs] == [
        ("Tell me about your project.", "I built an API. It used Python.")
    ]
