# Dictionnaires

## L'idée
Un dictionnaire associe des clés à des valeurs : `stock = {"pomme": 3}`. On lit avec `stock["pomme"]` et on écrit avec `stock["poire"] = 2`.
`get(cle, defaut)` renvoie la valeur par défaut si la clé est absente. `items()` parcourt les paires clé et valeur.

## Exemple
```python
def total_stock(stock):
    total = 0
    for article, quantite in stock.items():
        total += quantite
    return total
```

## Erreurs fréquentes
- Lire une clé absente avec `[]` provoque une `KeyError` : utiliser `get` ou tester avec `in`.
- Parcourir le dictionnaire avec `for x in stock` et croire obtenir les valeurs : on obtient les clés.
- Faire `compte[lettre] += 1` alors que la clé n'existe pas encore.
