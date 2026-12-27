import pandas as pd
import streamlit as st

from models.session import InterviewSession
from services.evaluation_service import WEIGHTS


def render(session: InterviewSession, evaluation_error: str = "") -> bool:
    st.title("Your practice report", icon=":material/analytics:")
    if session.is_partial:
        st.warning("Partial interview · the report uses the answers you submitted.")
    else:
        st.success("Interview complete")

    st.caption(
        f"{session.candidate_name} · {session.target_role} · "
        f"{session.interview_mode.value.title()} interview"
    )
    evaluation = session.evaluation
    if evaluation is None:
        if evaluation_error:
            st.error(evaluation_error)
        return st.button(
            "Retry evaluation",
            type="primary",
            icon=":material/refresh:",
        )

    if evaluation.overall_score is None:
        st.metric("Overall practice score", "Not enough evidence")
    else:
        st.metric("Overall practice score", f"{evaluation.overall_score} / 100")
    st.write(evaluation.summary)

    score_rows = []
    for category, weight in WEIGHTS.items():
        result = evaluation.category_scores[category]
        score_rows.append(
            {
                "Category": category.value.replace("_", " ").title(),
                "Weight": f"{weight:.0%}",
                "Score": (
                    f"{result.score}/100"
                    if result.score is not None
                    else "Insufficient evidence"
                ),
                "Evidence": result.evidence or result.insufficient_reason or "",
            }
        )
    st.dataframe(
        pd.DataFrame(score_rows),
        hide_index=True,
        width="stretch",
        alt="Practice scores and evidence across the five interview rubric categories",
    )

    strengths_column, improvements_column = st.columns(2)
    with strengths_column:
        st.subheader("Strengths")
        if evaluation.strengths:
            for strength in evaluation.strengths:
                st.markdown(f"- {strength}")
        else:
            st.write("No strengths could be assessed from the submitted answers.")
    with improvements_column:
        st.subheader("Areas to improve")
        if evaluation.improvements:
            for improvement in evaluation.improvements:
                st.markdown(f"- {improvement}")
        else:
            st.write("No improvement areas were generated.")

    if evaluation.suggestions:
        st.subheader("Actionable next steps")
        for suggestion in evaluation.suggestions:
            st.markdown(f"- {suggestion}")

    st.info(
        "This score is for interview practice only. It is not a hiring prediction "
        "or an assessment of your employability."
    )
    return False
