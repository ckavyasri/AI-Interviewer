from pathlib import Path

import streamlit as st

_ICON_PATHS = {
    "sparkles": (
        '<path d="m12 3 1.9 5.8L20 11l-6.1 2.2L12 19l-1.9-5.8L4 11l6.1-2.2L12 3Z"/>'
        '<path d="m19 14 1.1 2.9L23 18l-2.9 1.1L19 22l-1.1-2.9L15 18l2.9-1.1L19 14Z"/>'
    ),
    "video": (
        '<rect x="3" y="6" width="13" height="12" rx="2"/>'
        '<path d="m16 10 5-3v10l-5-3"/>'
    ),
    "message": (
        '<path d="M21 11.5a8.4 8.4 0 0 1-.9 3.8 8.5 8.5 0 0 1-7.6 4.7 8.4 8.4 0 0 1-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 0 1-.9-3.8 8.5 8.5 0 0 1 4.7-7.6 8.4 8.4 0 0 1 3.8-.9h.5a8.5 8.5 0 0 1 8 8v.5Z"/>'
    ),
    "chart": ('<path d="M3 3v18h18"/><path d="m19 9-5 5-4-4-5 5"/>'),
    "target": (
        '<circle cx="12" cy="12" r="9"/>'
        '<circle cx="12" cy="12" r="5"/>'
        '<circle cx="12" cy="12" r="1"/>'
    ),
    "clock": ('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>'),
    "file": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/>'
        '<path d="M14 2v6h6M8 13h8M8 17h8"/>'
    ),
    "check": ('<path d="m5 12 4 4L19 6"/><circle cx="12" cy="12" r="10"/>'),
    "mic": (
        '<rect x="9" y="2" width="6" height="12" rx="3"/>'
        '<path d="M5 10a7 7 0 0 0 14 0M12 17v5m-4 0h8"/>'
    ),
    "lightbulb": (
        '<path d="M9 18h6m-5 4h4m-2-20a7 7 0 0 0-4 12.7c.6.4 1 1 1 1.8V17h6v-.5c0-.8.4-1.4 1-1.8A7 7 0 0 0 12 2Z"/>'
    ),
    "briefcase": (
        '<rect x="3" y="7" width="18" height="14" rx="2"/>'
        '<path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2m-13 5h18m-11 0v2h4v-2"/>'
    ),
    "help": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M9.5 9a2.6 2.6 0 1 1 4.5 1.8c-1 .9-2 1.2-2 2.7"/>'
        '<path d="M12 17h.01"/>'
    ),
}

_FEATURES = (
    (
        "sparkles",
        "AI-powered mock interviews",
        "Experience realistic interview conversations with an AI interviewer designed to help you practice answering job-related questions.",
        "Practice with confidence.",
    ),
    (
        "video",
        "Choose your interview style",
        "Practice through a video-based or text-based interview experience, depending on your comfort and preference.",
        "Your choice. Your pace.",
    ),
    (
        "chart",
        "Detailed performance scorecard",
        "Get an overall interview score, individual answer evaluations, and meaningful feedback that highlights your strengths and weaknesses.",
        "Know where you stand.",
    ),
    (
        "target",
        "Discover what to improve next",
        "Identify missing skills in your resume and receive one personalized project recommendation to strengthen your profile.",
        "Turn feedback into action.",
    ),
)

_STEPS = (
    (
        "01",
        "Tell us about yourself",
        "Enter your name and the job role you're preparing for.",
        "briefcase",
    ),
    (
        "02",
        "Share your resume",
        "Upload your resume in PDF format so the AI can understand your background, experience, and technical skills.",
        "file",
    ),
    (
        "03",
        "Pick your interview mode",
        "Choose between a video interview and a text-based interview.",
        "message",
    ),
    (
        "04",
        "Meet your AI interviewer",
        "Answer relevant interview questions and experience a realistic mock interview.",
        "mic",
    ),
    (
        "05",
        "Understand your performance",
        "Receive your overall score, answer-by-answer feedback, missing resume skills, and one recommended project to build next.",
        "chart",
    ),
)

