from pathlib import Path

from streamlit.testing.v1 import AppTest


def test_candidate_details_advance_to_resume_upload() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    app = AppTest.from_file(app_path, default_timeout=15).run()
    assert not app.exception

    app.button(key="landing_hero_demo").click().run()
    assert not app.exception

    app.text_input(key="candidate_name_input").set_value("Alex")
    app.text_input(key="candidate_role_input").set_value("Python developer")
    app.form_submit_button[0].click().run()

    assert not app.exception
    assert any(title.value == "Upload your résumé" for title in app.title)
    assert app.file_uploader[0].label == "Résumé PDF"
