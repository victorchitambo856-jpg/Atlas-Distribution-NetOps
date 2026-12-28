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

## Niveau 1 — Inventaire du campus

1. **À quoi sert le délai maximal ?** Le script utilise `timeout=15` pour limiter l’attente lors de la connexion ou de la lecture. Sans délai, une requête peut rester bloquée indéfiniment si le serveur cesse de répondre.
2. **Que fait `raise_for_status()` ?** Cette méthode déclenche une exception HTTP si le serveur renvoie une erreur 4xx ou 5xx. Lors de mon essai avec un mot de passe incorrect, le serveur a renvoyé 401. Le script a alors affiché « identifiants refusés ».
3. **Pourquoi utiliser `.env` ?** Ce fichier conserve les identifiants en dehors du code et permet de les changer sans modifier le script. Il est exclu du dépôt par `.gitignore`.
4. **Quel risque présente `verify=False` ?** La connexion utilise toujours HTTPS, mais le script ne vérifie plus le certificat du serveur. Un tiers pourrait se faire passer pour le contrôleur et récupérer les identifiants ou le jeton. En production, il faut vérifier le certificat à l’aide d’une autorité de confiance.

## Niveau 2 — Supervision du campus

1. Les trois ressources ont une clé `response`, mais son contenu varie. Pour le réseau, on lit le score global et les compteurs de la mesure. Pour les incidents, chaque entrée décrit un incident et sa priorité. La santé des clients demande le plus de parcours : il faut lire `scoreDetail` puis `scoreCategory.value` pour associer chaque effectif et chaque score au bon type de client.
2. En direct, un rapport utilise cinq requêtes : un POST pour le jeton et quatre GET (inventaire, réseau, clients, incidents). Pour une exécution toutes les cinq minutes, on peut réutiliser un jeton valide, le renouveler à expiration et paralléliser les quatre lectures indépendantes.
3. Avec SNMP, un superviseur peut interroger des compteurs par équipement et recevoir des notifications. Catalyst Center fournit déjà une vue consolidée du campus, avec des scores de santé, les catégories de clients et les incidents priorisés accessibles par API.

Le rapport en direct a donné 100/100, quatre commutateurs joignables, zéro client et aucun incident ouvert. Avec la règle stricte « score inférieur au seuil », 100 ne déclenche pas une alerte au seuil de 100. Le second rapport utilise donc les données enregistrées du kit (75/100) avec le seuil de test fixé à 100. Le seuil normal du script reste 80.

## Niveau 3 — Configuration du routeur IOS XE

1. Le premier PUT a renvoyé 201 Created : le routeur a créé Loopback166. Le second PUT, envoyé à la même URL avec le même corps, a renvoyé 204 No Content : la configuration a été acceptée sans corps de réponse. Une seule interface Loopback166 est configurée avec 10.100.66.1/32. Répéter cette opération produit le même état final : le PUT est idempotent.

2. PUT cible une interface par son nom et crée ou remplace sa configuration. PATCH modifie les champs indiqués. POST permet de demander la création sous la ressource parente ; répéter la même création peut échouer si l’interface existe déjà.
3. Les deux lectures décrivent la même Loopback166 : description « Projet Atlas - etudiant E66 », interface activée, adresse 10.100.66.1/32. RESTCONF a renvoyé du JSON, NETCONF du XML. Les deux utilisent le modèle YANG ietf-interfaces pour l’interface et ietf-ip pour sa configuration IP.
4. En SSH sur cat8000v, la commande `show running-config interface Loopback166` affiche le bloc `interface Loopback166`, la description `Projet Atlas - etudiant E66` et la ligne `ip address 10.100.66.1 255.255.255.255`. La configuration active confirme les lectures RESTCONF et NETCONF.

## Niveau 4 — Datacenter SDN avec ACI

1. Le second déploiement du même modèle a renvoyé HTTP 200. La relecture du tenant Atlas-E66 a retrouvé les cinq mêmes objets aux mêmes emplacements. Ce déploiement est idempotent : on peut le relancer sans créer de doublons.
2. L’EPG db fournit le contrat web-vers-db et l’EPG web le consomme. Le filtre postgresql autorise TCP à destination du port 5432. Une connexion HTTP de web vers db sur le port 80 ne correspond pas au filtre et, avec cette seule politique, elle est bloquée.
3. Dans le tenant Atlas-E66, APIC affiche bd-boutique avec un sous-réseau. La vue Networking relie bd-boutique à vrf-prod. Cela correspond aux objets fvBD et fvCtx du JSON : la relation fvRsCtx du bridge domain désigne vrf-prod.
4. Au niveau 3, le script configure directement une interface sur un routeur. Au niveau 4, le JSON exprime une intention : les serveurs web peuvent joindre la base en TCP sur le port 5432. APIC traduit cette politique en configuration pour les équipements de la fabric.
