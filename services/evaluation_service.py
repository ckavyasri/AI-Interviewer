from models.schemas import (
    CategoryEvaluation,
    EvaluationCategory,
    EvaluationResponse,
    FeedbackResponse,
)
from models.session import EvaluationReport, InterviewSession
from services.groq_service import GroqService, load_prompt

WEIGHTS: dict[EvaluationCategory, float] = {
    EvaluationCategory.ROLE_KNOWLEDGE: 0.30,
    EvaluationCategory.PROBLEM_SOLVING: 0.25,
    EvaluationCategory.COMMUNICATION: 0.20,
    EvaluationCategory.RESUME_RELEVANCE: 0.15,
    EvaluationCategory.COMPLETENESS: 0.10,
}


def calculate_weighted_score(
    category_scores: dict[EvaluationCategory, CategoryEvaluation],
) -> int | None:
    available = [
        (WEIGHTS[category], evaluation.score)
        for category, evaluation in category_scores.items()
        if category in WEIGHTS and evaluation.score is not None
    ]
    total_weight = sum(weight for weight, _ in available)
    if total_weight == 0:
        return None
    weighted_total = sum(
        weight * score for weight, score in available if score is not None
    )
    return round(weighted_total / total_weight)


class EvaluationService:
    def __init__(self, groq_service: GroqService) -> None:
        self._groq = groq_service

    def evaluate(self, session: InterviewSession) -> EvaluationReport:
        answered_turns = [turn for turn in session.turns if not turn.skipped]
        if not answered_turns:
            categories = {
                category: CategoryEvaluation(
                    score=None,
                    evidence="",
                    insufficient_reason="No answer transcript was submitted.",
                )
                for category in EvaluationCategory
            }
            return EvaluationReport(
                category_scores=categories,
                overall_score=None,
                summary="There is not enough answer evidence to calculate a practice score.",
            )

        evaluation = self._groq.complete_json(
            load_prompt("evaluation.txt"),
            {
                "target_role": session.target_role,
                "resume_analysis": session.resume_analysis.model_dump(mode="json"),
                "question_answers": [
                    {
                        "question": turn.question,
                        "answer_transcript": turn.answer_text,
                        "question_category": turn.category.value,
                        "follow_up": turn.follow_up,
                    }
                    for turn in answered_turns
                ],
                "rubric_weights": {
                    category.value: weight for category, weight in WEIGHTS.items()
                },
            },
            EvaluationResponse,
        )
        feedback = self._groq.complete_json(
            load_prompt("feedback.txt"),
            {
                "target_role": session.target_role,
                "category_scores": {
                    category.value: score.model_dump()
                    for category, score in evaluation.category_scores.items()
                },
                "answered_questions": len(answered_turns),
            },
            FeedbackResponse,
        )
        return EvaluationReport(
            category_scores=evaluation.category_scores,
            overall_score=calculate_weighted_score(evaluation.category_scores),
            strengths=feedback.strengths,
            improvements=feedback.improvements,
            suggestions=feedback.suggestions,
            summary=feedback.summary,
        )
