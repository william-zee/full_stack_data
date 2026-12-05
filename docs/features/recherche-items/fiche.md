# Recherche d'annonces par mot-clé

**Statut : validée**

## 1. Le problème

À mesure que le catalogue s'étoffe, les personnes qui cherchent un objet précis (par exemple une perceuse ou une guitare) doivent parcourir la liste des annonces manuellement. Il devient plus difficile de trouver rapidement une annonce pertinente.

## 2. L'hypothèse et la métrique

Si GearShare permet de rechercher un mot-clé dans le titre et la description des annonces, alors les visiteurs et les membres retrouveront plus vite les objets qui les intéressent sans parcourir tout le catalogue.

- **Métrique principale :** nombre de recherches effectuées et part des recherches suivies de l'ouverture d'une annonce.
- **À établir avant lancement :** valeurs de référence, fenêtre de mesure et objectif ; aucune donnée de référence n'a été fournie.

## 3. Les utilisateurs concernés

- **Visiteur non connecté :** trouver un objet dans le catalogue sans devoir consulter chaque annonce.
- **Membre connecté, emprunteur ou propriétaire :** trouver une annonce pertinente parmi les objets proposés.

La recherche est accessible sans distinction de connexion ou de rôle.

## 4. User stories et critères d'acceptation

### US-01 — Rechercher une annonce par mot-clé

En tant que personne qui consulte le catalogue, je veux rechercher un mot-clé dans les annonces afin de trouver plus rapidement les objets qui m'intéressent.

- **AC-01.1**
  - **Given** des annonces dont le titre ou la description contient un terme recherché, quelle que soit la casse
  - **When** une personne lance la recherche, connectée ou non
  - **Then** les annonces correspondantes sont affichées.
- **AC-01.2**
  - **Given** une recherche absente, vide ou composée uniquement d'espaces
  - **When** une personne consulte le catalogue
  - **Then** toutes les annonces s'affichent comme avant, sans filtre de recherche.
- **AC-01.3**
  - **Given** une recherche ne correspondant à aucune annonce
  - **When** une personne lance la recherche
  - **Then** aucune annonce n'est affichée et un message indique clairement qu'aucune annonce ne correspond à la recherche.
- **AC-01.4**
  - **Given** un terme de recherche dépassant 100 caractères
  - **When** une personne le soumet
  - **Then** la recherche est refusée et un message d'erreur compréhensible lui est présenté.

## 5. Hors périmètre

- Filtrage par catégorie, disponibilité ou propriétaire, et combinaison de filtres.
- Tri des résultats, notamment par date, note ou ordre alphabétique.
- Recherche dans le nom du prêteur, les avis ou tout champ autre que le titre et la description.
- Recherche floue, tolérance aux fautes, synonymes ou autocomplétion.

## 6. Évaluation technique

### 6.1. Impacts par couche

| Couche | Impact |
|---|---|
| Base de données (tables, contraintes, migration) | Aucun changement de schéma ni migration attendu : le titre et la description sont déjà enregistrés sur les annonces. |
| Modèle métier (règles, où elles sont vérifiées) | Étendre le filtre de recherche existant pour couvrir le titre et la description, sans modifier le cycle de vie des annonces. Appliquer `strip()` à la valeur de `q` ; une recherche absente ou vide après nettoyage ne filtre pas le catalogue. |
| API (routes, codes de statut) | La liste publique accepte déjà un paramètre facultatif `q`. Conserver cette interface, étendre la recherche insensible à la casse aux deux champs et refuser avec `422` les valeurs dont la longueur après `strip()` dépasse 100 caractères. Sans valeur utile, conserver le comportement de liste non filtrée. |
| Autorisation (qui a le droit de quoi) | Aucun changement d'autorisation : la consultation de la liste est publique et la recherche doit rester accessible aux visiteurs comme aux membres connectés. |
| Frontend (écrans, formulaires) | Ajouter un formulaire de recherche sur la page du catalogue, transmettre le terme à l'API, conserver la recherche dans le formulaire après affichage des résultats et présenter le message dédié lorsqu'aucune annonce ne correspond. Afficher une erreur lisible si la recherche dépasse la limite. |
| Prérequis absents de l'existant | Le paramètre `q` est déjà transmis à la couche de données et filtre actuellement le titre seulement. La description n'est pas prise en compte et la longueur n'est pas limitée. Le client API du frontend et la page du catalogue n'exposent pas de recherche ; l'état vide actuel utilise un message générique. Aucun nouveau modèle ou cycle de vie d'annonce n'est nécessaire. |

### 6.2. Risques

- **Sécurité :** borner la longueur de la recherche évite les entrées excessivement longues ; le texte doit être traité comme une valeur de recherche, sans interprétation en HTML par l'interface.
- **Données existantes :** aucune modification des annonces existantes n'est nécessaire ; les annonces dont la description est vide restent recherchables par leur titre.
- **Performance :** une recherche partielle insensible à la casse sur le titre et la description peut devenir coûteuse avec un catalogue important. Mesurer les temps de réponse et réévaluer les index ou la stratégie de recherche si le volume l'exige.

### 6.3. Taille estimée

**S** — Le modèle et l'endpoint de liste existent déjà. Le travail porte sur l'extension du filtre, sa validation et l'ajout du formulaire et des états de résultat dans le frontend, sans migration ni nouveau cycle de vie.

## 7. Options et compromis

| Question | Option A | Option B | Décision et raison |
|---|---|---|---|
| Portée de la recherche | Correspondance partielle insensible à la casse dans le titre et la description ; simple et proche de la recherche déjà amorcée dans le titre. | Recherche par mots entiers avec tokenisation ; résultats potentiellement plus précis, mais règle plus complexe et moins directe. | Option A : correspondance partielle insensible à la casse dans les deux champs. |
| Normalisation des espaces | Ignorer une saisie uniquement composée d'espaces et retirer les espaces de bord avant la recherche ; évite des filtres accidentels. | Ignorer uniquement la chaîne vide et conserver les espaces autour du terme ; préserve exactement la saisie fournie. | Option A : appliquer `strip()` ; `None` ou une valeur vide après nettoyage ne filtre pas. |
| Limite de recherche | Refuser les termes de plus de 100 caractères et expliquer la limite ; préserve le contrat demandé et évite les requêtes disproportionnées. | Tronquer automatiquement au centième caractère ; évite une erreur, mais peut produire des résultats inattendus. | Option A : refuser en HTTP `422` si la longueur après `strip()` dépasse 100 caractères ; ne pas tronquer. |

## 8. MVP et itérations suivantes

- **MVP :** US-01 — recherche insensible à la casse dans le titre et la description, accès public, absence de filtre pour une saisie vide ou composée d'espaces, état vide explicite et refus des termes de plus de 100 caractères.
- **V2 :** aucune évolution définie.
- **Plus tard / backlog :** recherche floue, synonymes, autocomplétion et filtres supplémentaires, si le besoin est confirmé.

## 9. Questions ouvertes

- Quel seuil de volume ou de temps de réponse justifierait une stratégie de recherche ou des index spécialisés ?
