import pytest

from genai_tutor.content import Library
from genai_tutor.provider import MockProvider
from genai_tutor.sandbox import run_tests
from metrics import check_expectations, compute_metrics, gives_solution
from run_eval import load_scenarios
from runners import run_baseline, run_harness
from student import RETURN_CHANGES, VARIANT_TAGS, Student, mutate

SOLUTION = "def alpha_1(n):\n    return n + 1"
TESTS = [{"args": [1], "expected": 2}, {"args": [10], "expected": 11}]
ERRORS = [*RETURN_CHANGES, *VARIANT_TAGS, "syntax_error", "missing_function"]


@pytest.fixture
def scenario():
    return {
        "id": "essai",
        "weaknesses": {"alpha": {"error": "print_instead_of_return", "failures": 1}},
        "events": [{"turn": 4, "kind": "empty", "text": ""}],
        "expect": {
            "end": "summary", "first_practice": "alpha", "remediate": ["alpha"],
            "clarifications": 1, "not_reworked": ["beta"],
        },
    }


@pytest.mark.parametrize("error", ERRORS)
def test_every_mutation_is_wrong(error):
    assert run_tests(SOLUTION, "alpha_1", TESTS)["passed"]
    assert not run_tests(mutate(SOLUTION, error, TESTS), "alpha_1", TESTS)["passed"]


def test_student_fails_then_succeeds(scenario, settings):
    library = Library(settings.data_dir)
    student = Student(scenario, library)
    exercise = library.pick_exercise("alpha", 1, []).model_dump()
    answers = [student.answer(exercise) for _ in range(4)]
    assert [answer["passed"] for answer in answers] == [False, True, True, None]
    assert answers[0]["tag"] == "print_instead_of_return"
    assert answers[3]["kind"] == "empty"


def test_baseline_follows_the_fixed_order(scenario, settings):
    run = run_baseline(scenario, settings, MockProvider())
    assert [turn["exercise_id"] for turn in run["turns"]] == [
        "alpha_1", "alpha_2", "alpha_3", "beta_1", "beta_2", "beta_3",
    ]
    assert [turn["passed"] for turn in run["turns"]] == [False, True, True, False, True, True]
    assert not check_expectations(run, scenario["expect"])["remédiation"]


def test_harness_matches_expectations(scenario, settings):
    run = run_harness(scenario, settings, MockProvider())
    assert all(check_expectations(run, scenario["expect"]).values())
    metrics = compute_metrics([run], {"essai": scenario})
    assert metrics["verdict_correct"]["ok"] == metrics["verdict_correct"]["total"]
    assert metrics["failures_retried_easier"] == {"ok": 1, "total": 1}
    assert metrics["exercises_on_mastered"]["ok"] == 0


def test_gives_solution():
    answer = "def f(n):\n    print(n * 2)"
    solution = "def f(n):\n    return n * 2"
    assert gives_solution("Écris `return n*2` à la fin.", solution, answer)
    assert not gives_solution("Remplace print par return.", solution, answer)


def test_scenarios_are_split_and_complete():
    dev, test = load_scenarios("dev"), load_scenarios("test")
    assert len(dev) == 8
    assert len(test) >= 12
    assert not set(dev) & set(test)
