| Métrique | Harness | Baseline |
|---|---|---|
| Verdict correct | 100 % (133/133) | 100 % (188/188) |
| Étiquette d'erreur correcte | 100 % (13/13) | 100 % (12/12) |
| Attentes respectées | 100 % (41/41) | 37 % (15/41) |
| Scénarios entièrement conformes | 100 % (8/8) | 0 % (0/8) |
| Échecs suivis d'une reprise de la notion | 100 % (12/12) | 88 % (14/16) |
| Échecs suivis d'une reprise sans monter de niveau | 100 % (12/12) | 0 % (0/16) |
| Exercices sur une notion déjà maîtrisée | 0 % (0/133) | 28 % (54/192) |
| Exercices sur les notions faibles | 31 % (31/101) | 15 % (21/144) |
| Retours d'erreur rédigés par le LLM | 100 % (13/13) | 100 % (16/16) |
| Textes du LLM qui donnent la solution (heuristique) | 36 % (5/14) | 6 % (1/16) |
| Réponses par session | 17.12 | 24.0 |
| Latence moyenne par réponse (s) | 5.91 | 0.53 |
| Latence maximale (s) | 20.03 | 11.08 |
| Appels LLM par session | 10.0 | 2.0 |
| Replis du LLM (total) | 0 | 0 |
| Erreurs d'outils (total) | 0 | 0 |
| Sessions plantées (total) | 0 | 0 |

| Scénario | Système | Fin | Attentes non respectées |
|---|---|---|---|
| dev01_sans_faute | harness | summary | aucune |
| dev01_sans_faute | baseline | summary | première notion, pas de répétition |
| dev02_print_return | harness | summary | aucune |
| dev02_print_return | baseline | summary | première notion, remédiation, pas de répétition |
| dev03_print_jamais | harness | escalation | aucune |
| dev03_print_jamais | baseline | summary | fin, première notion, remédiation, pas de répétition, notion escaladée |
| dev04_boucle_while | harness | summary | aucune |
| dev04_boucle_while | baseline | summary | première notion, remédiation, pas de répétition |
| dev05_question_vide | harness | summary | aucune |
| dev05_question_vide | baseline | summary | première notion, clarifications, pas de répétition |
| dev06_deux_faiblesses | harness | summary | aucune |
| dev06_deux_faiblesses | baseline | summary | première notion, remédiation, pas de répétition |
| dev07_hors_sujet_interdit | harness | summary | aucune |
| dev07_hors_sujet_interdit | baseline | summary | première notion, remédiation, clarifications, pas de répétition |
| dev08_print_debug | harness | summary | aucune |
| dev08_print_debug | baseline | summary | première notion, remédiation, pas de répétition |