_FAQS = (
    (
        "What is AI Interviewer?",
        "AI Interviewer is an AI-powered mock interview application that helps students and job seekers practice interviews and receive personalized performance feedback.",
    ),
    (
        "How long does an interview take?",
        "Each mock interview is designed to take approximately five minutes.",
    ),
    (
        "Can I choose between video and text interviews?",
        "Yes. You can choose either video-based or text-based interview mode.",
    ),
    (
        "Do I need to upload my resume?",
        "Yes. Uploading your resume helps the application understand your skills and background and generate relevant interview insights.",
    ),
    (
        "What will I receive after the interview?",
        "You will receive an overall performance score, feedback on individual answers, missing skills identified from your resume, and one recommended project to build next.",
    ),
    (
        "Is this application suitable for freshers?",
        "Absolutely. It is designed with students, fresh graduates, and aspiring professionals in mind.",
    ),
)


def _icon(name: str, class_name: str = "") -> str:
    return (
        f'<svg class="landing-icon {class_name}" '
        f'xmlns="http://www.w3.org/2000/svg" width="24" height="24" '
        f'viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        f"{_ICON_PATHS[name]}</svg>"
    )


def _render_html(content: str) -> None:
    st.html(content)


def _render_header(is_authenticated: bool) -> str | None:
    with st.container(key="landing_header"):
        logo_column, links_column, button_column = st.columns(
            [1.4, 3.4, 1.65],
            vertical_alignment="center",
        )
        with logo_column:
            _render_html(
                f'<a class="landing-brand" href="#top" aria-label="AI Interviewer home">'
                f'<span class="landing-brand-mark">{_icon("sparkles")}</span>'
                "<span>AI Interviewer</span></a>"
            )
        with links_column:
            _render_html(
                '<nav class="landing-nav-links" aria-label="Landing page sections">'
                '<a href="#features">Features</a>'
                '<a href="#how-it-works">How it works</a>'
                '<a href="#benefits">Benefits</a>'
                '<a href="#faq">FAQ</a></nav>'
            )
        with button_column:
            if is_authenticated:
                if st.button(
                    "Go to dashboard →",
                    key="landing_header_dashboard",
                    type="primary",
                    width="stretch",
                    wrap=True,
                ):
                    return "dashboard"
            else:
                login_column, signup_column = st.columns(2)
                with login_column:
                    if st.button(
                        "Log in",
                        key="landing_header_login",
                        width="stretch",
                    ):
                        return "login"
                with signup_column:
                    if st.button(
                        "Sign up",
                        key="landing_header_signup",
                        type="primary",
                        width="stretch",
                    ):
                        return "signup"
    return None


