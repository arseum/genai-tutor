# Boucle while

## L'idée
`while` répète un bloc tant que sa condition est vraie. On l'utilise quand on ne sait pas à l'avance combien de tours il faudra.
Quelque chose dans le bloc doit finir par rendre la condition fausse.

## Exemple
```python
def moities(n):
    total = 0
    while n > 1:
        n = n // 2
        total += 1
    return total
```
`n` diminue à chaque tour, donc la boucle se termine.

## Erreurs fréquentes
- Oublier de modifier la variable testée : la boucle est infinie et le programme ne s'arrête jamais.
- Se tromper de condition d'arrêt et faire un tour de trop ou de moins.
- Utiliser `/` au lieu de `//` : on obtient des nombres à virgule.
