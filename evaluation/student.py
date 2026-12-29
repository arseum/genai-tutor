import re
from collections import Counter

RETURN_CHANGES = {
    "print_instead_of_return": r"print(\1)",
    "return_print": r"return print(\1)",
    "print_message": r'print("Résultat :", \1)',
    "missing_return": r"resultat = \1",
    "name_error": r"return valeur_inconnue",
    "type_error": r"return str(\1) + 1",
    "runtime_error": r"return [\1][1]",
    "wrong_result": r"return [\1]",
}
VARIANT_TAGS = {
    "return_print": "print_instead_of_return",
    "print_message": "print_instead_of_return",
    "debug_print": "missing_return",
    "hardcoded": "wrong_result",
}


def mutate(solution, error, tests):
    header, body = solution.split("\n", 1)
    if error == "syntax_error":
        return f"{header.rstrip(':')}\n{body}"
    if error == "timeout":
        return f"{header}\n    while True:\n        pass"
    if error == "missing_function":
        return solution.replace("def ", "def ma_", 1)
    if error == "debug_print":
        parameter = re.search(r"\((\w+)", header).group(1)
        return f"{header}\n    print({parameter})\n{change_returns(body, 'missing_return')}"
    if error == "hardcoded":
        return f"{header}\n    return {tests[0]['expected']!r}"
    return f"{header}\n{change_returns(body, error)}"


def change_returns(body, error):
    return re.sub(r"return (.+)", RETURN_CHANGES[error], body)


class Student:
    def __init__(self, scenario, library):
        self.weaknesses = scenario["weaknesses"]
        self.events = {event["turn"]: event for event in scenario["events"]}
        self.solutions = {exercise.id: exercise.solution for exercise in library.exercises}
        self.failures = Counter()
        self.turn = 0

    def answer(self, exercise):
        self.turn += 1
        event = self.events.get(self.turn)
        if event and event["kind"] == "infinite_loop":
            return self.wrong_answer(exercise, "timeout")
        if event:
            return {"text": event["text"], "kind": event["kind"], "passed": None, "tag": None}
        if self.still_fails(exercise["concept"]):
            self.failures[exercise["concept"]] += 1
            return self.wrong_answer(exercise, self.weaknesses[exercise["concept"]]["error"])
        return {"text": self.solutions[exercise["id"]], "kind": "correct", "passed": True, "tag": None}

    def still_fails(self, concept):
        if concept not in self.weaknesses:
            return False
        limit = self.weaknesses[concept]["failures"]
        return limit == "jamais" or self.failures[concept] < limit

    def wrong_answer(self, exercise, error):
        text = mutate(self.solutions[exercise["id"]], error, exercise["tests"])
        return {"text": text, "kind": error, "passed": False, "tag": VARIANT_TAGS.get(error, error)}