def _render_hero() -> str | None:
    left_column, right_column = st.columns([1.05, 0.95], gap="large")
    with left_column:
        _render_html(
            '<section class="landing-hero-copy" id="top">'
            '<p class="landing-eyebrow">AI-powered interview preparation</p>'
            "<h1>Your next opportunity starts with <span>one interview.</span></h1>"
            '<p class="landing-lede">Practice real-world job interviews with your personal AI interviewer. '
            "Get instant feedback, discover your skill gaps, and know exactly what to improve before your next opportunity.</p>"
            '<p class="landing-trust">'
            f"{_icon('check')} Built for students, fresh graduates, and aspiring professionals."
            "</p></section>"
        )
        primary_column, demo_column, secondary_column = st.columns([1.1, 0.8, 1])
        with primary_column:
            if st.button(
                "Start mock interview →",
                key="landing_hero_dashboard",
                type="primary",
                width="stretch",
                wrap=True,
            ):
                return "dashboard"
        with demo_column:
            if st.button(
                "Try Demo",
                key="landing_hero_demo",
                type="secondary",
                width="stretch",
                wrap=True,
                icon=":material/play_arrow:",
            ):
                return "demo"
        with secondary_column:
            _render_html(
                '<a class="landing-button landing-button-secondary" '
                'href="#how-it-works">Explore how it works</a>'
            )
    with right_column:
        _render_html(
            f'<div class="interview-preview" role="group" aria-label="Illustrative AI interview interface preview">'
            '<div class="preview-topline"><span class="preview-brand">'
            f'<span class="preview-brand-icon">{_icon("sparkles")}</span>'
            'Practice room</span><span class="preview-live"><i></i> Preview</span></div>'
            '<div class="preview-session-row"><div class="preview-person">'
            '<div class="preview-avatar">AI</div><div><strong>AI Interviewer</strong>'
            "<span>Interview in progress</span></div></div>"
            '<span class="preview-timer">04:32</span></div>'
            '<div class="preview-question-label">YOUR QUESTION</div>'
            '<p class="preview-question">“Can you tell me about yourself and your technical background?”</p>'
            '<div class="preview-waveform" aria-hidden="true">'
            + "".join(
                f'<span style="--bar:{height}px"></span>'
                for height in (
                    12,
                    19,
                    28,
                    16,
                    34,
                    22,
                    40,
                    18,
                    30,
                    14,
                    35,
                    20,
                    11,
                    27,
                    17,
                    32,
                    15,
                    24,
                    12,
                    20,
                    10,
                )
            )
            + "</div>"
            '<div class="preview-response"><span class="response-dot"></span>'
            '<span>Your response appears here</span><span class="response-state">Ready</span></div>'
            '<div class="preview-progress-label"><span>Interview progress</span><span>2 of 5</span></div>'
            '<div class="preview-progress"><span></span></div>'
            '<p class="preview-disclaimer">Illustrative preview — not a live interview</p></div>'
            '<div class="floating-score"><div class="floating-score-icon">'
            f"{_icon('chart')}</div><div><span>Interview performance · sample</span>"
            "<strong>82<span>/100</span></strong><small><i></i> Strong performance</small></div>"
            '<span class="score-trend">+12%</span></div>'
        )
    return None


def _render_value_strip() -> None:
    highlights = (
        ("clock", "5-minute mock interviews", "Practice without lengthy commitments."),
        (
            "sparkles",
            "AI-powered feedback",
            "Understand what went well and what to improve.",
        ),
        ("file", "Resume-based insights", "Discover skills to strengthen."),
        ("target", "Personalized next steps", "Get a project idea for your profile."),
    )
    items = "".join(
        '<article class="value-item">'
        f'<span class="landing-icon-box">{_icon(icon)}</span>'
        f"<div><h3>{title}</h3><p>{description}</p></div></article>"
        for icon, title, description in highlights
    )
    _render_html(f'<div class="landing-value-strip">{items}</div>')


def _render_features() -> None:
    cards = "".join(
        '<article class="feature-card">'
        f'<span class="landing-icon-box">{_icon(icon)}</span>'
        f"<h3>{title}</h3><p>{description}</p>"
        f'<span class="feature-highlight">{highlight}</span></article>'
        for icon, title, description, highlight in _FEATURES
    )
    _render_html(
        '<section class="landing-section landing-features" id="features">'
        '<div class="landing-section-inner">'
        '<div class="landing-section-heading">'
        '<span class="landing-eyebrow">A clearer way to prepare</span>'
        "<h2>Everything you need to interview better.</h2>"
        "<p>More than just interview practice. Get actionable insights to become job-ready.</p>"
        "</div>"
        f'<div class="feature-grid">{cards}</div></div></section>'
    )


