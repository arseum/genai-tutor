# Tuteur Python adaptatif

Un tuteur qui aide à réviser Python. Il s'adapte aux erreurs de l'élève.
Tout tourne en local avec Ollama. Aucune donnée ne sort de la machine.

## Installer

Il faut [uv](https://docs.astral.sh/uv/) et [Ollama](https://ollama.com).

```bash
ollama pull qwen3:8b
ollama pull nomic-embed-text
uv sync
```

## Lancer

```bash
uv run streamlit run app.py
```

En ligne de commande :

```bash
uv run genai-tutor prenom
```

Dans le terminal, finir chaque réponse par une ligne `FIN`.

La démo est dans `demo.ipynb`. Elle s'ouvre dans PyCharm, IntelliJ ou VS Code.

## Comment ça marche

1. **diagnose** : quelques exercices pour voir le niveau.
2. **explain** : une explication tirée des fiches de cours.
3. **practise** : un exercice.
4. **assess** : des tests notent le code. Le modèle ne note jamais.
5. **adapt** : des règles choisissent la suite.

| Situation | Décision |
|---|---|
| Réussite | exercice plus dur, ou notion suivante |
| Échec | nouvelle explication, niveau plus bas |
| 3 échecs de suite | aller voir l'enseignant |
| Question ou réponse vide | aide, sans pénalité |
| Trop de réponses, ou tout acquis | résumé |

Le modèle sert à trois choses : expliquer, commenter les erreurs et inventer des exercices.
Un exercice inventé est testé avant d'être proposé. S'il échoue, on prend un exercice préparé.

## Où est quoi

| Fichier | Rôle |
|---|---|
| `src/genai_tutor/graph.py` | le workflow LangGraph |
| `src/genai_tutor/adapt.py` | les règles d'adaptation |
| `src/genai_tutor/skills.py` | les 4 skills : expliquer, créer un exercice, noter, résumer |
| `src/genai_tutor/tools.py` | les outils, avec entrées et sorties vérifiées |
| `src/genai_tutor/registry.py` | la liste des outils et des skills |
| `src/genai_tutor/guardrails.py` | ce que l'élève et le modèle n'ont pas le droit de faire |
| `src/genai_tutor/sandbox.py` | exécute le code de l'élève |
| `src/genai_tutor/profile.py` | le niveau de l'élève |
| `src/genai_tutor/session.py` | démarrer, répondre, reprendre |
| `src/genai_tutor/config.py` | tous les réglages |
| `data/` | les notions, les exercices et les fiches |
| `evaluation/` | la comparaison avec une séquence fixe |

## Réglages

Ils sont dans `config.py`. Les principaux :

| Réglage | Défaut | Sens |
|---|---|---|
| `model` | `qwen3:8b` | modèle Ollama |
| `max_steps` | 12 | réponses par session |
| `max_failures` | 3 | échecs avant l'enseignant |
| `mastery_threshold` | 0.7 | score pour dire « acquis » |
| `generate_exercises` | `True` | exercices inventés par le modèle |
| `sandbox_timeout` | 5 | secondes avant de couper le code |

## Fichiers créés à l'usage

- `data/profiles/` : un profil par élève.
- `data/checkpoints.sqlite` : les sessions en cours.
- `traces/` : chaque étape de chaque session.

Git les ignore.

## Tester et évaluer

```bash
uv run pytest
uv run python evaluation/run_eval.py --split dev --provider mock
uv run python evaluation/run_eval.py --split test --provider ollama
uv run python evaluation/eval_generation.py --trials 30
```

Les résultats sont déjà dans `evaluation/results/`. Pour relancer, renommer ou supprimer le dossier concerné.
Protocole et résultats : `evaluation/README.md`.

## Limites

- Le code de l'élève est filtré et limité en temps, mais pas isolé du système. Ne pas exposer l'app sur internet.
- Le modèle donne parfois la solution, ou un conseil faux.
- Il n'y a qu'un exercice préparé par notion et par niveau.
- Les exercices inventés sont parfois mal calibrés.
- L'évaluation utilise des élèves simulés. Elle ne prouve pas qu'un élève apprend mieux.
- Avec le modèle, une réponse peut prendre 20 secondes ou plus.
