import re
from pathlib import Path

from pydantic import BaseModel, Field


def clean_name(name):
    cleaned = name.strip().lower()
    if not re.fullmatch(r"[\w-]{1,40}", cleaned):
        raise ValueError("Nom invalide : utilise 1 à 40 lettres, chiffres, tirets ou « _ », sans espace.")
    return cleaned


class Attempt(BaseModel):
    exercise_id: str
    concept: str
    passed: bool
    error_tag: str | None = None


class LearnerProfile(BaseModel):
    name: str
    mastery: dict[str, float] = Field(default_factory=dict)
    errors: dict[str, int] = Field(default_factory=dict)
    history: list[Attempt] = Field(default_factory=list)

    def record(self, attempt: Attempt):
        self.history.append(attempt)
        old = self.mastery.get(attempt.concept, 0.5)
        target = 1.0 if attempt.passed else 0.0
        self.mastery[attempt.concept] = round(old + 0.3 * (target - old), 3)
        if attempt.error_tag:
            self.errors[attempt.error_tag] = self.errors.get(attempt.error_tag, 0) + 1

    def last_error(self, concept):
        attempts = [attempt for attempt in self.history if attempt.concept == concept]
        return attempts[-1].error_tag if attempts else None

    def weakest_concept(self, concepts):
        return min(concepts, key=lambda concept: self.mastery.get(concept, 0.5))

    def is_mastered(self, concept, threshold):
        return self.mastery.get(concept, 0.5) >= threshold


class ProfileStore:
    def __init__(self, folder: Path):
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)

    def path_for(self, name):
        return self.folder / f"{clean_name(name)}.json"

    def load(self, name):
        path = self.path_for(name)
        if path.exists():
            return LearnerProfile.model_validate_json(path.read_text(encoding="utf-8"))
        return LearnerProfile(name=name)

    def save(self, profile: LearnerProfile):
        self.path_for(profile.name).write_text(profile.model_dump_json(indent=2), encoding="utf-8")
