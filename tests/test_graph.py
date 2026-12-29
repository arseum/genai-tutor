import pytest

from genai_tutor.provider import MockProvider
from genai_tutor.session import TutorSession


@pytest.fixture
def open_session(settings):
    sessions = []

    def open_one(provider=None):
        session = TutorSession(settings, provider or MockProvider())
        sessions.append(session)
        return session

    yield open_one
    for session in sessions:
        session.close()


def good_answer(result):
    exercise = result["exercise"]
    return f"def {exercise['function_name']}(n):\n    return n + {exercise['level']}"


def print_answer(result):
    exercise = result["exercise"]
    return f"def {exercise['function_name']}(n):\n    print(n + {exercise['level']})"


def actions(result):
    return [entry["event"] for entry in result["trace"] if entry["node"] == "adapt"]


def test_success_until_everything_is_mastered(open_session):
    session = open_session()
    result = session.start("Alice")
    assert result["type"] == "diagnostic"
    assert "solution" not in result["exercise"]
    while not result["finished"]:
        result = session.answer(good_answer(result))
    assert result["type"] == "summary"
    assert "Toutes les notions sont maîtrisées" in result["text"]
    assert actions(result) == ["diagnose", "next_concept", "next_concept", "finish"]


def test_remediation_after_print(open_session):
    session = open_session()
    result = session.start("bob")
    result = session.answer(good_answer(result))
    result = session.answer(good_answer(result))
    assert result["exercise"]["id"] == "alpha_2"
    result = session.answer(print_answer(result))
    assert actions(result)[-1] == "remediate"
    assert result["exercise"]["id"] == "alpha_1"
    assert result["profile"]["errors"] == {"print_instead_of_return": 1}
    assert "alpha.md > Erreurs fréquentes" in result["text"]


def test_clarification_has_no_penalty(open_session):
    session = open_session()
    first = session.start("chloe")
    for text in ["", "je ne sais pas", "C'est quoi return ?"]:
        result = session.answer(text)
        assert result["type"] == "clarification"
        assert result["exercise"] == first["exercise"]
        assert result["profile"]["history"] == []
    assert "alpha.md" in result["text"]


def test_escalation_after_repeated_failures(open_session):
    session = open_session()
    result = session.start("david")
    while not result["finished"]:
        result = session.answer(print_answer(result))
    assert result["type"] == "escalation"
    assert "enseignant" in result["text"]
    assert actions(result) == ["diagnose", "next_concept", "remediate", "remediate", "escalate"]
    with pytest.raises(RuntimeError):
        session.answer("def f(): pass")


def test_step_limit(open_session, settings):
    settings.max_steps = 3
    session = open_session()
    session.start("emma")
    for _ in range(3):
        result = session.answer("")
    assert result["finished"]
    assert "Nombre maximal d'étapes" in result["text"]


def test_exercise_generation_falls_back(open_session, settings):
    settings.generate_exercises = True
    session = open_session()
    result = session.start("fred")
    result = session.answer(good_answer(result))
    result = session.answer(good_answer(result))
    practise = [entry for entry in result["trace"] if entry["node"] == "practise"]
    assert practise[-1]["origin"] == "repli"
    assert result["exercise"]["id"] == "alpha_2"


def test_resume_after_restart(open_session):
    session = open_session()
    result = session.start("gina")
    before = session.answer(print_answer(result))
    session.close()

    session = open_session()
    after = session.start("gina")
    assert after["text"] == before["text"]
    assert after["profile"] == before["profile"]
    assert len(after["trace"]) == len(before["trace"]) + 1
    result = session.answer(good_answer(after))
    assert len(result["profile"]["history"]) == 2


def test_resume_after_crash_does_not_count_twice(open_session, monkeypatch):
    session = open_session()
    result = session.start("hugo")

    def crash(*arguments, **options):
        raise RuntimeError("panne")

    monkeypatch.setattr("genai_tutor.graph.decide", crash)
    with pytest.raises(RuntimeError):
        session.answer(good_answer(result))
    session.close()
    monkeypatch.undo()

    result = open_session().start("hugo")
    assert result["exercise"]["id"] == "beta_1"
    assert len(result["profile"]["history"]) == 1


def test_new_session_keeps_profile_and_skips_diagnostic(open_session, settings):
    settings.max_steps = 1
    session = open_session()
    result = session.start("ines")
    session.answer(print_answer(result))
    result = session.start("ines")
    assert result["type"] == "exercise"
    assert result["exercise"]["id"] == "alpha_1"
    assert len(result["profile"]["history"]) == 1
