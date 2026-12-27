import time

import streamlit as st

from models.session import AnswerSource, InterviewSession, SessionStatus
from services.evaluation_service import EvaluationService
from services.groq_service import GroqServiceError
from services.interview_service import InterviewService
from ui import interview_messages


def render(
    session: InterviewSession,
    interview_service: InterviewService,
    evaluation_service: EvaluationService,
) -> None:
    if session.status == SessionStatus.COMPLETED:
        st.info("This interview is complete. Review the results when they are ready.")
        return

    question = session.pending_question
    if question is None:
        st.info("Your previous answer is saved. Continue when you are ready.")
        if st.button(
            "Continue interview", type="primary", icon=":material/arrow_forward:"
        ):
            _advance(session, interview_service, evaluation_service)
        _finish_button(session, interview_service, evaluation_service)
        return

    main_total = len(session.plan.topics)
    question_number = min(session.main_question_index + 1, main_total)
    if question.follow_up:
        st.caption(
            f"Follow-up question · {session.follow_ups_asked} of "
            f"{interview_service.max_follow_ups} available"
        )
    else:
        st.progress(
            min(session.main_question_index / main_total, 1.0),
            text=f"Question {question_number} of {main_total}",
        )
    with st.container(key="interview_conversation"):
        interview_messages.render_history(session.turns)
        displayed_question = (session.session_id, question.question_id)
        if st.session_state.get("app_displayed_question") != displayed_question:
            typing_placeholder = st.empty()
            with typing_placeholder.container():
                interview_messages.render_typing_indicator()
            time.sleep(1.4)
            typing_placeholder.empty()
            st.session_state["app_displayed_question"] = displayed_question
        interview_messages.render_interviewer_message(
            question.question,
            "Follow-up question" if question.follow_up else "AI interviewer",
        )

    with st.form(f"answer_form_{session.session_id}_{question.question_id}"):
        answer = st.text_area(
            "Your answer",
            key=f"answer_{session.session_id}_{question.question_id}",
            height=180,
            max_chars=10000,
            placeholder="Take a moment to structure your answer...",
        )
        submitted = st.form_submit_button(
            "Submit answer",
            type="primary",
            icon=":material/send:",
        )
    if submitted:
        try:
            interview_service.submit_answer(
                session,
                question.question_id,
                answer,
                source=AnswerSource.TYPED,
            )
        except ValueError as exc:
            st.error(str(exc))
            return
        _advance(session, interview_service, evaluation_service)
        return

    left, right = st.columns(2)
    with left:
        if st.button(
            "Skip question",
            key=f"skip_{session.session_id}_{question.question_id}",
            help="A skipped question is recorded explicitly and is not scored.",
        ):
            interview_service.submit_answer(
                session,
                question.question_id,
                source=AnswerSource.TYPED,
                skipped=True,
            )
            _advance(session, interview_service, evaluation_service)
    with right:
        _finish_button(session, interview_service, evaluation_service)


def _advance(
    session: InterviewSession,
    interview_service: InterviewService,
    evaluation_service: EvaluationService,
) -> None:
    try:
        with st.spinner("Preparing the next question..."):
            next_question = interview_service.advance(session)
    except GroqServiceError as exc:
        st.session_state["app_interview_error"] = (
            f"{exc} Your answer is saved; retry below or finish the interview."
        )
        st.rerun()

    if next_question is None:
        _evaluate(session, evaluation_service)
    st.rerun()


def _finish_button(
    session: InterviewSession,
    interview_service: InterviewService,
    evaluation_service: EvaluationService,
) -> None:
    if st.button(
        "Finish interview",
        key=f"finish_{session.session_id}_{session.pending_question.question_id if session.pending_question else 'next'}",
        help="You can finish early. The report will be labelled partial when appropriate.",
    ):
        interview_service.finish_early(session)
        _evaluate(session, evaluation_service)
        st.rerun()


def _evaluate(
    session: InterviewSession,
    evaluation_service: EvaluationService,
) -> None:
    st.session_state["app_step"] = "results"
    try:
        with st.spinner("Evaluating your answers..."):
            session.evaluation = evaluation_service.evaluate(session)
        st.session_state["app_evaluation_error"] = ""
    except GroqServiceError as exc:
        st.session_state["app_evaluation_error"] = str(exc)
