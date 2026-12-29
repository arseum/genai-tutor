# Variables et types

## L'idée
Une variable est un nom qui désigne une valeur. Chaque valeur a un type : `int` (entier), `float` (nombre à virgule), `str` (texte), `bool` (vrai ou faux).
On convertit avec `int()`, `float()` et `str()`.

## Exemple
```python
age_texte = "20"
age = int(age_texte)
message = "Tu as " + str(age + 1) + " ans l'an prochain"
```
`//` donne le quotient entier et `%` le reste : `130 // 60` vaut 2 et `130 % 60` vaut 10.

## Erreurs fréquentes
- `"2" + "3"` donne `"23"` : ce sont des textes, il faut les convertir avec `int` avant d'additionner.
- `"Age : " + 20` provoque une `TypeError` : il faut écrire `str(20)`.
- Utiliser un nom avant de l'avoir défini provoque une `NameError`. Python distingue les majuscules : `Age` et `age` sont deux noms différents.
