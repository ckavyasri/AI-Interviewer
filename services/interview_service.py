from models.schemas import (
    FollowUpProposal,
    InterviewPlan,
    QuestionDraft,
    QuestionTopic,
    ResumeAnalysis,
)
from models.session import (
    AnswerSource,
    InterviewMode,
    InterviewQuestion,
    InterviewSession,
    InterviewTurn,
    SessionStatus,
)
from services.groq_service import GroqService, InvalidModelResponseError, load_prompt


class InterviewStateError(ValueError):
    pass


class InterviewService:
    def __init__(
        self,
        groq_service: GroqService,
        main_question_count: int = 5,
        max_follow_ups: int = 2,
    ) -> None:
        self._groq = groq_service
        self._main_question_count = main_question_count
        self._max_follow_ups = max_follow_ups

    @property
    def max_follow_ups(self) -> int:
        return self._max_follow_ups

    def start_session(
        self,
        candidate_name: str,
        target_role: str,
        resume_analysis: ResumeAnalysis,
        mode: InterviewMode,
    ) -> InterviewSession:
        plan = self._groq.complete_json(
            load_prompt("interview_plan.txt"),
            {
                "target_role": target_role,
                "resume_analysis": resume_analysis.model_dump(mode="json"),
                "main_question_count": self._main_question_count,
            },
            InterviewPlan,
        )
        if len(plan.topics) != self._main_question_count:
            raise InvalidModelResponseError(
                "The interview plan did not match the requested question count. Please retry."
            )
        categories = {
            topic.category for topic in plan.topics[: self._main_question_count]
        }
        if len(categories) < min(3, self._main_question_count):
            raise InvalidModelResponseError(
                "The interview plan did not include a suitable mix of question types. Please retry."
            )

        session = InterviewSession(
            candidate_name=candidate_name,
            target_role=target_role,
            interview_mode=mode,
            resume_analysis=resume_analysis,
            plan=plan,
        )
        session.pending_question = self._generate_main_question(session)
        if mode == InterviewMode.VIDEO:
            first_question = session.pending_question
            if first_question is None:
                raise InvalidModelResponseError(
                    "The video interview plan did not include a first question."
                )
            session.video_questions.append(first_question)
            for topic in plan.topics[1:]:
                session.video_questions.append(
                    self._generate_question(session, topic, follow_up=False)
                )
        return session

    @staticmethod
    def import_video_transcript(
        session: InterviewSession,
        transcript: list[tuple[str, str]],
    ) -> int:
        if session.interview_mode != InterviewMode.VIDEO:
            raise InterviewStateError(
                "A video transcript can only be imported into a video interview."
            )
        if session.turns:
            raise InterviewStateError(
                "This video transcript has already been imported."
            )
        if not session.video_questions:
            raise InterviewStateError(
                "This video session does not have a prepared question plan."
            )

        imported_turns = 0
        for question, answer in transcript[: len(session.video_questions)]:
            normalized_question = question.strip()
            normalized_answer = answer.strip()
            if not normalized_question or not normalized_answer:
                continue
            planned_question = session.video_questions[imported_turns]
            session.turns.append(
                InterviewTurn(
                    question_id=planned_question.question_id,
                    question=normalized_question,
                    answer_text=normalized_answer,
                    answer_source=AnswerSource.TRANSCRIPT,
                    category=planned_question.category,
                )
            )
            imported_turns += 1

        if imported_turns == 0:
            raise InterviewStateError(
                "The completed Beyond Presence conversation did not contain any answer transcripts."
            )

        session.main_question_index = imported_turns
        session.pending_question = None
        session.status = SessionStatus.COMPLETED
        return imported_turns

    def submit_answer(
        self,
        session: InterviewSession,
        question_id: int,
        answer_text: str = "",
        source: AnswerSource = AnswerSource.TYPED,
        skipped: bool = False,
    ) -> InterviewTurn:
        question = session.pending_question
        if session.status != SessionStatus.IN_PROGRESS or question is None:
            raise InterviewStateError(
                "There is no unanswered question in this session."
            )
        if question.question_id != question_id:
            raise InterviewStateError(
                "This answer was already submitted or belongs to another question."
            )
        normalized_answer = answer_text.strip()
        if not skipped and not normalized_answer:
            raise InterviewStateError(
                "Enter an answer or explicitly skip this question."
            )

        turn = InterviewTurn(
            question_id=question.question_id,
            question=question.question,
            answer_text="" if skipped else normalized_answer,
            answer_source=source,
            category=question.category,
            follow_up=question.follow_up,
            skipped=skipped,
        )
        session.turns.append(turn)
        if not question.follow_up:
            session.main_question_index += 1
        session.pending_question = None
        return turn

    def advance(self, session: InterviewSession) -> InterviewQuestion | None:
        if session.status != SessionStatus.IN_PROGRESS:
            raise InterviewStateError("This interview is already complete.")
        if session.pending_question is not None:
            return session.pending_question
        if not session.turns:
            raise InterviewStateError(
                "Submit or skip the current question before continuing."
            )

        last_turn = session.turns[-1]
        if not last_turn.skipped and session.follow_ups_asked < self._max_follow_ups:
            proposal = self._groq.complete_json(
                load_prompt("follow_up.txt"),
                {
                    "target_role": session.target_role,
                    "resume_analysis": session.resume_analysis.model_dump(mode="json"),
                    "question": last_turn.question,
                    "answer": last_turn.answer_text,
                    "previous_questions": [turn.question for turn in session.turns],
                },
                FollowUpProposal,
            )
            if proposal.should_follow_up and proposal.question:
                question_text = proposal.question.strip()
                if self._is_repeated(session, question_text):
                    raise InvalidModelResponseError(
                        "Groq generated a repeated follow-up question. Please retry."
                    )
                question = InterviewQuestion(
                    question_id=session.next_question_id,
                    question=question_text,
                    category=last_turn.category,
                    follow_up=True,
                )
                session.next_question_id += 1
                session.follow_ups_asked += 1
                session.pending_question = question
                return question

        if session.main_question_index >= min(
            self._main_question_count, len(session.plan.topics)
        ):
            session.status = SessionStatus.COMPLETED
            return None

        session.pending_question = self._generate_main_question(session)
        return session.pending_question

    def finish_early(self, session: InterviewSession) -> None:
        if session.status != SessionStatus.IN_PROGRESS:
            raise InterviewStateError("This interview is already complete.")
        session.pending_question = None
        session.status = SessionStatus.COMPLETED

    def _generate_main_question(self, session: InterviewSession) -> InterviewQuestion:
        topic = session.plan.topics[session.main_question_index]
        return self._generate_question(session, topic, follow_up=False)

    def _generate_question(
        self,
        session: InterviewSession,
        topic: QuestionTopic,
        follow_up: bool,
    ) -> InterviewQuestion:
        for attempt in range(2):
            draft = self._groq.complete_json(
                load_prompt("question_generation.txt"),
                {
                    "target_role": session.target_role,
                    "resume_analysis": session.resume_analysis.model_dump(mode="json"),
                    "topic": topic.model_dump(mode="json"),
                    "previous_questions": [
                        *[turn.question for turn in session.turns],
                        *[question.question for question in session.video_questions],
                    ],
                    "pending_question": (
                        session.pending_question.question
                        if session.pending_question
                        else None
                    ),
                },
                QuestionDraft,
            )
            question_text = draft.question.strip()
            if not self._is_repeated(
                session,
                question_text,
                [question.question for question in session.video_questions],
            ):
                question = InterviewQuestion(
                    question_id=session.next_question_id,
                    question=question_text,
                    category=topic.category,
                    follow_up=follow_up,
                )
                session.next_question_id += 1
                return question
            if attempt == 1:
                raise InvalidModelResponseError(
                    "Groq generated a repeated question. Please retry."
                )
        raise InvalidModelResponseError("Groq could not generate a new question.")

    @staticmethod
    def _is_repeated(
        session: InterviewSession,
        question: str,
        additional_questions: list[str] | None = None,
    ) -> bool:
        known_questions = [turn.question for turn in session.turns]
        if additional_questions:
            known_questions.extend(additional_questions)
        if session.pending_question is not None:
            known_questions.append(session.pending_question.question)
        normalized = " ".join(question.casefold().split())
        return any(
            normalized == " ".join(existing.casefold().split())
            for existing in known_questions
        )
