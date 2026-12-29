from genai_tutor.profile import Attempt, LearnerProfile, ProfileStore
from genai_tutor.provider import MockProvider
from genai_tutor.sandbox import run_tests
from genai_tutor.tracer import Tracer

TESTS = [{"args": [2, 3], "expected": 5}, {"args": [0, 0], "expected": 0}]


def test_sandbox_correct_code():
    outcome = run_tests("def add(a, b):\n    return a + b", "add", TESTS)
    assert outcome["passed"]


def test_sandbox_print_instead_of_return():
    outcome = run_tests("def add(a, b):\n    print(a + b)", "add", TESTS)
    assert not outcome["passed"]
    assert outcome["printed"].strip().splitlines() == ["5", "0"]


def test_sandbox_syntax_error():
    outcome = run_tests("def add(a, b)\n    return a + b", "add", TESTS)
    assert not outcome["passed"]
    assert "SyntaxError" in outcome["error"]


def test_sandbox_infinite_loop():
    outcome = run_tests("def add(a, b):\n    while True:\n        pass", "add", TESTS, timeout=1)
    assert not outcome["passed"]
    assert "Temps dépassé" in outcome["error"]


def test_sandbox_missing_function():
    outcome = run_tests("x = 1", "add", TESTS)
    assert not outcome["passed"]


def test_profile_mastery_moves():
    profile = LearnerProfile(name="a")
    profile.record(Attempt(exercise_id="e1", concept="return", passed=False, error_tag="print_vs_return"))
    assert profile.mastery["return"] < 0.5
    assert profile.errors["print_vs_return"] == 1
    profile.record(Attempt(exercise_id="e2", concept="return", passed=True))
    assert profile.mastery["return"] > 0.35


def test_profile_store_roundtrip(tmp_path):
    store = ProfileStore(tmp_path)
    profile = store.load("eleve")
    profile.record(Attempt(exercise_id="e1", concept="loops", passed=True))
    store.save(profile)
    assert store.load("eleve").mastery == profile.mastery


def test_tracer_writes_jsonl(tmp_path):
    tracer = Tracer(tmp_path / "t.jsonl")
    tracer.log("diagnose", "start", level=1)
    assert len((tmp_path / "t.jsonl").read_text().splitlines()) == 1
    assert tracer.events[0]["node"] == "diagnose"


def test_mock_provider_queue():
    provider = MockProvider(["a", "b"])
    assert provider.generate("s", "u") == "a"
    assert provider.generate("s", "u") == "b"
