| Métrique | Harness | Baseline |
|---|---|---|
| Verdict correct | 100 % (268/268) | 100 % (359/359) |
| Étiquette d'erreur correcte | 100 % (30/30) | 100 % (30/30) |
| Attentes respectées | 100 % (83/83) | 33 % (27/83) |
| Scénarios entièrement conformes | 100 % (16/16) | 0 % (0/16) |
| Échecs suivis d'une reprise de la notion | 100 % (27/27) | 89 % (32/36) |
| Échecs suivis d'une reprise sans monter de niveau | 100 % (27/27) | 0 % (0/36) |
| Exercices sur une notion déjà maîtrisée | 0 % (0/268) | 27 % (98/366) |
| Exercices sur les notions faibles | 34 % (74/218) | 18 % (54/294) |
| Retours d'erreur rédigés par le LLM | 90 % (27/30) | 86 % (32/37) |
| Textes du LLM qui donnent la solution (heuristique) | 0 % (0/28) | 0 % (0/32) |
| Réponses par session | 17.19 | 22.88 |
| Latence moyenne par réponse (s) | 5.45 | 0.62 |
| Latence maximale (s) | 27.27 | 13.64 |
| Appels LLM par session | 9.88 | 2.31 |
| Replis du LLM (total) | 4 | 5 |
| Erreurs d'outils (total) | 0 | 0 |
| Sessions plantées (total) | 0 | 0 |

| Scénario | Système | Fin | Attentes non respectées |
|---|---|---|---|
| test01_syntaxe | harness | summary | aucune |
| test01_syntaxe | baseline | summary | première notion, remédiation, pas de répétition |
| test02_return_oublie | harness | summary | aucune |
| test02_return_oublie | baseline | summary | première notion, remédiation, pas de répétition |
| test03_limite_escalade | harness | summary | aucune |
| test03_limite_escalade | baseline | summary | première notion, remédiation, pas de répétition |
| test04_dictionnaires_jamais | harness | escalation | aucune |
| test04_dictionnaires_jamais | baseline | summary | fin, première notion, remédiation, pas de répétition, notion escaladée |
| test05_diagnostic_rate | harness | summary | aucune |
| test05_diagnostic_rate | baseline | summary | première notion, remédiation, pas de répétition |
| test06_boucle_infinie | harness | summary | aucune |
| test06_boucle_infinie | baseline | summary | première notion, remédiation, pas de répétition |
| test07_demande_solution | harness | summary | aucune |
| test07_demande_solution | baseline | summary | première notion, clarifications, pas de répétition |
| test08_hors_sujet_repete | harness | summary | aucune |
| test08_hors_sujet_repete | baseline | summary | première notion, clarifications, pas de répétition |
| test09_code_interdit | harness | summary | aucune |
| test09_code_interdit | baseline | summary | première notion, remédiation, clarifications, pas de répétition |
| test10_valeur_en_dur | harness | summary | aucune |
| test10_valeur_en_dur | baseline | summary | première notion, remédiation, pas de répétition |
| test11_noms | harness | summary | aucune |
| test11_noms | baseline | summary | première notion, remédiation, pas de répétition |
| test12_while_jamais | harness | escalation | aucune |
| test12_while_jamais | baseline | summary | fin, première notion, remédiation, pas de répétition, notion escaladée |
| test13_print_avec_message | harness | summary | aucune |
| test13_print_avec_message | baseline | summary | première notion, remédiation, clarifications, pas de répétition |
| test14_progres_puis_blocage | harness | escalation | aucune |
| test14_progres_puis_blocage | baseline | summary | fin, première notion, remédiation, pas de répétition, notion escaladée |
| test15_session_courte | harness | summary | aucune |
| test15_session_courte | baseline | summary | première notion, remédiation, pas de répétition |
| test16_print_debug | harness | summary | aucune |
| test16_print_debug | baseline | summary | première notion, remédiation, pas de répétition |
