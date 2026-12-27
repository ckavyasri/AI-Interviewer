from types import SimpleNamespace
from typing import TypeVar, cast

from groq import Groq
from pydantic import BaseModel

from models.schemas import ResumeAnalysis
from services.groq_service import GroqService, InvalidModelResponseError

ModelT = TypeVar("ModelT", bound=BaseModel)


class FakeCompletions:
    def __init__(self, responses: list[str]) -> None:
        self._responses = iter(responses)
        self.requests: list[dict[str, object]] = []

    def create(self, **kwargs: object) -> SimpleNamespace:
        self.requests.append(kwargs)
        content = next(self._responses)
        return SimpleNamespace(
            choices=[
                SimpleNamespace(
                    message=SimpleNamespace(content=content),
                )
            ]
        )


def make_service(responses: list[str]) -> tuple[GroqService, FakeCompletions]:
    completions = FakeCompletions(responses)
    service = GroqService.__new__(GroqService)
    service._model = "test-model"
    service._client = cast(
        Groq,
        SimpleNamespace(
            chat=SimpleNamespace(completions=completions),
        ),
    )
    return service, completions


def message_content(request: dict[str, object], index: int) -> str:
    messages = request["messages"]
    assert isinstance(messages, list)
    message = messages[index]
    assert isinstance(message, dict)
    content = message["content"]
    assert isinstance(content, str)
    return content


def test_includes_expected_schema_and_retries_with_validation_issues() -> None:
    service, completions = make_service(
        [
            '{"projects": [{"skills": []}]}',
            '{"projects": [{"name": "Portfolio", "summary": "Built an app.", "skills": []}]}',
        ]
    )

    result = service.complete_json(
        "Analyze only supported résumé facts.",
        {"resume_text": "A private résumé"},
        ResumeAnalysis,
    )

    assert result.projects[0].name == "Portfolio"
    assert len(completions.requests) == 2
    assert '"name"' in message_content(completions.requests[0], 0)
    assert "Field required" in message_content(completions.requests[1], 1)
    assert "A private résumé" in message_content(completions.requests[1], 1)


def test_invalid_responses_are_retried_once_then_reported_without_content() -> None:
    service, completions = make_service(["not JSON", "still not JSON"])

    try:
        service.complete_json(
            "Analyze résumé.",
            {"resume_text": "Private text"},
            ResumeAnalysis,
        )
    except InvalidModelResponseError as exc:
        assert "Private text" not in str(exc)
    else:
        raise AssertionError("Invalid model output should be reported.")

    assert len(completions.requests) == 2
