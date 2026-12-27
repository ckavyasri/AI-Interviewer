import streamlit as st


def render() -> None:
    st.title("Sample interview report", icon=":material/analytics:")
    st.warning(
        "Illustrative walkthrough only. This sample uses no resume, provider calls, "
        "or real candidate data."
    )
    st.caption("Sample candidate · Python developer · Text interview")

    score_column, performance_column = st.columns([0.8, 1.2])
    with score_column, st.container(border=True):
        st.caption("ILLUSTRATIVE SCORE")
        st.metric("Interview performance", "82 / 100")
        st.progress(0.82, text="Good performance · sample only")
        st.write(
            "A practice score is a guide for improvement, not a hiring prediction."
        )
    with performance_column, st.container(border=True):
        st.subheader("Sample feedback")
        st.write("**Strength:** Explains technical concepts clearly and stays focused.")
        st.write(
            "**Opportunity:** Support explanations with concrete examples and outcomes."
        )
        st.write(
            "**Next step:** Practice structuring answers with context, action, and result."
        )

    skills_column, project_column = st.columns(2)
    with skills_column, st.container(border=True):
        st.subheader("Example skills to explore")
        st.markdown("- SQL optimization\n- Model deployment\n- API integration")
        st.caption("These sample skills are not based on a real resume.")
    with project_column, st.container(border=True):
        st.subheader("Example project")
        st.write("**AI-powered resume analyzer**")
        st.write(
            "Build a small application that extracts resume details and identifies relevant technical skills."
        )
        st.caption("Illustrative recommendation")

    left_column, right_column = st.columns(2)
    with left_column:
        if st.button(
            "Try the live interview",
            key="sample_demo_live",
            type="primary",
            width="stretch",
        ):
            st.session_state["app_access"] = "demo"
            st.session_state["app_demo_active"] = True
            st.session_state["app_view"] = "dashboard"
            st.rerun()
    with right_column:
        if st.button(
            "Back to landing page",
            key="sample_demo_home",
            width="stretch",
        ):
            st.session_state["app_view"] = "landing"
            st.rerun()
