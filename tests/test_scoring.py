from models.schemas import CategoryEvaluation, EvaluationCategory
from services.evaluation_service import calculate_weighted_score


def test_calculates_weighted_score() -> None:
    scores = {
        EvaluationCategory.ROLE_KNOWLEDGE: CategoryEvaluation(
            score=80, evidence="Accurate."
        ),
        EvaluationCategory.PROBLEM_SOLVING: CategoryEvaluation(
            score=75, evidence="Clear steps."
        ),
        EvaluationCategory.COMMUNICATION: CategoryEvaluation(
            score=82, evidence="Structured."
        ),
        EvaluationCategory.RESUME_RELEVANCE: CategoryEvaluation(
            score=76, evidence="Relevant."
        ),
        EvaluationCategory.COMPLETENESS: CategoryEvaluation(
            score=72, evidence="Complete."
        ),
    }
    assert calculate_weighted_score(scores) == 78


def test_renormalizes_weights_when_evidence_is_insufficient() -> None:
    scores = {
        EvaluationCategory.ROLE_KNOWLEDGE: CategoryEvaluation(
            score=None,
            insufficient_reason="No relevant response.",
        ),
        EvaluationCategory.PROBLEM_SOLVING: CategoryEvaluation(
            score=80,
            evidence="Explained a valid approach.",
        ),
    }
    assert calculate_weighted_score(scores) == 80


def test_returns_no_score_when_all_categories_are_unassessable() -> None:
    scores = {
        category: CategoryEvaluation(
            score=None,
            insufficient_reason="No answers.",
        )
        for category in EvaluationCategory
    }
    assert calculate_weighted_score(scores) is None
