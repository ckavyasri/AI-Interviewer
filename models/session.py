from datetime import UTC, datetime
from enum import Enum
from uuid import uuid4

from pydantic import Field

from models.schemas import (
    CategoryEvaluation,
    EvaluationCategory,
    InterviewPlan,
    QuestionCategory,
    ResumeAnalysis,
    StrictModel,
)


class InterviewMode(str, Enum):
    TEXT = "text"
    VIDEO = "video"


class AnswerSource(str, Enum):
    TYPED = "typed"
    TRANSCRIPT = "transcript"


class SessionStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"


class InterviewQuestion(StrictModel):
    question_id: int
    question: str
    category: QuestionCategory
    follow_up: bool = False


class InterviewTurn(StrictModel):
    question_id: int
    question: str
    answer_text: str
    answer_source: AnswerSource
    category: QuestionCategory
    follow_up: bool = False
    skipped: bool = False


class EvaluationReport(StrictModel):
    category_scores: dict[EvaluationCategory, CategoryEvaluation]
    overall_score: int | None = Field(default=None, ge=0, le=100)
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    summary: str


class InterviewSession(StrictModel):
    session_id: str = Field(default_factory=lambda: str(uuid4()))
    candidate_name: str
    target_role: str
    interview_mode: InterviewMode
    resume_analysis: ResumeAnalysis
    plan: InterviewPlan
    turns: list[InterviewTurn] = Field(default_factory=list)
    pending_question: InterviewQuestion | None = None
    main_question_index: int = 0
    next_question_id: int = 1
    follow_ups_asked: int = 0
    status: SessionStatus = SessionStatus.IN_PROGRESS
    evaluation: EvaluationReport | None = None
    video_agent_id: str | None = None
    video_agent_url: str | None = None
    video_questions: list[InterviewQuestion] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @property
    def answered_main_questions(self) -> int:
        return sum(not turn.follow_up and not turn.skipped for turn in self.turns)

    @property
    def is_partial(self) -> bool:
        return self.answered_main_questions < len(self.plan.topics)
