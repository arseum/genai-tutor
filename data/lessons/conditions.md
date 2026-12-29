# Conditions

## L'idée
`if` exécute un bloc seulement si une condition est vraie. `elif` teste une autre condition, `else` couvre tous les autres cas.
Les comparaisons sont `==`, `!=`, `<`, `>`, `<=` et `>=`. Elles donnent `True` ou `False`.

## Exemple
```python
def categorie(temperature):
    if temperature < 0:
        return "gel"
    elif temperature < 20:
        return "frais"
    else:
        return "chaud"
```
Les conditions sont testées de haut en bas, et la première qui est vraie l'emporte.

## Erreurs fréquentes
- Confondre `=` (affectation) et `==` (comparaison).
- Oublier les deux-points `:` après `if`, `elif` ou `else`, ou mal indenter le bloc.
- Tester les seuils dans le mauvais ordre : si on teste `note >= 10` avant `note >= 16`, le second cas n'est jamais atteint.
- Utiliser `>` alors que la valeur limite doit être incluse avec `>=`.
