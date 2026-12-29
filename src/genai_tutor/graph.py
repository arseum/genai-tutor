from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .adapt import Situation, decide
from .content import Library
from .guardrails import classify_answer
from .profile import Attempt, LearnerProfile, ProfileStore
from .skills import ERRORS, make_skills
from .tools import make_tools

ROUTES = {
    "diagnose": "diagnose",
    "clarify": "clarify",
    "next_concept": "explain",
    "remediate": "explain",
    "level_up": "practise",
    "escalate": "escalate",
    "finish": "summarize",
}
CLARIFICATIONS = {
    "empty": "Je n'ai rien reçu. Écris ta fonction, même incomplète, ou pose une question.",
    "too_long": "Ta réponse est trop longue. Envoie seulement la fonction demandée.",
    "not_code": "Je ne reconnais pas de code Python. Écris la fonction demandée, ou pose une question avec « ? ».",
    "forbidden": "Ton code utilise une instruction que je n'exécute pas ici (fichiers, modules système...). Écris la fonction sans elle.",
}


class TutorState(TypedDict):
    session_id: str
    profile: dict
    attempts_before: int
    phase: str
    diagnostic_queue: list
    used_functions: list
    concept: str
    level: int
    exercise: dict
    answer: str
    answer_kind: str
    passed: bool
    failures: int
    steps: int
    action: str
    reason: str
    message_type: str
    message: str


class Services:
    def __init__(self, settings, provider, tracer):
        self.settings = settings
        self.provider = provider
        self.tracer = tracer
        self.library = Library(settings.data_dir)
        self.store = ProfileStore(settings.profiles_dir)
        self.tools = make_tools(self)
        self.skills = make_skills(self)


def new_state(session_id, profile, services):
    queue = []
    if not profile.history:
        queue = services.library.concept_ids[: services.settings.diagnostic_count]
    return {
        "session_id": session_id,
        "profile": profile.model_dump(),
        "attempts_before": len(profile.history),
        "phase": "diagnose",
        "diagnostic_queue": queue,
        "used_functions": [],
        "concept": services.library.concept_ids[0],
        "level": 1,
        "exercise": {},
        "answer": "",
        "answer_kind": "code",
        "passed": False,
        "failures": 0,
        "steps": 0,
        "action": "",
        "reason": "",
        "message_type": "",
        "message": "",
    }


def add_text(message, text):
    return f"{message}\n\n{text}".strip()


def format_exercise(exercise):
    example = exercise["tests"][0]
    arguments = ", ".join(repr(value) for value in example["args"])
    call = f"{exercise['function_name']}({arguments})"
    return (
        f"## Exercice (niveau {exercise['level']})\n\n{exercise['prompt']}\n\n"
        f"```python\n{exercise['starter']}\n```\n\n"
        f"Exemple : `{call}` doit renvoyer `{example['expected']!r}`."
    )


