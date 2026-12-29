import json

import pytest

from genai_tutor.config import Settings

LESSON = """# {title}

## L'idée
Une fonction renvoie une valeur à celui qui l'appelle.

## Exemple
Le mot return termine la fonction.

## Erreurs fréquentes
Utiliser print à la place de return : print affiche, return renvoie le résultat.
"""


def make_exercise(concept, level):
    name = f"{concept}_{level}"
    return {
        "id": name,
        "concept": concept,
        "level": level,
        "prompt": f"Écris {name} qui ajoute {level} à n.",
        "function_name": name,
        "starter": f"def {name}(n):\n    ",
        "tests": [{"args": [1], "expected": 1 + level}, {"args": [10], "expected": 10 + level}],
        "solution": f"def {name}(n):\n    return n + {level}",
    }


@pytest.fixture
def settings(tmp_path):
    concepts = ["alpha", "beta"]
    data_dir = tmp_path / "data"
    (data_dir / "lessons").mkdir(parents=True)
    curriculum = [{"id": item, "title": f"Notion {item}", "objective": f"Comprendre {item}"} for item in concepts]
    exercises = [make_exercise(item, level) for item in concepts for level in (1, 2, 3)]
    (data_dir / "curriculum.json").write_text(json.dumps(curriculum), encoding="utf-8")
    (data_dir / "exercises.json").write_text(json.dumps(exercises), encoding="utf-8")
    for item in concepts:
        (data_dir / "lessons" / f"{item}.md").write_text(LESSON.format(title=item), encoding="utf-8")
    return Settings(
        provider="mock",
        diagnostic_count=2,
        generate_exercises=False,
        data_dir=data_dir,
        profiles_dir=tmp_path / "profiles",
        checkpoint_path=tmp_path / "checkpoints.sqlite",
        traces_dir=tmp_path / "traces",
    )
