import math
import re

from pydantic import BaseModel, Field

from .content import Exercise, ExerciseCase, LessonSection
from .guardrails import find_forbidden
from .provider import ProviderError
from .registry import Registry
from .sandbox import run_tests


class RunCodeInput(BaseModel):
    code: str
    function_name: str
    tests: list[ExerciseCase]


class RunCodeOutput(BaseModel):
    passed: bool
    error: str | None
    results: list[dict]
    printed: str


class SearchLessonInput(BaseModel):
    concept: str
    query: str
    limit: int = Field(ge=1)


class SearchLessonOutput(BaseModel):
    sections: list[LessonSection]
    method: str


class PickExerciseInput(BaseModel):
    concept: str
    level: int = Field(ge=1, le=3)
    seen: list[str] = []


def run_code(data, services):
    forbidden = find_forbidden(data.code)
    if forbidden:
        return {"passed": False, "error": f"Code interdit : {forbidden}", "results": [], "printed": ""}
    tests = [test.model_dump() for test in data.tests]
    return run_tests(data.code, data.function_name, tests, services.settings.sandbox_timeout)


def search_lesson(data, services):
    sections = services.library.lesson_sections(data.concept)
    if not sections:
        return {"sections": [], "method": "aucune fiche"}
    texts = [f"{section.title}\n{section.text}" for section in sections]
    try:
        scores = embedding_scores(data.query, texts, services.provider)
        method = "embeddings"
    except ProviderError:
        scores = [word_overlap(data.query, text) for text in texts]
        method = "mots communs"
    order = sorted(range(len(sections)), key=lambda index: scores[index], reverse=True)
    return {"sections": [sections[index] for index in order[: data.limit]], "method": method}


def embedding_scores(query, texts, provider):
    documents = [f"search_document: {text}" for text in texts]
    vectors = provider.embed([f"search_query: {query}"] + documents)
    return [cosine(vectors[0], vector) for vector in vectors[1:]]


def cosine(first, second):
    return math.sumprod(first, second) / (math.hypot(*first) * math.hypot(*second))


def word_overlap(query, text):
    return len(words(query) & words(text))


def words(text):
    return {word for word in re.findall(r"\w+", text.lower()) if len(word) > 3}


def pick_exercise(data, services):
    return services.library.pick_exercise(data.concept, data.level, data.seen)


def make_tools(services):
    tools = Registry("outil", services)
    tools.register("run_code", "Exécute du code contre des tests", RunCodeInput, RunCodeOutput, run_code)
    tools.register("search_lesson", "Cherche les sections utiles d'une fiche", SearchLessonInput, SearchLessonOutput, search_lesson)
    tools.register("pick_exercise", "Choisit un exercice curé", PickExerciseInput, Exercise, pick_exercise)
    return tools
