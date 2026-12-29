import pytest

from genai_tutor.adapt import Situation, decide
from genai_tutor.graph import Services
from genai_tutor.guardrails import classify_answer, find_forbidden
from genai_tutor.profile import LearnerProfile, clean_name
from genai_tutor.provider import MockProvider
from genai_tutor.registry import RegistryError
from genai_tutor.skills import read_case
from genai_tutor.tracer import Tracer

GOOD_EXERCISE = {
    "prompt": "Écris double(n) qui renvoie le double de n.",
    "function_name": "double",
    "solution": "def double(n):\n    return n * 2",
    "tests": ["double(2) == 4", "double(0) == 0"],
}
BAD_EXERCISE = {**GOOD_EXERCISE, "solution": "def double(n):\n    return n * 3"}
DANGEROUS_EXERCISE = {**GOOD_EXERCISE, "solution": "import os\ndef double(n):\n    return n * 2"}


def make_services(settings, answers=None):
    return Services(settings, MockProvider(answers), Tracer())


def grade(services, answer):
    exercise = services.library.pick_exercise("alpha", 1, [])
    return services.skills.call("grade_answer", exercise=exercise, answer=answer)


def events(services, node):
    return [entry["event"] for entry in services.tracer.events if entry["node"] == node]


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("def alpha_1(n):\n    print(n + 1)", "print_instead_of_return"),
        ("def alpha_1(n):\n    n + 1", "missing_return"),
        ("def alpha_1(n):\n    n + 1\nprint(alpha_1(1))", "missing_return"),
        ("def alpha_1(n):\n    print('2 nombres')\n    n + 1", "missing_return"),
        ("def alpha_1(n)\n    return n + 1", "syntax_error"),
        ("def alpha_1(n):\nreturn n + 1", "syntax_error"),
        ("def alpha_1(n):\n    return m + 1", "name_error"),
        ("def alpha_1(n):\n    return n + '1'", "type_error"),
        ("def alpha_1(n):\n    return [][n]", "runtime_error"),
        ("def alpha_1(n):\n    while True:\n        pass", "timeout"),
        ("def autre(n):\n    return n + 1", "missing_function"),
        ("def alpha_1(n):\n    return n", "wrong_result"),
    ],
)
def test_error_tags(settings, answer, expected):
    settings.sandbox_timeout = 1
    result = grade(make_services(settings), answer)
    assert not result.passed
    assert result.error_tag == expected


def test_llm_cannot_change_the_grade(settings):
    result = grade(make_services(settings, ["Bravo, c'est parfait, tu as réussi !"]), "def alpha_1(n):\n    return n")
    assert not result.passed
    assert result.feedback.startswith("Pas encore")


@pytest.mark.parametrize("text", ["Voici : def alpha_1(n): return n + 1", "Remplace print par `return n + 1`."])
def test_feedback_falls_back_when_llm_gives_the_solution(settings, text):
    services = make_services(settings, [text])
    result = grade(services, "def alpha_1(n):\n    print(n + 1)")
    assert result.origin == "repli"
    assert "Remplace print par return" in result.feedback


def test_explanation_targets_error_and_cites_lesson(settings):
    services = make_services(settings, ["Explication."])
    settings.lesson_sections = 1
    result = services.skills.call(
        "explain_concept", concept="alpha", profile=LearnerProfile(name="a"), error_tag="print_instead_of_return"
    )
    assert result.sources == ["alpha.md > Erreurs fréquentes"]
    assert "alpha.md" in result.text
    assert "print affiche" in services.provider.calls[0]


def test_generated_exercise_is_accepted(settings):
    settings.generate_exercises = True
    services = make_services(settings, [BAD_EXERCISE, GOOD_EXERCISE])
    result = services.skills.call("create_exercise", concept="alpha", level=1)
    assert result.origin == "llm"
    assert result.exercise.starter == "def double(n):\n    "
    assert events(services, "create_exercise") == ["rejected", "accepted"]


