# Boucle for

## L'idée
`for` répète un bloc pour chaque élément d'une séquence. `range(a, b)` produit les entiers de `a` à `b - 1`.

## Exemple
```python
def somme_carres(n):
    total = 0
    for i in range(1, n + 1):
        total += i * i
    return total
```
On initialise un accumulateur avant la boucle, on le met à jour dedans et on le renvoie après.

## Erreurs fréquentes
- Écrire `range(1, n)` en pensant inclure `n` : il faut `range(1, n + 1)`.
- Placer `return` à l'intérieur de la boucle : la fonction s'arrête au premier tour.
- Remettre l'accumulateur à zéro à l'intérieur de la boucle.
