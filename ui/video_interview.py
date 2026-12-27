import streamlit as st

from models.session import InterviewMode, InterviewSession
from services.evaluation_service import EvaluationService
from services.groq_service import GroqServiceError
from services.interview_service import InterviewService
from services.video_provider import BeyondPresenceProvider, VideoProviderError


def render(
    session: InterviewSession,
    provider: BeyondPresenceProvider,
    interview_service: InterviewService,
    evaluation_service: EvaluationService,
) -> None:
    st.title("Video interview", icon=":material/video_call:")
    st.write(f"Practising for **{session.target_role}**")
    st.progress(
        min(len(session.turns) / max(len(session.video_questions), 1), 1.0),
        text=f"{len(session.turns)} of {len(session.video_questions)} answers imported",
    )
    st.info(
        "Open the avatar in a separate tab. When you finish or end early, return here "
        "and import the completed conversation transcript."
    )
    if session.video_agent_url is None:
        st.error(
            "The Beyond Presence interview link is missing. Start a new video interview."
        )
        return

    st.link_button(
        "Open Beyond Presence avatar",
        session.video_agent_url,
        type="primary",
        icon=":material/open_in_new:",
        width="stretch",
    )
    st.caption(
        "Transcript import depends on your Beyond Presence retention settings. "
        "Accounts with Zero Data Retention may not provide a transcript to import."
    )
    st.subheader("Planned questions")
    for index, question in enumerate(session.video_questions, start=1):
        st.markdown(f"{index}. {question.question}")

    if not session.turns and st.button(
        "Import completed transcript and view feedback",
        key=f"import_video_transcript_{session.session_id}",
        icon=":material/download:",
    ):
        if session.video_agent_id is None:
            st.error("The Beyond Presence agent ID is missing.")
            return
        try:
            with st.spinner("Retrieving the completed Beyond Presence transcript..."):
                transcript = provider.completed_transcript(session.video_agent_id)
                interview_service.import_video_transcript(
                    session,
                    [(item.question, item.answer) for item in transcript],
                )
        except (VideoProviderError, ValueError) as exc:
            st.error(str(exc))
            return

        st.session_state["app_step"] = "results"
        try:
            with st.spinner(
                "Evaluating your transcript with the shared practice rubric..."
            ):
                session.evaluation = evaluation_service.evaluate(session)
            st.session_state["app_evaluation_error"] = ""
        except GroqServiceError as exc:
            st.session_state["app_evaluation_error"] = str(exc)
        st.rerun()

    if not session.turns and st.button(
        "Switch to text interview",
        key=f"switch_to_text_{session.session_id}",
        icon=":material/swap_horiz:",
        help="Keep your saved answers and continue using typed responses.",
    ):
        session.interview_mode = InterviewMode.TEXT
        session.video_questions = []
        st.session_state["app_step"] = "interview"
        st.rerun()
