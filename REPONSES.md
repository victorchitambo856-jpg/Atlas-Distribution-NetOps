# Réponses du projet Atlas — E66



## Niveau 0 — Requête sans jeton



Avec un jeton valide, Catalyst Center renvoie la liste des équipements.

Sans l’en-tête `X-Auth-Token`, la même requête renvoie `401 Unauthorized`.

## Niveau 0 - Lecture d’un équipement par son nom

- **Méthode** : GET, pour lire les informations d’un équipement.
- **URL** : `https://sandboxdnac.cisco.com/dna/intent/api/v1/network-device?hostname=sw1`. Le paramètre `hostname` filtre la recherche.
- **En-têtes** : `X-Auth-Token` transmet le jeton obtenu à la connexion. `Accept: application/json` demande une réponse JSON.
- **Code HTTP** : 200 OK indique que la lecture a réussi.
- **Corps de la réponse** : dans la liste `response`, l’équipement a pour `hostname` la valeur `sw1`, pour `managementIpAddress` la valeur `10.10.20.175` et pour `reachabilityStatus` la valeur `Reachable`.

## Authentification et codes HTTP

La requête `POST /dna/system/api/v1/auth/token` utilise Basic Auth sur HTTPS. Le contrôleur vérifie les identifiants et émet un jeton. On utilise POST car on demande l’émission d’un jeton. GET sert à lire une ressource.

Pour consulter l’inventaire, Postman envoie le jeton dans l’en-tête `X-Auth-Token`. Si le jeton expire, la prochaine requête protégée renvoie `401 Unauthorized`. Je relance la requête d’authentification puis je réessaie la lecture avec le nouveau jeton.

| Code | Signification |
|---|---|
| 200 OK | La requête a réussi. |
| 201 Created | Le serveur a créé une ressource. |
| 204 No Content | La requête a réussi et la réponse ne contient pas de corps. |
| 401 Unauthorized | L’authentification est absente ou invalide. |
| 404 Not Found | Le serveur ne trouve pas la ressource demandée. |

## Nombre et disponibilité des équipements

Lors de la consultation de l’inventaire, le campus comptait quatre commutateurs : sw1, sw2, sw3 et sw4. Catalyst Center indiquait Reachable pour chacun (4 sur 4). Nombre de commutateurs injoignables : zéro.

Dans le JSON de la requête 2 (« Lister les équipements »), la clé `response` contient la liste des équipements. Trois champs sont `hostname` (nom), `managementIpAddress` (adresse IP de gestion) et `reachabilityStatus` (état de joignabilité).
