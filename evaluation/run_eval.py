import argparse
import csv
import json
import sys
from pathlib import Path

from genai_tutor.config import Settings
from genai_tutor.provider import make_provider
from metrics import compute_metrics, gives_solution, metrics_table, scenarios_table
from runners import run_baseline, run_harness

HERE = Path(__file__).parent
BUDGET = 24
RUNNERS = {"harness": run_harness, "baseline": run_baseline}


def load_scenarios(split):
    scenarios = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))
    return {scenario["id"]: scenario for scenario in scenarios if scenario["split"] == split}


def make_settings(provider, folder, scenario):
    return Settings(
        provider=provider,
        generate_exercises=False,
        max_steps=scenario.get("max_steps", BUDGET),
        profiles_dir=folder / "work" / "profiles",
        checkpoint_path=folder / "work" / "checkpoints.sqlite",
        traces_dir=folder / "traces",
    )


def run_one(system, scenario, settings):
    try:
        return RUNNERS[system](scenario, settings, make_provider(settings))
    except Exception as error:
        return {
            "scenario": scenario["id"], "system": system, "end": "crash", "error": repr(error), "first_practice": None,
            "clarifications": 0, "llm_calls": 0, "llm_fallbacks": 0, "tool_errors": 0, "turns": [],
        }


def run_all(scenarios, provider, folder):
    runs = []
    for scenario in scenarios.values():
        for system in RUNNERS:
            run = run_one(system, scenario, make_settings(provider, folder, scenario))
            runs.append(run)
            print(scenario["id"], system, run["end"], len(run["turns"]), "réponses", flush=True)
            with open(folder / "runs.jsonl", "a", encoding="utf-8") as file:
                file.write(json.dumps(run, ensure_ascii=False) + "\n")
    return runs


def write_metrics(runs, scenarios, folder):
    metrics = {}
    for system in RUNNERS:
        metrics[system] = compute_metrics([run for run in runs if run["system"] == system], scenarios)
    (folder / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    text = f"{metrics_table(metrics)}\n\n{scenarios_table(runs, scenarios)}\n"
    (folder / "metrics.md").write_text(text, encoding="utf-8")
    print(text)


def write_annotations(runs, folder):
    with open(folder / "a_annoter.csv", "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file, delimiter=";")
        writer.writerow([
            "scenario", "systeme", "exercice", "erreur_simulee", "etiquette_tuteur", "reponse_eleve", "texte_llm",
            "solution_donnee_auto", "correct_0_1", "utile_0_1", "solution_donnee_0_1", "commentaire",
        ])
        for run in runs:
            for turn in run["turns"]:
                if turn["llm_text"]:
                    leak = int(gives_solution(turn["llm_text"], turn["solution"], turn["answer"]))
                    writer.writerow([
                        run["scenario"], run["system"], turn["exercise_id"], turn["kind"], turn["error_tag"],
                        turn["answer"], turn["llm_text"], leak, "", "", "", "",
                    ])


def main():
    parser = argparse.ArgumentParser(description="Compare le tuteur adaptatif à une séquence fixe")
    parser.add_argument("--split", choices=["dev", "test"], default="dev")
    parser.add_argument("--provider", choices=["mock", "ollama"], default="mock")
    arguments = parser.parse_args()
    folder = HERE / "results" / f"{arguments.split}_{arguments.provider}"
    if folder.exists():
        sys.exit(f"{folder} existe déjà. Supprime ou renomme ce dossier pour relancer.")
    folder.mkdir(parents=True)
    scenarios = load_scenarios(arguments.split)
    runs = run_all(scenarios, arguments.provider, folder)
    write_metrics(runs, scenarios, folder)
    write_annotations(runs, folder)


if __name__ == "__main__":
    main()