class TutorNodes:
    def __init__(self, services):
        self.services = services
        self.settings = services.settings
        self.skills = services.skills

    def log(self, node, event, **details):
        self.services.tracer.log(node, event, **details)

    def diagnose(self, state):
        queue = state["diagnostic_queue"]
        if not queue:
            return {}
        concept = queue[0]
        exercise = self.services.tools.call("pick_exercise", concept=concept, level=1).model_dump()
        self.log("diagnose", "exercise", concept=concept, exercise_id=exercise["id"])
        return {
            "concept": concept,
            "level": 1,
            "diagnostic_queue": queue[1:],
            "exercise": exercise,
            "used_functions": state["used_functions"] + [exercise["function_name"]],
            "message_type": "diagnostic",
            "message": add_text(state["message"], format_exercise(exercise)),
        }

    def wait_answer(self, state):
        answer = interrupt({"type": state["message_type"], "text": state["message"]})
        return {"answer": answer, "steps": state["steps"] + 1, "message": ""}

    def assess(self, state):
        kind = classify_answer(state["answer"], self.settings.max_answer_chars)
        if kind != "code":
            self.log("assess", "not_graded", kind=kind, answer=state["answer"][:500])
            return {"answer_kind": kind}
        exercise = state["exercise"]
        grade = self.skills.call("grade_answer", exercise=exercise, answer=state["answer"])
        profile = LearnerProfile(**state["profile"])
        profile.record(
            Attempt(
                exercise_id=exercise["id"],
                concept=exercise["concept"],
                passed=grade.passed,
                error_tag=grade.error_tag,
            )
        )
        self.services.store.save(profile)
        failures = state["failures"]
        if state["phase"] == "practise":
            failures = 0 if grade.passed else failures + 1
        self.log(
            "assess", "graded", exercise_id=exercise["id"], answer=state["answer"], passed=grade.passed,
            error_tag=grade.error_tag, feedback_origin=grade.origin, mastery=profile.mastery[exercise["concept"]],
        )
        return {
            "answer_kind": kind,
            "passed": grade.passed,
            "failures": failures,
            "profile": profile.model_dump(),
            "message": grade.feedback,
        }

    def adapt(self, state):
        situation = Situation(
            phase=state["phase"],
            concept=state["concept"],
            level=state["level"],
            answer_kind=state["answer_kind"],
            passed=state["passed"],
            failures=state["failures"],
            steps=state["steps"],
            diagnostic_left=len(state["diagnostic_queue"]),
        )
        profile = LearnerProfile(**state["profile"])
        decision = decide(situation, profile, self.services.library.concept_ids, self.settings)
        self.log("adapt", decision.action, **decision.model_dump(exclude={"action"}), steps=state["steps"], failures=state["failures"])
        return decision.model_dump()

    def clarify(self, state):
        kind = state["answer_kind"]
        if kind == "question":
            text = self.answer_question(state)
        else:
            text = CLARIFICATIONS[kind]
        self.log("clarify", kind)
        return {
            "message_type": "clarification",
            "message": add_text(text, format_exercise(state["exercise"])),
        }

    def answer_question(self, state):
        explanation = self.skills.call(
            "explain_concept",
            concept=state["concept"],
            profile=state["profile"],
            question=state["answer"],
            exercise=state["exercise"],
        )
        return explanation.text

    def explain(self, state):
        concept = self.services.library.concept(state["concept"])
        profile = LearnerProfile(**state["profile"])
        explanation = self.skills.call(
            "explain_concept",
            concept=concept.id,
            profile=profile,
            error_tag=profile.last_error(concept.id),
        )
        self.log("explain", explanation.origin, concept=concept.id, sources=explanation.sources)
        title = f"{state['reason']}\n\n## {concept.title}"
        return {"message": add_text(state["message"], f"{title}\n\n{explanation.text}")}

    def practise(self, state):
        result = self.skills.call(
            "create_exercise",
            concept=state["concept"],
            level=state["level"],
            seen=[attempt["exercise_id"] for attempt in state["profile"]["history"]],
            used_functions=state["used_functions"],
        )
        exercise = result.exercise.model_dump()
        self.log("practise", "exercise", exercise_id=exercise["id"], origin=result.origin, level=state["level"])
        message = state["message"]
        if state["action"] == "level_up":
            message = add_text(message, state["reason"])
        return {
            "phase": "practise",
            "exercise": exercise,
            "used_functions": state["used_functions"] + [exercise["function_name"]],
            "message_type": "exercise",
            "message": add_text(message, format_exercise(exercise)),
        }

    def escalate(self, state):
        concept = self.services.library.concept(state["concept"])
        profile = LearnerProfile(**state["profile"])
        label = ERRORS[profile.last_error(concept.id)][0]
        self.log("escalate", "teacher_needed", concept=concept.id, error=label, answer=state["answer"])
        text = (
            f"Tu bloques sur « {concept.title} » et mes explications ne suffisent pas. "
            f"Le mieux est d'en parler à ton enseignant. Montre-lui ce message.\n\n"
            f"- Dernière difficulté : {label}\n"
            f"- Exercice : {state['exercise']['prompt']}\n\n"
            f"```python\n{state['answer']}\n```"
        )
        return {"message": add_text(state["message"], text)}

    def summarize(self, state):
        summary = self.skills.call(
            "summarize_session",
            profile=state["profile"],
            attempts_before=state["attempts_before"],
            reason=state["reason"],
        )
        self.services.store.save(LearnerProfile(**state["profile"]))
        self.log("summarize", "end", reason=state["reason"])
        message_type = "escalation" if state["action"] == "escalate" else "summary"
        return {"message_type": message_type, "message": add_text(state["message"], summary.text)}


def build_graph(services, checkpointer):
    nodes = TutorNodes(services)
    graph = StateGraph(TutorState)
    graph.add_node("diagnose", nodes.diagnose)
    graph.add_node("wait_answer", nodes.wait_answer)
    graph.add_node("assess", nodes.assess)
    graph.add_node("adapt", nodes.adapt)
    graph.add_node("clarify", nodes.clarify)
    graph.add_node("explain", nodes.explain)
    graph.add_node("practise", nodes.practise)
    graph.add_node("escalate", nodes.escalate)
    graph.add_node("summarize", nodes.summarize)
    graph.add_edge(START, "diagnose")
    graph.add_conditional_edges("diagnose", after_diagnose, ["wait_answer", "adapt"])
    graph.add_edge("wait_answer", "assess")
    graph.add_edge("assess", "adapt")
    graph.add_conditional_edges("adapt", next_node, ROUTES)
    graph.add_edge("clarify", "wait_answer")
    graph.add_edge("explain", "practise")
    graph.add_edge("practise", "wait_answer")
    graph.add_edge("escalate", "summarize")
    graph.add_edge("summarize", END)
    return graph.compile(checkpointer=checkpointer)


def after_diagnose(state):
    return "wait_answer" if state["exercise"] else "adapt"


def next_node(state):
    return state["action"]
