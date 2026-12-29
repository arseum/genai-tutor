import time

from genai_tutor.graph import Services
from genai_tutor.profile import Attempt, LearnerProfile
from genai_tutor.session import TutorSession
from genai_tutor.tracer import Tracer
from student import Student


class Recorder:
    def __init__(self, provider):
        self.provider = provider
        self.outputs = []

    def generate(self, system_prompt, user_prompt):
        text = self.provider.generate(system_prompt, user_prompt)
        self.outputs.append(text)
        return text

    def embed(self, texts):
        return self.provider.embed(texts)


def make_turn(exercise, mastery, answer, solution):
    return {
        "exercise_id": exercise["id"],
        "concept": exercise["concept"],
        "level": exercise["level"],
        "mastery_before": mastery.get(exercise["concept"], 0.5),
        "kind": answer["kind"],
        "answer": answer["text"],
        "solution": solution,
        "expected_passed": answer["passed"],
        "expected_tag": answer["tag"],
        "passed": None,
        "error_tag": None,
        "feedback_origin": None,
        "llm_text": "",
    }


def make_run(scenario, system, turns, events, recorder, **details):
    return {
        "scenario": scenario["id"],
        "system": system,
        "llm_calls": len(recorder.outputs),
        "llm_fallbacks": sum(event["node"] == "llm" for event in events),
        "tool_errors": sum(event.get("status") == "invalid" for event in events),
        **details,
        "turns": turns,
    }


def run_harness(scenario, settings, provider):
    recorder = Recorder(provider)
    session = TutorSession(settings, recorder)
    student = Student(scenario, session.services.library)
    result = session.start(scenario["id"])
    turns = []
    while not result["finished"]:
        turn, result = harness_turn(session, student, result, recorder)
        turns.append(turn)
    session.close()
    events = result["trace"]
    practised = [event["concept"] for event in events if event["event"] == "next_concept"]
    return make_run(
        scenario, "harness", turns, events, recorder,
        end=result["type"],
        first_practice=practised[0] if practised else None,
        clarifications=sum(event["node"] == "clarify" for event in events),
        mastery=result["profile"]["mastery"],
    )


def harness_turn(session, student, before, recorder):
    exercise = before["exercise"]
    answer = student.answer(exercise)
    turn = make_turn(exercise, before["profile"]["mastery"], answer, student.solutions[exercise["id"]])
    calls = len(recorder.outputs)
    start = time.time()
    result = session.answer(answer["text"])
    turn["seconds"] = round(time.time() - start, 2)
    events = result["trace"][len(before["trace"]):]
    for event in events:
        if event["event"] == "graded":
            turn["passed"] = event["passed"]
            turn["error_tag"] = event["error_tag"]
            turn["feedback_origin"] = event["feedback_origin"]
    question_answered = answer["kind"] == "question" and not any(event["node"] == "llm" for event in events)
    if turn["feedback_origin"] == "llm" or question_answered:
        turn["llm_text"] = recorder.outputs[calls]
    turn["message"] = result["text"]
    return turn, result


def run_baseline(scenario, settings, provider):
    recorder = Recorder(provider)
    services = Services(settings, recorder, Tracer(settings.traces_dir / f"{scenario['id']}-baseline.jsonl"))
    student = Student(scenario, services.library)
    profile = LearnerProfile(name=scenario["id"])
    exercises = fixed_sequence(services.library)[: settings.max_steps]
    turns = [baseline_turn(services, student, profile, exercise.model_dump(), recorder) for exercise in exercises]
    return make_run(
        scenario, "baseline", turns, services.tracer.events, recorder,
        end="summary",
        first_practice=None,
        clarifications=0,
        mastery=profile.mastery,
    )


def fixed_sequence(library):
    return [library.pick_exercise(concept, level, []) for concept in library.concept_ids for level in (1, 2, 3)]


def baseline_turn(services, student, profile, exercise, recorder):
    answer = student.answer(exercise)
    turn = make_turn(exercise, profile.mastery, answer, exercise["solution"])
    calls = len(recorder.outputs)
    start = time.time()
    grade = services.skills.call("grade_answer", exercise=exercise, answer=answer["text"])
    turn["seconds"] = round(time.time() - start, 2)
    turn["passed"] = grade.passed
    turn["error_tag"] = grade.error_tag
    turn["feedback_origin"] = grade.origin
    if grade.origin == "llm":
        turn["llm_text"] = recorder.outputs[calls]
    turn["message"] = grade.feedback
    profile.record(
        Attempt(exercise_id=exercise["id"], concept=exercise["concept"], passed=grade.passed, error_tag=grade.error_tag)
    )
    services.tracer.log(
        "baseline", "graded", exercise_id=exercise["id"], answer=answer["text"],
        passed=grade.passed, error_tag=grade.error_tag, feedback_origin=grade.origin,
    )
    return turn
