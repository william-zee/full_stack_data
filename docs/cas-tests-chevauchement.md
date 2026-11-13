# Tests de chevauchement (Ressource : Reservations)

**Décision métier :** Deux réservations "jointives" (l'une finit le jour où l'autre commence) ne sont pas considérées comme un conflit. La condition stricte retenue dans le repository pour détecter un chevauchement est : `(Reservation.date_debut < date_fin) AND (Reservation.date_fin > date_debut)`.

**Créneau existant en base de données :** du 10 au 15 du mois.

| Cas de figure | Créneau demandé | Résultat attendu | Code Obtenu |
| :--- | :--- | :--- | :--- |
| **1. Avant** | 01 au 05 | OK | 201 Created |
| **2. Après** | 20 au 25 | OK | 201 Created |
| **3. Partiel début** | 08 au 12 | CONFLIT | 409 Conflict |
| **4. Partiel fin** | 13 au 18 | CONFLIT | 409 Conflict |
| **5. Englobant** | 05 au 20 | CONFLIT | 409 Conflict |
| **6. Jointif (Fin)** | 15 au 20 | OK | 201 Created |