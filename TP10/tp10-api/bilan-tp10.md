# TP 10 - Bilan

## Mesures (etapes 6 et 7)

| Mesure                        | req/s  | mediane   | p95   |
|-------------------------------|--------|-----------|-------|
| Modele charge une seule fois  | 133    | 7.4 ms    | 8.0 ms|
| Modele recharge a chaque appel| 26     | 38.0 ms   | 39.5 ms|
| 1 processus, 20 clients      | 123    | 167.9 ms  | 201.7 ms|
| 2 processus, 20 clients      | 218    | 85.2 ms   | 157.3 ms|

## Securite (etapes 9 a 16)

| Pratique             | Attaque              | Brouillon           | Version securisee    |
|----------------------|----------------------|---------------------|----------------------|
| 1 HTTPS              | espion               | Cle et donnees visibles en clair (X-API-Key: admin) | Octets chiffres, rien de lisible |
| 2 Cle d'API          | dictionnaire         | CLE TROUVEE en 11 essais : 'admin' | Echec : aucune des 14 cles n'a fonctionne (43 car. aleatoires) |
| 3 Secrets            | docker history       | Cle visible dans l'image (ENV API_KEY=k3y-ex3mple-2026) | Aucune cle dans l'image, fournie via --env-file |
| 4 Validation         | entrees piegees      | Accepte tout ou crash 500 (3x200, 3x500) | Refuse tout avec 422 (6x422) |
| 5 Limite de debit    | 100 requetes         | 100x 200 (aucune limite) | 53x200 + 47x429 (60 req/min) |
| 6 Erreurs discretes  | montant = abc        | 500 : 4372 car., chemin, code, bibliotheques | 422 : 151 car., message JSON sans detail interne |
| 7 Sans privileges    | touch dans models/   | root : modele_pirate.pkl cree | app : Permission denied |
| 8 Journal            | lecture des logs     | cle=admin donnees={...} (secret + donnees client) | prediction id=... proba=0.8899 (aucun secret) |