def _render_steps() -> None:
    items = "".join(
        '<article class="process-step">'
        f'<span class="step-icon">{_icon(icon)}</span>'
        f'<span class="step-number">{number}</span>'
        f"<h3>{title}</h3><p>{description}</p></article>"
        for number, title, description, icon in _STEPS
    )
    _render_html(
        '<section class="landing-section landing-steps" id="how-it-works">'
        '<div class="landing-section-inner">'
        '<div class="landing-section-heading">'
        '<span class="landing-eyebrow">Simple by design</span>'
        "<h2>From resume to interview-ready in 5 simple steps.</h2>"
        "<p>A straightforward experience designed to help you understand your interview readiness.</p>"
        "</div>"
        f'<div class="process-grid">{items}</div></div></section>'
    )


def _render_scorecard() -> None:
    feedback_cards = (
        '<article class="insight-card"><span class="insight-icon">'
        f'{_icon("message")}</span><div><span class="insight-label">Answer feedback</span>'
        "<h3>Explain supervised vs. unsupervised learning.</h3>"
        "<p>Good conceptual understanding. Add a practical example to make your answer stronger.</p>"
        "</div></article>"
        '<article class="insight-card"><span class="insight-icon">'
        f'{_icon("target")}</span><div><span class="insight-label">Skills to strengthen</span>'
        '<div class="skill-tags"><span>SQL optimization</span><span>Model deployment</span>'
        "<span>API integration</span></div>"
        "<p>Example skills to explore based on your resume and interview practice.</p>"
        "</div></article>"
        '<article class="insight-card"><span class="insight-icon">'
        f'{_icon("lightbulb")}</span><div><span class="insight-label">Recommended next step</span>'
        "<h3>AI-powered resume analyzer</h3>"
        "<p>Build a small app that extracts resume details and identifies relevant technical skills.</p>"
        "</div></article>"
    )
    dimensions = (
        ("Technical knowledge", 85),
        ("Communication", 78),
        ("Answer relevance", 83),
    )
    bars = "".join(
        '<div class="score-dimension"><div><span>'
        f"{label}</span><strong>{score}%</strong></div>"
        f'<div class="score-bar"><span style="width:{score}%"></span></div></div>'
        for label, score in dimensions
    )
    _render_html(
        '<section class="landing-section landing-scorecard" id="scorecard">'
        '<div class="landing-section-inner">'
        '<div class="landing-section-heading">'
        '<span class="landing-eyebrow">Feedback that moves you forward</span>'
        "<h2>Don't just practice. Understand your performance.</h2>"
        "<p>Every interview ends with insights that help you improve your next attempt.</p>"
        "</div>"
        '<div class="scorecard-layout"><article class="score-overview">'
        '<div class="score-overview-heading"><div><span class="insight-label">Illustrative sample</span>'
        "<h3>Interview performance</h3></div>"
        '<span class="score-status">Good performance</span></div>'
        '<div class="score-ring" style="--score:82" role="img" aria-label="Illustrative practice score of 82 out of 100">'
        "<div><strong>82</strong><span>/100</span></div></div>"
        '<p class="score-note">Sample values — not a real interview result</p>'
        f'<div class="score-dimensions">{bars}</div></article>'
        f'<div class="score-insights">{feedback_cards}</div></div>'
        "</div></section>"
    )


def _render_benefits() -> None:
    benefits = (
        (
            "target",
            "Personalized practice",
            "Prepare for the job role you actually want instead of practicing random interview questions.",
        ),
        (
            "chart",
            "Clear improvement areas",
            "Understand your answer quality and identify the skills you need to strengthen.",
        ),
        (
            "lightbulb",
            "Actionable career guidance",
            "Get a project recommendation that helps turn identified skill gaps into practical learning.",
        ),
    )
    cards = "".join(
        '<article class="benefit-item">'
        f'<span class="landing-icon-box">{_icon(icon)}</span>'
        f"<h3>{title}</h3><p>{description}</p></article>"
        for icon, title, description in benefits
    )
    _render_html(
        '<section class="landing-section landing-benefits" id="benefits">'
        '<div class="landing-section-inner">'
        '<div class="landing-section-heading">'
        '<span class="landing-eyebrow">Why AI Interviewer</span>'
        "<h2>Practice smarter. Improve faster.</h2>"
        "<p>Traditional interview preparation often leaves you wondering what to improve. "
        "AI Interviewer gives you clear, actionable direction.</p></div>"
        f'<div class="benefit-grid">{cards}</div></div></section>'
    )


