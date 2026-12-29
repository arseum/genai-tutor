from pydantic import BaseModel


class Situation(BaseModel):
    phase: str
    concept: str
    level: int
    answer_kind: str = "code"
    passed: bool = False
    failures: int = 0
    steps: int = 0
    diagnostic_left: int = 0


class Decision(BaseModel):
    action: str
    concept: str
    level: int
    reason: str


def decide(situation, profile, concepts, settings):
    concept = situation.concept
    level = situation.level
    remaining = [item for item in concepts if not profile.is_mastered(item, settings.mastery_threshold)]

    if situation.failures >= settings.max_failures:
        return Decision(action="escalate", concept=concept, level=level, reason="Plusieurs échecs de suite sur la même notion.")
    if not remaining:
        return Decision(action="finish", concept=concept, level=level, reason="Toutes les notions sont maîtrisées.")
    if situation.steps >= settings.max_steps:
        return Decision(action="finish", concept=concept, level=level, reason="Nombre maximal d'étapes atteint.")
    if situation.answer_kind != "code":
        return Decision(action="clarify", concept=concept, level=level, reason="La réponse n'est pas du code évaluable.")
    if situation.diagnostic_left > 0:
        return Decision(action="diagnose", concept=concept, level=level, reason="Le diagnostic continue.")
    if situation.phase == "diagnose":
        return start_concept(profile, remaining, "Le diagnostic est terminé.")
    if not situation.passed:
        return Decision(action="remediate", concept=concept, level=max(1, level - 1), reason="On reprend cette notion plus simplement.")
    if concept not in remaining:
        return start_concept(profile, remaining, "Notion maîtrisée, on passe à la suivante.")
    return Decision(action="level_up", concept=concept, level=min(3, level + 1), reason="Bien joué, on continue sur cette notion.")


def start_concept(profile, remaining, reason):
    concept = profile.weakest_concept(remaining)
    level = 2 if profile.mastery.get(concept, 0.5) > 0.5 else 1
    return Decision(action="next_concept", concept=concept, level=level, reason=reason)
