from functools import partial
from pathlib import Path

from streamlit.testing.v1 import AppTest

from genai_tutor import config

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_app_start_answer_and_trace(tmp_path, monkeypatch):
    test_settings = partial(
        config.Settings,
        provider="mock",
        profiles_dir=tmp_path,
        checkpoint_path=tmp_path / "checkpoints.sqlite",
        traces_dir=tmp_path / "traces",
    )
    monkeypatch.setattr(config, "Settings", test_settings)
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.sidebar.text_input[0].input("eleve")
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert "Exercice" in app.chat_message[0].markdown[0].value

    app.text_area[0].input("def double(n):\n    print(n * 2)")
    app.main.button[0].click().run()
    assert not app.exception
    assert len(app.chat_message) == 3
    assert len(app.dataframe) == 1
    assert app.sidebar.get("progress")


def test_app_rejects_invalid_name():
    app = AppTest.from_file(APP, default_timeout=30).run()
    app.sidebar.text_input[0].input("../x")
    app.sidebar.button[0].click().run()
    assert not app.exception
    assert app.sidebar.error
