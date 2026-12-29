# return et print

## L'idée
`print` affiche une valeur à l'écran pour un humain. `return` renvoie une valeur au code qui a appelé la fonction, qui peut alors la réutiliser.
Une fonction sans `return` renvoie `None`.

## Exemple
```python
def triple(n):
    return n * 3

resultat = triple(4) + 1
print(resultat)
```
`triple(4)` vaut 12, donc `resultat` vaut 13.

## Erreurs fréquentes
- Écrire `print(n * 3)` à la place de `return n * 3` : on voit 12 à l'écran, mais la fonction renvoie `None`.
- Placer du code après `return` : il n'est jamais exécuté, la fonction s'arrête au premier `return`.
- Écrire `return(print(x))` : `print` renvoie `None`, donc la fonction aussi.
