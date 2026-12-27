import streamlit as st


def render() -> tuple[str, str] | None:
    st.title("Practise interviews with confidence", icon=":material/forum:")
    st.write(
        "Get a role-specific practice interview based on your resume, then receive "
        "clear, evidence-based feedback."
    )
    st.caption(
        "Your resume and answers stay in this browser session and are not saved to a database."
    )

    with st.form("candidate_details", border=True):
        name = st.text_input("Your name", key="candidate_name_input", max_chars=100)
        role = st.text_input(
            "Target job role",
            key="candidate_role_input",
            max_chars=150,
            placeholder="For example, Python developer",
        )
        submitted = st.form_submit_button(
            "Continue", type="primary", icon=":material/arrow_forward:"
        )

    if not submitted:
        return None
    if not name.strip() or not role.strip():
        st.error("Enter your name and target job role to continue.")
        return None
    return name.strip(), role.strip()
