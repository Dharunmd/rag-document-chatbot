"""Exercise the actual Streamlit entry point without model downloads or API keys."""
from streamlit.testing.v1 import AppTest

from src.workspace import Mode


def test_load_search_and_clear_comparison_demo(monkeypatch):
    import config

    monkeypatch.setattr(config, "GROQ_API_KEY", None)
    app = AppTest.from_file("app.py").run()
    assert not app.exception
    next(b for b in app.button if b.label == "Load comparison demo").click().run()
    assert not app.exception
    assert any("april_pilot.txt" in c.value for c in app.text)
    assert app.metric[0].value == "5"

    app.selectbox[0].select("may_rollout.txt").run()
    app.chat_input[0].set_value("When does the rollout launch?").run()
    assert not app.exception
    assert any("May 6" in item.value for item in app.text)
    assert not any("April 18" in item.value for item in app.text)

    app.radio[0].set_value(Mode.COMPARE).run()
    app.multiselect[0].set_value(["april_pilot.txt", "may_rollout.txt"]).run()
    app.chat_input[0].set_value("Compare the launch dates.").run()
    assert not app.exception
    assert any("April 18" in item.value for item in app.text)
    assert any("May 6" in item.value for item in app.text)
    assert "Download evidence report" in [button.label for button in app.get("download_button")]

    next(b for b in app.button if b.label == "Clear workspace and chat").click().run()
    assert not app.exception
    assert not app.metric
    assert not app.chat_message