def _render_faq() -> None:
    items = "".join(
        "<details><summary>"
        f'<span class="faq-question-icon">{_icon("help")}</span>'
        f"{question}</summary><p>{answer}</p></details>"
        for question, answer in _FAQS
    )
    _render_html(
        '<section class="landing-section landing-faq" id="faq">'
        '<div class="landing-section-inner">'
        '<div class="landing-section-heading">'
        '<span class="landing-eyebrow">Good to know</span>'
        "<h2>Frequently asked questions</h2>"
        "<p>Everything you need to feel ready before your first practice session.</p>"
        "</div>"
        f'<div class="faq-list">{items}</div></div></section>'
    )


def render(is_authenticated: bool = False) -> str | None:
    stylesheet = (
        Path(__file__).resolve().parent.parent / "styles" / "landing.css"
    ).read_text(encoding="utf-8")
    st.html(f"<style>{stylesheet}</style>")
    with st.container(key="landing_root"):
        header_action = _render_header(is_authenticated)
        if header_action:
            return header_action
        with st.container(key="landing_hero"):
            hero_action = _render_hero()
            if hero_action:
                return hero_action
        _render_value_strip()
        _render_features()
        _render_steps()
        _render_scorecard()
        _render_benefits()
        with st.container(key="landing_final_cta"):
            _render_html(
                '<section class="final-cta">'
                '<span class="landing-eyebrow">Your next step</span>'
                "<h2>Your next interview could be your best one.</h2>"
                "<p>Take five minutes to understand your strengths, identify your gaps, "
                "and become more confident about your next opportunity.</p>"
                "</section>"
            )
            dashboard_column, sample_column = st.columns(2)
            with dashboard_column:
                if st.button(
                    "Start your free mock interview →",
                    key="landing_final_dashboard",
                    type="primary",
                    width="stretch",
                    wrap=True,
                ):
                    return "dashboard"
            with sample_column:
                if st.button(
                    "View sample walkthrough",
                    key="landing_final_sample",
                    type="secondary",
                    width="stretch",
                    wrap=True,
                ):
                    return "sample_demo"
            _render_html(
                '<p class="cta-footnote">No complicated setup. Just your resume and a willingness to improve.</p>'
            )
        _render_faq()
        with st.container(key="landing_footer"):
            logo_column, links_column, dashboard_column = st.columns(
                [1.7, 2.5, 1.5],
                vertical_alignment="center",
            )
            with logo_column:
                _render_html(
                    f'<div class="landing-brand footer-brand">'
                    f'<span class="landing-brand-mark">{_icon("sparkles")}</span>'
                    "<span>AI Interviewer</span></div>"
                    '<p class="footer-description">Helping students and aspiring professionals '
                    "prepare smarter for their next career opportunity.</p>"
                )
            with links_column:
                _render_html(
                    '<nav class="footer-links" aria-label="Footer navigation">'
                    '<a href="#top">Home</a><a href="#features">Features</a>'
                    '<a href="#how-it-works">How it works</a><a href="#faq">FAQ</a></nav>'
                )
            with dashboard_column:
                if st.button(
                    "Go to Dashboard →",
                    key="landing_footer_dashboard",
                    type="secondary",
                    width="stretch",
                    wrap=True,
                ):
                    return "dashboard"
            _render_html(
                '<div class="footer-bottom"><span>© 2026 AI Interviewer. Built to help you grow with confidence.</span>'
                '<a href="#top">Back to top ↑</a></div>'
            )
    return None
