import json
from pathlib import Path
from typing import TypeVar

from groq import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    Groq,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

from config import Settings

ModelT = TypeVar("ModelT", bound=BaseModel)
PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"


class GroqServiceError(RuntimeError):
    pass


class GroqConfigurationError(GroqServiceError):
    pass


class GroqRateLimitError(GroqServiceError):
    pass


class InvalidModelResponseError(GroqServiceError):
    pass


def load_prompt(name: str) -> str:
    prompt_path = PROMPT_DIR / name
    return prompt_path.read_text(encoding="utf-8")


class GroqService:
    def __init__(self, settings: Settings) -> None:
        if not settings.groq_api_key:
            raise GroqConfigurationError(
                "GROQ_API_KEY is missing. Add it to your local .env file."
            )
        if not settings.groq_model:
            raise GroqConfigurationError(
                "GROQ_MODEL is missing. Set a model currently available to your Groq account."
            )
        self._model = settings.groq_model
        self._client = Groq(
            api_key=settings.groq_api_key,
            timeout=30.0,
            max_retries=2,
        )

    def complete_json(
        self,
        system_prompt: str,
        payload: dict[str, object],
        response_model: type[ModelT],
    ) -> ModelT:
        user_content = json.dumps(payload, ensure_ascii=False)
        schema_instructions = (
            f"{system_prompt}\n\n"
            "Return a JSON object that conforms exactly to this JSON Schema. "
            "Include every required field and do not add fields not listed by the schema.\n"
            f"{json.dumps(response_model.model_json_schema(), ensure_ascii=False)}"
        )
        validation_hint = ""
        for attempt in range(2):
            try:
                response = self._client.chat.completions.create(
                    model=self._model,
                    messages=[
                        {"role": "system", "content": schema_instructions},
                        {
                            "role": "user",
                            "content": (f"{user_content}{validation_hint}"),
                        },
                    ],
                    response_format={"type": "json_object"},
                )
            except RateLimitError as exc:
                raise GroqRateLimitError(
                    "Groq rate limit reached. Your session is preserved; please retry shortly."
                ) from exc
            except APITimeoutError as exc:
                raise GroqServiceError(
                    "Groq did not respond before the timeout. Your session is preserved; please retry."
                ) from exc
            except APIConnectionError as exc:
                raise GroqServiceError(
                    "Could not connect to Groq. Check your connection and retry."
                ) from exc
            except APIStatusError as exc:
                raise GroqServiceError(
                    "Groq could not complete the request. Check your model and API configuration."
                ) from exc

            content = response.choices[0].message.content if response.choices else None
            try:
                if not content:
                    raise ValueError("The model returned an empty response.")
                return response_model.model_validate_json(content)
            except (ValidationError, ValueError) as exc:
                if attempt == 1:
                    raise InvalidModelResponseError(
                        "Groq returned a response that did not match the required format. Please retry."
                    ) from exc
                if isinstance(exc, ValidationError):
                    issues = [
                        {
                            "path": error["loc"],
                            "problem": error["msg"],
                            "type": error["type"],
                        }
                        for error in exc.errors(include_input=False)[:5]
                    ]
                    validation_hint = (
                        "\nThe previous response failed validation. Correct these "
                        "schema issues and return only a valid JSON object: "
                        f"{json.dumps(issues, ensure_ascii=False)}"
                    )
                else:
                    validation_hint = (
                        "\nThe previous response was empty or not valid JSON. "
                        "Return only a valid JSON object matching the required schema."
                    )

        raise InvalidModelResponseError(
            "Groq did not return a valid structured response."
        )
