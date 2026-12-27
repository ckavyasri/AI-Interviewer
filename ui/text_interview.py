import streamlit as st

from models.session import InterviewSession
from services.evaluation_service import EvaluationService
from services.interview_service import InterviewService
from ui.interview_controls import render as render_controls


def render(
    session: InterviewSession,
    interview_service: InterviewService,
    evaluation_service: EvaluationService,
) -> None:
    st.title("Text interview", icon=":material/chat:")
    st.caption(f"Practising for {session.target_role}")
    render_controls(session, interview_service, evaluation_service)