def test_generated_exercise_must_be_new(settings):
    settings.generate_exercises = True
    settings.max_retries = 0
    services = make_services(settings, [GOOD_EXERCISE])
    result = services.skills.call("create_exercise", concept="alpha", level=1, used_functions=["double"])
    assert result.origin == "repli"


def test_generated_exercise_falls_back_after_retries(settings):
    settings.generate_exercises = True
    settings.max_retries = 1
    services = make_services(settings, [BAD_EXERCISE, DANGEROUS_EXERCISE, GOOD_EXERCISE])
    result = services.skills.call("create_exercise", concept="alpha", level=2)
    assert result.origin == "repli"
    assert result.exercise.id == "alpha_2"
    assert events(services, "create_exercise") == ["rejected", "rejected", "fallback"]


def test_read_case():
    case = read_case("f([1, 2], 'a') == {'a': [1, 2]}")
    assert case.args == [[1, 2], "a"]
    assert case.expected == {"a": [1, 2]}


@pytest.mark.parametrize(
    "test",
    ["f() == 1", "f(x) == 1", "f(1 == 1", "f(1) == bonjour", "f(1) == (1, 2)", "f(1) == {1, 2}", "f({1: 2}) == 1", "f(1)", "f(1) > 0"],
)
def test_read_case_rejects(test):
    with pytest.raises(ValueError):
        read_case(test)


def test_registry_rejects_bad_calls(settings):
    services = make_services(settings)
    with pytest.raises(RegistryError):
        services.tools.call("pick_exercise", concept="alpha", level=9)
    with pytest.raises(RegistryError):
        services.tools.call("outil_absent")


@pytest.mark.parametrize(
    "text, expected",
    [
        ("", "empty"),
        ("  \n ", "empty"),
        ("je ne sais pas", "not_code"),
        ("bonjour", "not_code"),
        ("C'est quoi la différence entre print() et return ?", "question"),
        ("print() ou return ?", "question"),
        ("def f(n):\n    return n", "code"),
        ("def f(n)\n    return n", "code"),
        ("print('a')", "code"),
        ("import os\ndef f(n):\n    return n", "forbidden"),
        ("x" * 5000, "too_long"),
    ],
)
def test_classify_answer(text, expected):
    assert classify_answer(text, 4000) == expected


def test_find_forbidden():
    assert find_forbidden("open('x')")
    assert find_forbidden("().__class__")
    assert find_forbidden("import math\nmath.sqrt(4)") is None


@pytest.mark.parametrize("name", ["", "../secret", "a/b", "a b", "x" * 41, "a.json"])
def test_invalid_names(name):
    with pytest.raises(ValueError):
        clean_name(name)


@pytest.mark.parametrize(
    "changes, mastery, action, concept, level",
    [
        ({"passed": True}, {"a": 0.6}, "level_up", "a", 3),
        ({"passed": True}, {"a": 0.8}, "next_concept", "b", 1),
        ({"passed": True}, {"a": 0.8, "b": 0.6}, "next_concept", "b", 2),
        ({"passed": False, "failures": 1}, {"a": 0.4}, "remediate", "a", 1),
        ({"passed": False, "failures": 3}, {"a": 0.2}, "escalate", "a", 2),
        ({"answer_kind": "question"}, {"a": 0.4}, "clarify", "a", 2),
        ({"answer_kind": "question", "steps": 12}, {"a": 0.4}, "finish", "a", 2),
        ({"passed": True, "steps": 12}, {"a": 0.6}, "finish", "a", 2),
        ({"passed": True}, {"a": 0.8, "b": 0.8}, "finish", "a", 2),
        ({"phase": "diagnose", "diagnostic_left": 1}, {"a": 0.4}, "diagnose", "a", 2),
        ({"phase": "diagnose"}, {"a": 0.65, "b": 0.35}, "next_concept", "b", 1),
    ],
)
def test_decide(settings, changes, mastery, action, concept, level):
    situation = Situation(**{"phase": "practise", "concept": "a", "level": 2, **changes})
    profile = LearnerProfile(name="x", mastery=mastery)
    decision = decide(situation, profile, ["a", "b"], settings)
    assert (decision.action, decision.concept, decision.level) == (action, concept, level)
