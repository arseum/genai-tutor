MAX_BLOCK_CHARS = 2000


def build_context(concept, profile=None, error=None, exercise=None, answer=None, question=None, sections=()):
    blocks = [("Notion", concept.title), ("Objectif", concept.objective)]
    if profile is not None:
        blocks.append(("Maîtrise estimée (0 à 1)", str(profile.mastery.get(concept.id, 0.5))))
        blocks.append(("Erreurs déjà vues", ", ".join(profile.errors) or "aucune"))
    if error:
        blocks.append(("Erreur observée", error))
    if exercise is not None:
        blocks.append(("Exercice", exercise.prompt))
    if answer:
        blocks.append(("Réponse de l'élève", answer))
    if question:
        blocks.append(("Question de l'élève", question))
    for section in sections:
        blocks.append((f"Source : {section.title}", section.text))
    return "\n\n".join(f"<{title}>\n{text[:MAX_BLOCK_CHARS]}\n</{title}>" for title, text in blocks)
