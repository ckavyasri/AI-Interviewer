import pytest
from pydantic import ValidationError

from models.schemas import (
    CategoryEvaluation,
    EvaluationCategory,
    EvaluationResponse,
    FollowUpProposal,
    QuestionDraft,
)


def test_validates_follow_up_and_question_schema() -> None:
    assert FollowUpProposal(should_follow_up=False, question=None)
    assert QuestionDraft(question="How did you approach this project?")


def test_rejects_inconsistent_follow_up_and_scores_outside_range() -> None:
    with pytest.raises(ValidationError):
        FollowUpProposal(should_follow_up=True, question=None)
    with pytest.raises(ValidationError):
        CategoryEvaluation(score=101, evidence="Unsupported score.")


def test_evaluation_requires_all_categories_and_evidence() -> None:
    with pytest.raises(ValidationError):
        EvaluationResponse(category_scores={})
    with pytest.raises(ValidationError):
        CategoryEvaluation(score=70, evidence="")

    complete_scores = {
        category: CategoryEvaluation(
            score=70,
            evidence="Supported by answer text.",
        )
        for category in EvaluationCategory
    }
    assert EvaluationResponse(category_scores=complete_scores)
