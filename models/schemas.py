from enum import Enum
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class QuestionCategory(str, Enum):
    ROLE_KNOWLEDGE = "role_knowledge"
    RESUME_PROJECT = "resume_project"
    SCENARIO = "scenario"
    BEHAVIOURAL = "behavioural"


class EvaluationCategory(str, Enum):
    ROLE_KNOWLEDGE = "role_knowledge"
    PROBLEM_SOLVING = "problem_solving"
    COMMUNICATION = "communication"
    RESUME_RELEVANCE = "resume_relevance"
    COMPLETENESS = "completeness"


class ResumeProject(StrictModel):
    name: str
    summary: str
    skills: list[str] = Field(default_factory=list)


class ResumeAnalysis(StrictModel):
    skills: list[str] = Field(default_factory=list)
    tools: list[str] = Field(default_factory=list)
    projects: list[ResumeProject] = Field(default_factory=list)
    education: list[str] = Field(default_factory=list)
    experience_summary: str = ""
    experience_level: str = "Not stated"
    question_topics: list[str] = Field(default_factory=list)


class QuestionTopic(StrictModel):
    category: QuestionCategory
    topic: str
    objective: str


class InterviewPlan(StrictModel):
    topics: list[QuestionTopic] = Field(min_length=1)


class QuestionDraft(StrictModel):
    question: str = Field(min_length=8, max_length=500)


class FollowUpProposal(StrictModel):
    should_follow_up: bool
    question: str | None = None

    @model_validator(mode="after")
    def validate_question(self) -> Self:
        if self.should_follow_up and not self.question:
            raise ValueError("A follow-up question is required when enabled.")
        if not self.should_follow_up and self.question is not None:
            raise ValueError("A question must be null when follow-up is disabled.")
        return self


class CategoryEvaluation(StrictModel):
    score: int | None = Field(default=None, ge=0, le=100)
    evidence: str = ""
    insufficient_reason: str | None = None

    @model_validator(mode="after")
    def validate_evidence(self) -> Self:
        if self.score is None and not self.insufficient_reason:
            raise ValueError("Explain why evidence is insufficient when score is null.")
        if self.score is not None and not self.evidence:
            raise ValueError("Provide evidence for every scored category.")
        return self


class EvaluationResponse(StrictModel):
    category_scores: dict[EvaluationCategory, CategoryEvaluation]

    @model_validator(mode="after")
    def validate_categories(self) -> Self:
        missing = set(EvaluationCategory) - set(self.category_scores)
        if missing:
            names = ", ".join(sorted(category.value for category in missing))
            raise ValueError(f"Missing evaluation categories: {names}")
        return self


class FeedbackResponse(StrictModel):
    strengths: list[str] = Field(default_factory=list)
    improvements: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    summary: str
