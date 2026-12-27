from pathlib import Path

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from config import Settings
from models.schemas import ResumeAnalysis
from models.session import InterviewMode, InterviewSession
from services.auth_service import (
    AuthServiceError,
    AuthSession,
    AuthSessionExpiredError,
    SupabaseAuthService,
)
from services.evaluation_service import EvaluationService
from services.groq_service import GroqService, GroqServiceError, load_prompt
from services.interview_service import InterviewService
from services.video_provider import BeyondPresenceProvider, VideoProviderError
from ui import (
    auth_pages,
    candidate_form,
    landing_page,
    mode_selection,
    results,
    resume_upload,
    sample_demo,
    text_interview,
    video_interview,
)

st.set_page_config(
    page_title="AI Interviewer",
    page_icon=":material/forum:",
    layout="wide",
)


def initialize_state() -> None:
    defaults: dict[str, object] = {
        "app_generation": 0,
        "app_view": "landing",
        "app_access": None,
        "app_demo_active": False,
        "auth_session": None,
        "auth_view": "login",
        "auth_feedback": "",
        "app_step": "candidate",
        "app_candidate_name": "",
        "app_target_role": "",
        "app_resume_text": "",
        "app_resume_analysis": None,
        "app_interview_session": None,
        "app_interview_error": "",
        "app_evaluation_error": "",
        "app_displayed_question": None,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def clear_session() -> None:
    for key in list(st.session_state.keys()):
        if isinstance(key, str) and key.startswith(("answer_", "resume_upload_")):
            del st.session_state[key]
    for key in (
        "app_candidate_name",
        "app_target_role",
        "app_resume_text",
        "app_interview_error",
        "app_evaluation_error",
        "app_displayed_question",
    ):
        st.session_state[key] = (
            None
            if key
            in {
                "app_resume_analysis",
                "app_interview_session",
                "app_displayed_question",
            }
            else ""
        )
    st.session_state["app_resume_analysis"] = None
    st.session_state["app_interview_session"] = None
    st.session_state["app_generation"] += 1
    st.session_state["app_step"] = "candidate"
    for key in (
        "candidate_name_input",
        "candidate_role_input",
        "confirmed_target_role",
        "video_data_consent",
    ):
        if key in st.session_state:
            del st.session_state[key]


def render_dashboard_topbar(
    settings: Settings,
    access: str | None,
    demo_active: bool,
    auth_session: AuthSession | None,
) -> None:
    stylesheet_path = Path(__file__).resolve().parent / "styles" / "dashboard.css"
    st.html(f"<style>{stylesheet_path.read_text(encoding='utf-8')}</style>")
    current_step = st.session_state["app_step"].replace("_", " ").title()
    with st.container(key="dashboard_topbar"):
        brand_column, status_column, home_column, account_column = st.columns(
            [1.8, 1.1, 0.65, 0.9],
            vertical_alignment="center",
        )
        with brand_column:
            st.html(
                '<div class="dashboard-brand">'
                '<span class="dashboard-brand-mark" aria-hidden="true">'
                '<svg viewBox="0 0 24 24" fill="none">'
                '<path d="M12 2.8 13.8 10l7.4 2-7.4 2L12 21.2 10.2 14l-7.4-2 7.4-2L12 2.8Z" '
                'stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/>'
                '<path d="m19 2 .7 2.3L22 5l-2.3.7L19 8l-.7-2.3L16 5l2.3-.7L19 2Z" '
                'fill="currentColor"/></svg></span>'
                "<span><strong>AI Interviewer</strong>"
                "<small>Interview practice</small></span></div>"
            )
        with status_column:
            st.badge(
                f"Step: {current_step}",
                icon=":material/arrow_forward:",
                color="blue",
            )
            if demo_active:
                st.caption("Live demo · temporary session")
        with home_column:
            if st.button(
                "Home",
                key="dashboard_home",
                icon=":material/home:",
                type="tertiary",
                width="stretch",
            ):
                st.session_state["app_view"] = "landing"
                st.rerun()
        with (
            account_column,
            st.popover(
                "Account",
                key="dashboard_account_menu",
                icon=":material/account_circle:",
                width="stretch",
            ),
        ):
            if auth_session is not None:
                st.caption(f"Signed in as {auth_session.email}")
            elif demo_active:
                st.caption("Live demo · interview data is not saved to an account")

            st.button(
                "Clear current session",
                key="dashboard_clear_session",
                icon=":material/delete:",
                on_click=clear_session,
                width="stretch",
            )

            if demo_active and st.button(
                "Exit demo",
                key="auth_exit_demo",
                icon=":material/logout:",
                width="stretch",
            ):
                clear_session()
                st.session_state["app_demo_active"] = False
                if access == "demo":
                    st.session_state["app_access"] = None
                st.session_state["app_view"] = "landing"
                st.rerun()

            if (
                access == "account"
                and auth_session is not None
                and st.button(
                    "Log out",
                    key="auth_logout",
                    icon=":material/logout:",
                    width="stretch",
                )
            ):
                try:
                    SupabaseAuthService(settings).sign_out(auth_session)
                except AuthServiceError as exc:
                    st.error(str(exc))
                else:
                    clear_session()
                    st.session_state["auth_session"] = None
                    st.session_state["app_access"] = None
                    st.session_state["app_view"] = "landing"
                    st.session_state["auth_view"] = "login"
                    st.rerun()


def get_services() -> tuple[GroqService, InterviewService, EvaluationService]:
    settings = get_settings()
    groq_service = GroqService(settings)
    return (
        groq_service,
        InterviewService(
            groq_service,
            main_question_count=settings.main_question_count,
            max_follow_ups=settings.max_follow_ups,
        ),
        EvaluationService(groq_service),
    )


def get_settings() -> Settings:
    try:
        secrets = st.secrets
        return Settings.from_environment(secrets)
    except StreamlitSecretNotFoundError as exc:
        if exc.error_id != "no-secrets-found":
            raise
        return Settings.from_environment()


initialize_state()
settings = get_settings()

app_access = st.session_state["app_access"]
if app_access == "account":
    auth_session = st.session_state["auth_session"]
    if not isinstance(auth_session, AuthSession):
        st.session_state["auth_session"] = None
        st.session_state["app_access"] = None
        st.session_state["app_demo_active"] = False
        st.session_state["app_view"] = "auth"
    else:
        try:
            auth_session = SupabaseAuthService(settings).validate_session(auth_session)
            st.session_state["auth_session"] = auth_session
        except AuthSessionExpiredError:
            st.session_state["auth_session"] = None
            st.session_state["app_access"] = None
            st.session_state["app_demo_active"] = False
            st.session_state["app_view"] = "auth"
            st.session_state["auth_view"] = "login"
            st.session_state["auth_feedback"] = (
                "Your sign-in expired. Please log in again."
            )
        except AuthServiceError as exc:
            st.error(str(exc))
            st.stop()

if st.session_state["app_view"] == "dashboard" and st.session_state[
    "app_access"
] not in {"account", "demo"}:
    st.session_state["app_view"] = "auth"
    st.session_state["auth_view"] = "login"

if st.session_state["app_view"] == "landing":
    landing_action = landing_page.render(
        is_authenticated=st.session_state["app_access"] == "account"
    )
    if landing_action:
        if landing_action == "login":
            st.session_state["auth_view"] = "login"
            st.session_state["app_view"] = "auth"
        elif landing_action == "signup":
            st.session_state["auth_view"] = "signup"
            st.session_state["app_view"] = "auth"
        elif landing_action == "sample_demo":
            st.session_state["app_view"] = "sample_demo"
        elif landing_action == "demo":
            if st.session_state["app_access"] != "account":
                st.session_state["app_access"] = "demo"
            st.session_state["app_demo_active"] = True
            st.session_state["app_view"] = "dashboard"
        elif landing_action == "dashboard":
            if st.session_state["app_access"] in {"account", "demo"}:
                st.session_state["app_view"] = "dashboard"
            else:
                st.session_state["auth_view"] = "login"
                st.session_state["app_view"] = "auth"
        st.rerun()
    st.stop()

if st.session_state["app_view"] == "auth":
    auth_pages.render_auth(
        st.session_state["auth_view"],
        SupabaseAuthService(settings),
    )
    st.stop()

if st.session_state["app_view"] == "sample_demo":
    sample_demo.render()
    st.stop()

session_for_menu = st.session_state["auth_session"]
if not isinstance(session_for_menu, AuthSession):
    session_for_menu = None
render_dashboard_topbar(
    settings,
    st.session_state["app_access"],
    st.session_state["app_demo_active"],
    session_for_menu,
)

step = st.session_state["app_step"]
if step == "candidate":
    candidate = candidate_form.render()
    if candidate:
        st.session_state["app_candidate_name"], st.session_state["app_target_role"] = (
            candidate
        )
        st.session_state["app_step"] = "resume"
        st.rerun()

elif step == "resume":
    resume_text = resume_upload.render(settings.max_upload_mb)
    if resume_text:
        st.session_state["app_resume_text"] = resume_text
        try:
            groq_service, _, _ = get_services()
            with st.spinner("Analysing your resume with Groq..."):
                analysis = groq_service.complete_json(
                    load_prompt("resume_analysis.txt"),
                    {
                        "target_role": st.session_state["app_target_role"],
                        "resume_text": resume_text,
                    },
                    ResumeAnalysis,
                )
            st.session_state["app_resume_analysis"] = analysis
            st.session_state["confirmed_target_role"] = st.session_state[
                "app_target_role"
            ]
            st.session_state["app_step"] = "analysis"
            st.rerun()
        except GroqServiceError as exc:
            st.error(str(exc))
elif step == "analysis":
    analysis = st.session_state["app_resume_analysis"]
    if not isinstance(analysis, ResumeAnalysis):
        st.error("Resume analysis is missing. Upload and analyse your resume again.")
        if st.button("Return to resume upload"):
            st.session_state["app_step"] = "resume"
            st.rerun()
    else:
        st.title("Resume analysis", icon=":material/assignment:")
        st.write(
            analysis.experience_summary
            or "No experience summary was supported by the resume."
        )
        summary_columns = st.columns(3)
        with summary_columns[0]:
            st.subheader("Skills")
            st.write(", ".join(analysis.skills) or "None identified")
        with summary_columns[1]:
            st.subheader("Tools")
            st.write(", ".join(analysis.tools) or "None identified")
        with summary_columns[2]:
            st.subheader("Interview topics")
            st.write(", ".join(analysis.question_topics) or "Role fundamentals")
        st.caption(f"Resume experience level: {analysis.experience_level}")
        st.subheader("Education")
        st.write(", ".join(analysis.education) or "No education details identified")
        if analysis.projects:
            st.subheader("Projects")
            for project in analysis.projects:
                with st.container(border=True):
                    st.markdown(f"**{project.name}**")
                    st.write(project.summary)
                    if project.skills:
                        st.caption(f"Supported skills: {', '.join(project.skills)}")
        with st.form("confirm_role"):
            confirmed_role = st.text_input(
                "Confirm or correct your target role",
                key="confirmed_target_role",
                max_chars=150,
            )
            continue_to_mode = st.form_submit_button(
                "Confirm role and continue",
                type="primary",
                icon=":material/arrow_forward:",
            )
        if continue_to_mode:
            if not confirmed_role.strip():
                st.error("Enter a target role before continuing.")
            else:
                try:
                    if confirmed_role.strip() != st.session_state["app_target_role"]:
                        groq_service, _, _ = get_services()
                        with st.spinner(
                            "Updating resume analysis for the corrected role..."
                        ):
                            analysis = groq_service.complete_json(
                                load_prompt("resume_analysis.txt"),
                                {
                                    "target_role": confirmed_role.strip(),
                                    "resume_text": st.session_state["app_resume_text"],
                                },
                                ResumeAnalysis,
                            )
                        st.session_state["app_resume_analysis"] = analysis
                    st.session_state["app_target_role"] = confirmed_role.strip()
                    st.session_state["app_step"] = "mode"
                    st.rerun()
                except GroqServiceError as exc:
                    st.error(str(exc))

elif step == "mode":
    video_enabled = bool(
        settings.beyond_presence_api_key and settings.beyond_presence_avatar_id
    )
    selected_mode = mode_selection.render(video_enabled=video_enabled)
    if selected_mode:
        try:
            groq_service, interview_service, _ = get_services()
            with st.spinner("Building your interview plan and first question..."):
                session = interview_service.start_session(
                    candidate_name=st.session_state["app_candidate_name"],
                    target_role=st.session_state["app_target_role"],
                    resume_analysis=st.session_state["app_resume_analysis"],
                    mode=InterviewMode(selected_mode),
                )
            if selected_mode == "video":
                with st.spinner("Connecting to Beyond Presence..."):
                    video_session = BeyondPresenceProvider(settings).create_session(
                        session
                    )
                session.video_agent_id = video_session.agent_id
                session.video_agent_url = video_session.agent_url
            st.session_state["app_interview_session"] = session
            st.session_state["app_step"] = "interview"
            st.rerun()
        except (GroqServiceError, VideoProviderError, ValueError) as exc:
            st.error(str(exc))

elif step == "interview":
    session = st.session_state["app_interview_session"]
    if not isinstance(session, InterviewSession):
        st.error("The interview session is missing. Start a new interview.")
        if st.button("Start over"):
            clear_session()
            st.rerun()
    else:
        if st.session_state["app_interview_error"]:
            st.error(st.session_state["app_interview_error"])
            st.session_state["app_interview_error"] = ""
        try:
            _, interview_service, evaluation_service = get_services()
            if session.interview_mode == InterviewMode.VIDEO:
                video_interview.render(
                    session,
                    BeyondPresenceProvider(settings),
                    interview_service,
                    evaluation_service,
                )
            else:
                text_interview.render(session, interview_service, evaluation_service)
        except (GroqServiceError, VideoProviderError) as exc:
            st.error(str(exc))

elif step == "results":
    session = st.session_state["app_interview_session"]
    if not isinstance(session, InterviewSession):
        st.error("There is no completed interview to display.")
        if st.button("Start a new interview"):
            clear_session()
            st.rerun()
    else:
        should_retry = results.render(
            session,
            st.session_state["app_evaluation_error"],
        )
        if should_retry:
            try:
                _, _, evaluation_service = get_services()
                with st.spinner("Evaluating your answers..."):
                    session.evaluation = evaluation_service.evaluate(session)
                st.session_state["app_evaluation_error"] = ""
                st.rerun()
            except GroqServiceError as exc:
                st.session_state["app_evaluation_error"] = str(exc)
                st.rerun()
        if st.button(
            "Start another interview",
            type="primary",
            icon=":material/refresh:",
        ):
            clear_session()
            st.rerun()
