from html import escape

import streamlit as st

from models.session import InterviewTurn

_PRIYA_AVATAR = """
<svg class="priya-avatar" viewBox="0 0 64 64" role="img"
     aria-label="Priya, your AI interviewer">
  <title>Priya, your AI interviewer</title>
  <circle cx="32" cy="32" r="32" fill="#eaf2ff"/>
  <path d="M8 64c1-12 9-19 20-21h8c11 2 19 9 20 21" fill="#5278d8"/>
  <path d="M26 39h12v10H26z" fill="#dba57f"/>
  <path d="M18 29c0-14 6-22 15-22 12 0 17 9 15 24l-2 12H19z"
        fill="#26324b"/>
  <ellipse cx="32" cy="28" rx="12" ry="15" fill="#efbd98"/>
  <path d="M20 27c1-11 6-17 14-17 7 0 12 5 13 12-5-1-9-4-12-8-3 5-8 9-15 10z"
        fill="#26324b"/>
  <path d="M26.5 29.5h.1m10.8 0h.1" stroke="#34405a" stroke-width="2.2"
        stroke-linecap="round"/>
  <path d="M29 36c2 2 4 2 6 0" fill="none" stroke="#a45e54"
        stroke-width="1.5" stroke-linecap="round"/>
  <path d="M24 47l8 7 8-7" fill="none" stroke="#dbeafe" stroke-width="2"/>
</svg>
"""


def render_interviewer_message(message: str, context: str = "AI interviewer") -> None:
    safe_message = escape(message).replace("\n", "<br>")
    st.html(
        '<div class="interview-message interviewer-message">'
        f'<div class="interview-avatar">{_PRIYA_AVATAR}</div>'
        '<div class="interview-message-content">'
        f'<div class="interview-message-author">Priya '
        f"<span>{escape(context)}</span></div>"
        f'<div class="interview-message-bubble">{safe_message}</div>'
        "</div></div>"
    )


def render_candidate_message(message: str) -> None:
    safe_message = escape(message).replace("\n", "<br>")
    st.html(
        '<div class="interview-message candidate-message">'
        '<div class="interview-message-content">'
        '<div class="interview-message-author">You</div>'
        f'<div class="interview-message-bubble">{safe_message}</div>'
        "</div></div>"
    )


def render_typing_indicator() -> None:
    st.html(
        '<div class="interview-message interviewer-message" role="status" '
        'aria-live="polite">'
        f'<div class="interview-avatar">{_PRIYA_AVATAR}</div>'
        '<div class="interview-message-content">'
        '<div class="interview-message-author">Priya '
        "<span>AI interviewer</span></div>"
        '<div class="interview-message-bubble typing-bubble">'
        "<span>Priya is typing</span>"
        '<span class="typing-dots" aria-hidden="true">'
        "<i></i><i></i><i></i></span></div>"
        "</div></div>"
    )


def render_history(turns: list[InterviewTurn]) -> None:
    for turn in turns:
        render_interviewer_message(
            turn.question,
            "Follow-up question" if turn.follow_up else "AI interviewer",
        )
        render_candidate_message(
            "Skipped this question." if turn.skipped else turn.answer_text
        )
