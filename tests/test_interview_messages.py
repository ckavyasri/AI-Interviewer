from ui import interview_messages


def test_candidate_message_escapes_untrusted_answer(monkeypatch) -> None:
    rendered: list[str] = []
    monkeypatch.setattr(interview_messages.st, "html", rendered.append)

    interview_messages.render_candidate_message("<script>alert('x')</script>")

    assert len(rendered) == 1
    assert "&lt;script&gt;" in rendered[0]
    assert "<script>" not in rendered[0]


def test_interviewer_message_uses_priya_avatar_and_name(monkeypatch) -> None:
    rendered: list[str] = []
    monkeypatch.setattr(interview_messages.st, "html", rendered.append)

    interview_messages.render_interviewer_message("Tell me about your experience.")

    assert len(rendered) == 1
    assert "Priya" in rendered[0]
    assert 'aria-label="Priya, your AI interviewer"' in rendered[0]
    assert "Tell me about your experience." in rendered[0]
