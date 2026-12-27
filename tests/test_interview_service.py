from typing import TypeVar

import pytest
from pydantic import BaseModel

from models.schemas import (
    FollowUpProposal,
    InterviewPlan,
    QuestionCategory,
    QuestionDraft,
    QuestionTopic,
    ResumeAnalysis,
)
from models.session import (
    AnswerSource,
    InterviewMode,
    InterviewSession,
    SessionStatus,
)
from services.groq_service import GroqService
from services.interview_service import InterviewService, InterviewStateError

ModelT = TypeVar("ModelT", bound=BaseModel)


class FakeGroq(GroqService):
    def __init__(self) -> None:
        self.question_number = 0

    def complete_json(
        self,
        system_prompt: str,
        payload: dict[str, object],
        response_model: type[ModelT],
    ) -> ModelT:
        if response_model is InterviewPlan:
            response = InterviewPlan(
                topics=[
                    QuestionTopic(
                        category=category,
                        topic=f"Topic {index}",
                        objective="Understand the candidate's approach.",
                    )
                    for index, category in enumerate(
                        [
                            QuestionCategory.ROLE_KNOWLEDGE,
                            QuestionCategory.RESUME_PROJECT,
                            QuestionCategory.SCENARIO,
                        ]
                    )
                ]
            )
        elif response_model is QuestionDraft:
            self.question_number += 1
            response = QuestionDraft(
                question=f"Explain your approach to topic {self.question_number}?"
            )
        elif response_model is FollowUpProposal:
            response = FollowUpProposal(should_follow_up=False, question=None)
        else:
            raise AssertionError(f"Unexpected response model: {response_model}")
        return response_model.model_validate(response.model_dump())


def make_session(
    mode: InterviewMode = InterviewMode.TEXT,
) -> tuple[InterviewSession, InterviewService]:
    service = InterviewService(FakeGroq(), main_question_count=3, max_follow_ups=2)
    session = service.start_session(
        "Alex",
        "Python developer",
        ResumeAnalysis(skills=["Python"]),
        mode,
    )
    return session, service


def test_questions_progress_in_order_and_duplicate_answers_are_rejected() -> None:
    session, service = make_session()
    first = session.pending_question
    assert first is not None
    service.submit_answer(
        session, first.question_id, "I would profile the application."
    )
    with pytest.raises(InterviewStateError, match="no unanswered question"):
        service.submit_answer(session, first.question_id, "Duplicate answer")

    second = service.advance(session)
    assert second is not None
    assert second.question_id == first.question_id + 1
    assert len(session.turns) == 1
    assert session.turns[0].answer_source == AnswerSource.TYPED


def test_video_transcript_uses_the_same_turn_shape() -> None:
    session, service = make_session(InterviewMode.VIDEO)
    question = session.pending_question
    assert question is not None
    service.submit_answer(
        session,
        question.question_id,
        "I would profile the application.",
        source=AnswerSource.TRANSCRIPT,
    )
    turn = session.turns[0]
    assert turn.question == question.question
    assert turn.answer_text == "I would profile the application."
    assert turn.answer_source == AnswerSource.TRANSCRIPT


def test_video_interview_prepares_all_questions_and_imports_transcript() -> None:
    session, service = make_session(InterviewMode.VIDEO)
    assert len(session.video_questions) == 3
    assert [question.question_id for question in session.video_questions] == [1, 2, 3]

    imported_count = service.import_video_transcript(
        session,
        [
            ("Provider question 1?", "First answer."),
            ("Provider question 2?", "Second answer."),
        ],
    )

    assert imported_count == 2
    assert session.turns[0].question == "Provider question 1?"
    assert session.turns[0].category == session.video_questions[0].category
    assert session.turns[0].answer_source == AnswerSource.TRANSCRIPT
    assert session.turns[1].answer_text == "Second answer."
    assert session.is_partial
    assert session.status == SessionStatus.COMPLETED


def test_empty_answers_must_be_explicitly_skipped() -> None:
    session, service = make_session()
    question = session.pending_question
    assert question is not None
    with pytest.raises(InterviewStateError, match="Enter an answer"):
        service.submit_answer(session, question.question_id, "  ")
    service.submit_answer(session, question.question_id, skipped=True)
    assert session.turns[0].skipped


def test_complete_text_interview_finishes_with_all_main_answers() -> None:
    session, service = make_session()
    for question_number in range(3):
        question = session.pending_question
        assert question is not None
        service.submit_answer(
            session,
            question.question_id,
            f"Answer to question {question_number + 1}.",
        )
        next_question = service.advance(session)

    assert next_question is None
    assert session.status == SessionStatus.COMPLETED
    assert session.answered_main_questions == 3
    assert not session.is_partial
