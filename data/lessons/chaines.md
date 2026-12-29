# Chaînes de caractères

## L'idée
Une chaîne est une suite de caractères qu'on peut parcourir et découper. `texte[0]` est le premier caractère, `texte[-1]` le dernier, `texte[::-1]` la chaîne à l'envers.
Les méthodes `lower()`, `upper()` et `replace()` renvoient une nouvelle chaîne.

## Exemple
```python
def compte_a(texte):
    total = 0
    for lettre in texte.lower():
        if lettre == "a":
            total += 1
    return total
```

## Erreurs fréquentes
- Appeler `texte.lower()` sans récupérer le résultat : une chaîne n'est jamais modifiée sur place.
- `texte[0]` sur une chaîne vide provoque une `IndexError`, alors que la tranche `texte[:1]` renvoie `""`.
- Oublier les majuscules ou les espaces dans une comparaison.
