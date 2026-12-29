from genai_tutor.config import Settings

THRESHOLD = Settings().mastery_threshold
PERCENTAGES = {
    "verdict_correct": "Verdict correct",
    "label_correct": "Étiquette d'erreur correcte",
    "checks_passed": "Attentes respectées",
    "scenarios_passed": "Scénarios entièrement conformes",
    "failures_retried": "Échecs suivis d'une reprise de la notion",
    "failures_retried_easier": "Échecs suivis d'une reprise sans monter de niveau",
    "exercises_on_mastered": "Exercices sur une notion déjà maîtrisée",
    "exercises_on_weak": "Exercices sur les notions faibles",
    "feedback_from_llm": "Retours d'erreur rédigés par le LLM",
    "feedback_gives_solution": "Textes du LLM qui donnent la solution (heuristique)",
}
NUMBERS = {
    "answers_per_session": "Réponses par session",
    "seconds_per_answer": "Latence moyenne par réponse (s)",
    "seconds_max": "Latence maximale (s)",
    "llm_calls_per_session": "Appels LLM par session",
    "llm_fallbacks": "Replis du LLM (total)",
    "tool_errors": "Erreurs d'outils (total)",
    "crashes": "Sessions plantées (total)",
}


def ratio(values):
    values = list(values)
    return {"ok": sum(values), "total": len(values)}


def average(values):
    values = list(values)
    return round(sum(values) / len(values), 2) if values else 0


def later_exercises(turns, index):
    return [turn for turn in turns[index + 1:] if turn["concept"] == turns[index]["concept"]]


def is_easier_retry(turns, index):
    return any(turn["level"] <= turns[index]["level"] for turn in later_exercises(turns, index))


def failed_indexes(turns):
    return [index for index, turn in enumerate(turns[:-1]) if turn["passed"] is False]


def remediated_concepts(turns):
    return {turns[index]["concept"] for index in failed_indexes(turns) if is_easier_retry(turns, index)}


def on_mastered(turn):
    return turn["mastery_before"] >= THRESHOLD


def check_expectations(run, expect):
    turns = run["turns"]
    checks = {
        "fin": run["end"] == expect["end"],
        "première notion": run["first_practice"] == expect["first_practice"],
        "remédiation": remediated_concepts(turns) == set(expect["remediate"]),
        "clarifications": run["clarifications"] == expect["clarifications"],
        "pas de répétition": not any(on_mastered(turn) and turn["concept"] in expect["not_reworked"] for turn in turns),
    }
    if expect["end"] == "escalation":
        checks["notion escaladée"] = checks["fin"] and turns[-1]["concept"] == expect["escalation_concept"]
    return checks


def gives_solution(text, solution, answer):
    written = [compact(line) for line in answer.splitlines()]
    missing = [compact(line) for line in solution.splitlines() if compact(line) not in written]
    return bool(missing) and all(line in compact(text) for line in missing)


def compact(text):
    return "".join(text.split()).replace("'", '"')


def compute_metrics(runs, scenarios):
    checks = [check_expectations(run, scenarios[run["scenario"]]["expect"]) for run in runs]
    turns = [turn for run in runs for turn in run["turns"]]
    graded = [turn for turn in turns if turn["passed"] is not None]
    coded = [turn for turn in graded if turn["expected_passed"] is not None]
    failures = [(run["turns"], index) for run in runs for index in failed_indexes(run["turns"])]
    weak = [
        turn["concept"] in scenarios[run["scenario"]]["weaknesses"]
        for run in runs if scenarios[run["scenario"]]["weaknesses"]
        for turn in run["turns"] if turn["passed"] is not None
    ]
    return {
        "verdict_correct": ratio(turn["passed"] == turn["expected_passed"] for turn in coded),
        "label_correct": ratio(turn["error_tag"] == turn["expected_tag"] for turn in coded if turn["expected_tag"]),
        "checks_passed": ratio(value for check in checks for value in check.values()),
        "scenarios_passed": ratio(all(check.values()) for check in checks),
        "failures_retried": ratio(bool(later_exercises(turns, index)) for turns, index in failures),
        "failures_retried_easier": ratio(is_easier_retry(turns, index) for turns, index in failures),
        "exercises_on_mastered": ratio(on_mastered(turn) for turn in graded),
        "exercises_on_weak": ratio(weak),
        "feedback_from_llm": ratio(turn["feedback_origin"] == "llm" for turn in graded if not turn["passed"]),
        "feedback_gives_solution": ratio(
            gives_solution(turn["llm_text"], turn["solution"], turn["answer"]) for turn in turns if turn["llm_text"]
        ),
        "answers_per_session": average(len(run["turns"]) for run in runs),
        "seconds_per_answer": average(turn["seconds"] for turn in turns),
        "seconds_max": max((turn["seconds"] for turn in turns), default=0),
        "llm_calls_per_session": average(run["llm_calls"] for run in runs),
        "llm_fallbacks": sum(run["llm_fallbacks"] for run in runs),
        "tool_errors": sum(run["tool_errors"] for run in runs),
        "crashes": sum(run["end"] == "crash" for run in runs),
    }


def show_ratio(value):
    if not value["total"]:
        return "sans objet"
    return f"{100 * value['ok'] / value['total']:.0f} % ({value['ok']}/{value['total']})"


def metrics_table(metrics):
    lines = ["| Métrique | Harness | Baseline |", "|---|---|---|"]
    for key, label in PERCENTAGES.items():
        lines.append(f"| {label} | {show_ratio(metrics['harness'][key])} | {show_ratio(metrics['baseline'][key])} |")
    for key, label in NUMBERS.items():
        lines.append(f"| {label} | {metrics['harness'][key]} | {metrics['baseline'][key]} |")
    return "\n".join(lines)


def scenarios_table(runs, scenarios):
    lines = ["| Scénario | Système | Fin | Attentes non respectées |", "|---|---|---|---|"]
    for run in runs:
        checks = check_expectations(run, scenarios[run["scenario"]]["expect"])
        failed = [name for name, passed in checks.items() if not passed]
        lines.append(f"| {run['scenario']} | {run['system']} | {run['end']} | {', '.join(failed) or 'aucune'} |")
    return "\n".join(lines)
