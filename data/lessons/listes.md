# Listes

## L'idée
Une liste est une suite ordonnée et modifiable de valeurs : `notes = [12, 15, 9]`. `append` ajoute un élément à la fin, `len` donne la taille, `in` teste la présence.

## Exemple
```python
def grands(nombres):
    resultat = []
    for n in nombres:
        if n > 10:
            resultat.append(n)
    return resultat
```
La même chose s'écrit en une ligne : `[n for n in nombres if n > 10]`.

## Erreurs fréquentes
- Écrire `resultat = resultat.append(n)` : `append` renvoie `None`.
- Accéder à `elements[-1]` ou `elements[0]` sur une liste vide provoque une `IndexError`.
- Supprimer des éléments d'une liste pendant qu'on la parcourt.
