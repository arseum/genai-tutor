import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class Concept(BaseModel):
    id: str
    title: str
    objective: str


class ExerciseCase(BaseModel):
    args: list[Any]
    expected: Any


class Exercise(BaseModel):
    id: str
    concept: str
    level: int = Field(ge=1, le=3)
    prompt: str
    function_name: str
    starter: str
    tests: list[ExerciseCase] = Field(min_length=1)
    solution: str


class LessonSection(BaseModel):
    title: str
    text: str
    source: str


class Library:
    def __init__(self, data_dir: Path):
        self.lessons_dir = data_dir / "lessons"
        self.concepts = [Concept(**item) for item in read_json(data_dir / "curriculum.json")]
        self.exercises = [Exercise(**item) for item in read_json(data_dir / "exercises.json")]
        self.concept_ids = [concept.id for concept in self.concepts]
        self.check_exercises()

    def check_exercises(self):
        covered = {exercise.concept for exercise in self.exercises}
        missing = [concept_id for concept_id in self.concept_ids if concept_id not in covered]
        if missing:
            raise ValueError(f"Concepts sans exercice : {missing}")

    def concept(self, concept_id):
        return next(concept for concept in self.concepts if concept.id == concept_id)

    def pick_exercise(self, concept_id, level, seen):
        candidates = [exercise for exercise in self.exercises if exercise.concept == concept_id]
        return min(candidates, key=lambda exercise: (abs(exercise.level - level), exercise.id in seen))

    def lesson_sections(self, concept_id):
        path = self.lessons_dir / f"{concept_id}.md"
        if not path.exists():
            return []
        sections = []
        for block in path.read_text(encoding="utf-8").split("\n## ")[1:]:
            title, _, text = block.partition("\n")
            sections.append(LessonSection(title=title.strip(), text=text.strip(), source=path.name))
        return sections


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))
