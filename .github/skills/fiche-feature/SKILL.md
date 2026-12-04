---
name: fiche-feature
description: Rédige la fiche d'une nouvelle fonctionnalité de GearShare dans
  docs/features/<nom>/fiche.md. À utiliser quand on demande de cadrer, spécifier,
  écrire une spec, décrire ou rédiger la PRD d'une feature, avant tout plan ou tout code.
---

# Rédiger une fiche feature

1. Ne rédige rien tout de suite. Pose d'abord des questions, une série à la fois, sur :
   le problème utilisateur, les acteurs concernés, les cas de refus et ce qui est hors périmètre.
2. Lis le code concerné (`models`, `schemas`, `repositories`, `services`, `routers`, `templates`)
   pour remplir l'évaluation technique. Vérifie le cycle de vie complet des entités liées et
   signale explicitement tout prérequis manquant dans l'existant.
3. Remplis `docs/templates/fiche-feature.md` et écris le résultat dans
   docs/features/<nom>/fiche.md.
4. Dans la section « Options et compromis », propose des options argumentées mais laisse la
   colonne « Décision » vide : c'est à moi de trancher.
5. Chaque user story doit comporter au moins un critère d'acceptation de refus (cas d'échec ou d'interdiction).
6. Les critères d'acceptation décrivent uniquement le comportement attendu côté métier/utilisateur :
   ils ne mentionnent ni route URL, ni code HTTP, ni table SQL, ni détail d'implémentation.
7. Passe le statut de la fiche à `brouillon` tant que je n'ai pas validé les compromis.
