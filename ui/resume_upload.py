import streamlit as st

from services.resume_service import ResumeProcessingError, extract_resume_text


def render(max_upload_mb: int) -> str | None:
    st.title("Upload your resume", icon=":material/description:")
    st.write(
        f"Upload a text-based PDF resume (up to {max_upload_mb:g} MB). "
        "Scanned PDFs are not supported yet."
    )
    st.caption(
        "When you analyse it, the extracted resume text is sent to Groq for this session."
    )
    uploaded_file = st.file_uploader(
        "Resume PDF",
        type=["pdf"],
        key=f"resume_upload_{st.session_state['app_generation']}",
        max_upload_size=max_upload_mb,
        help="The file is processed for this interview and is not stored permanently.",
    )
    if uploaded_file is None:
        return None

    if st.button("Analyse resume", type="primary", icon=":material/auto_awesome:"):
        try:
            return extract_resume_text(
                uploaded_file.getvalue(),
                uploaded_file.name,
                max_upload_mb,
            )
        except ResumeProcessingError as exc:
            st.error(str(exc))
    return None
