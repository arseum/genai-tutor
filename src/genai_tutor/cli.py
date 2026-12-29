import argparse

from .config import Settings
from .session import TutorSession

END_WORD = "FIN"


def read_answer():
    print(f"\nTa réponse (termine par une ligne {END_WORD}, Ctrl-D pour quitter) :")
    lines = []
    while True:
        line = input()
        if line.strip() == END_WORD:
            return "\n".join(lines)
        lines.append(line)


def parse_settings():
    defaults = Settings()
    parser = argparse.ArgumentParser(prog="genai-tutor", description="Tuteur Python adaptatif")
    parser.add_argument("name", help="nom de l'apprenant")
    parser.add_argument("--provider", choices=["ollama", "mock"], default=defaults.provider)
    parser.add_argument("--model", default=defaults.model)
    parser.add_argument("--max-steps", type=int, default=defaults.max_steps)
    parser.add_argument("--no-generation", action="store_true", help="utilise seulement les exercices curés")
    arguments = parser.parse_args()
    settings = Settings(
        provider=arguments.provider,
        model=arguments.model,
        max_steps=arguments.max_steps,
        generate_exercises=not arguments.no_generation,
    )
    return arguments.name, settings


def main():
    name, settings = parse_settings()
    session = TutorSession(settings)
    try:
        result = session.start(name)
        print(result["text"])
        while not result["finished"]:
            result = session.answer(read_answer())
            print("\n" + result["text"])
    except ValueError as error:
        print(error)
    except (EOFError, KeyboardInterrupt):
        print("\nSession en pause. Relance la commande pour la reprendre.")
    finally:
        session.close()
