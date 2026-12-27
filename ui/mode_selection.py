import streamlit as st


def render(video_enabled: bool) -> str | None:
    st.title("Choose your interview mode", icon=":material/tune:")
    text_column, video_column = st.columns(2)
    with text_column, st.card("Text interview", icon=":material/chat:"):
        st.write(
            "Read each question and type your answer. No camera or microphone is needed."
        )
        text_selected = st.button(
            "Start text interview",
            key="start_text_interview",
            type="primary",
            width="stretch",
        )
    with video_column, st.card("Video interview", icon=":material/video_call:"):
        st.write(
            "Speak with a Beyond Presence AI avatar. Your answers are transcribed "
            "and sent to the same practice evaluator as text interviews."
        )
        st.caption(
            "The avatar opens in a new browser tab. Allow camera and microphone "
            "access on the Beyond Presence page, then return here to import your transcript."
        )
        st.warning(
            "Beyond Presence processes your call and may retain audio and transcripts "
            "according to your account settings. The transcript is also sent to Groq "
            "for feedback. Clearing this app session does not delete provider-side data."
        )
        video_consent = st.checkbox(
            "I consent to Beyond Presence processing my call and to sending its transcript to Groq for feedback.",
            key="video_data_consent",
            disabled=not video_enabled,
        )
        video_selected = st.button(
            "Start video interview",
            key="start_video_interview",
            width="stretch",
            type="primary",
            disabled=not video_enabled or not video_consent,
        )
        if not video_enabled:
            st.error(
                "Video setup is incomplete. Add BEYOND_PRESENCE_API_KEY and "
                "BEYOND_PRESENCE_AVATAR_ID to your local .env file."
            )

    if video_selected:
        return "video"
    if text_selected:
        return "text"
    return None
