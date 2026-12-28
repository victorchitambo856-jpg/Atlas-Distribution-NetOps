# Niveau 3 — Essais d’accès à la sandbox, 28 décembre 2026

- Environnement Catalyst 8000v indiqué Active après actualisation. Identifiants de session revérifiés dans Access Details.
- RESTCONF : GET sur /restconf/data/Cisco-IOS-XE-native:native/hostname puis sur /restconf/ ; réponse HTTP 404, serveur openresty, corps HTML.
- SSH sur le port 22 : connexion au serveur établie, plusieurs invites de mot de passe, puis fermeture avant obtention du prompt IOS XE.
- Ces essais ne permettent pas de conclure à une panne générale de la sandbox. Aucun changement de configuration effectué.
- 12:25:01 GMT : GET /restconf/data/ietf-interfaces:interfaces avec authentification. HTTP 404 Not Found, Server: openresty, Content-Type: text/html; charset=UTF-8.
