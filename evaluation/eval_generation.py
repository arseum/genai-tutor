import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path
from statistics import median

from genai_tutor.config import Settings
from genai_tutor.graph import Services
from genai_tutor.provider import make_provider
from genai_tutor.tracer import Tracer

FOLDER = Path(__file__).parent / "results" / "generation"
STEPS = ["accepted", "rejected", "llm_error"]


def run_trial(number, concept, level, services):
    services.tracer = Tracer(FOLDER / "traces" / f"{number:02d}-{concept}-{level}.jsonl")
    start = time.time()
    result = services.skills.call("create_exercise", concept=concept, level=level)
    events = [event for event in services.tracer.events if event["node"] == "create_exercise" and event["event"] in STEPS]
    return {
        "trial": number,
        "concept": concept,
        "level": level,
        "origin": result.origin,
        "attempts": len(events),
        "seconds": round(time.time() - start, 2),
        "problems": [event["reason"] for event in events if event["event"] != "accepted"],
        "exercise": result.exercise.model_dump(),
    }


def summarize(trials):
    total = len(trials)
    valid = [trial for trial in trials if trial["origin"] == "llm"]
    seconds = [trial["seconds"] for trial in trials]
    return {
        "essais": total,
        "valides": len(valid),
        "valides_du_premier_coup": sum(trial["attempts"] == 1 for trial in valid),
        "replis": total - len(valid),
        "tentatives_llm": sum(trial["attempts"] for trial in trials),
        "tentatives_moyennes": round(sum(trial["attempts"] for trial in trials) / total, 2),
        "latence_moyenne": round(sum(seconds) / total, 2),
        "latence_mediane": round(median(seconds), 2),
        "latence_max": max(seconds),
        "valides_par_niveau": Counter(trial["level"] for trial in valid),
        "essais_par_niveau": Counter(trial["level"] for trial in trials),
    }


def main():
    parser = argparse.ArgumentParser(description="Mesure la génération d'exercices")
    parser.add_argument("--trials", type=int, default=30)
    arguments = parser.parse_args()
    if FOLDER.exists():
        sys.exit(f"{FOLDER} existe déjà. Supprime ou renomme ce dossier pour relancer.")
    settings = Settings(profiles_dir=FOLDER / "work")
    services = Services(settings, make_provider(settings), Tracer())
    pairs = [(concept, level) for level in (1, 2, 3) for concept in services.library.concept_ids]
    trials = []
    for number in range(arguments.trials):
        concept, level = pairs[number % len(pairs)]
        trial = run_trial(number, concept, level, services)
        trials.append(trial)
        print(number, concept, level, trial["origin"], trial["attempts"], trial["seconds"], flush=True)
        with open(FOLDER / "trials.jsonl", "a", encoding="utf-8") as file:
            file.write(json.dumps(trial, ensure_ascii=False) + "\n")
    summary = json.dumps(summarize(trials), ensure_ascii=False, indent=2)
    (FOLDER / "metrics.json").write_text(summary, encoding="utf-8")
    print(summary)


if __name__ == "__main__":
    main()
