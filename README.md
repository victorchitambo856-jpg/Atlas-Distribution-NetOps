# Atlas Distribution — outil NetOps

Projet individuel de Victor Uranus Chitambo (E66). L’outil interroge Catalyst Center et configure deux ressources dédiées à l’étudiant : Loopback166 (10.100.66.1/32) sur IOS XE et le tenant Atlas-E66 sur APIC.

## Installation sous Windows

Depuis le répertoire contenant `atlas.py`, utiliser Python 3.10 ou ultérieur. Pour une nouvelle installation :

```powershell
py -3 -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.exemple .env
notepad .env
```

Conserver le fichier `.env` existant lors des utilisations suivantes. Renseigner `ETUDIANT=E66`. Pour un autre étudiant, utiliser le code attribué.

| Variables | Configuration |
|---|---|
| DNAC_URL, DNAC_USER, DNAC_PASSWORD | URL HTTPS de Catalyst Center et identifiants de la sandbox campus. |
| XE_HOST, XE_USER, XE_PASSWORD | Nom d’hôte ou IP du routeur sans préfixe HTTPS et identifiants de la réservation active. Pour une réservation dédiée, connecter le VPN avant le test. |
| XE_RESTCONF_PORT, XE_NETCONF_PORT | Ports fournis par le laboratoire, généralement 443 et 830. |
| APIC_URL, APIC_USER, APIC_PASSWORD | URL HTTPS du contrôleur ACI et identifiants APIC. |
| PLAN_B, VERIFIER_TLS | Utiliser 0 pour PLAN_B en direct. VERIFIER_TLS=1 active la validation des certificats HTTPS ; la valeur 0 est prévue pour les certificats de laboratoire. |

Pour la démonstration, le routeur et APIC doivent être joignables au même moment. Les identifiants restent dans le fichier local ignoré par Git.

## Commandes

```powershell
.\venv\Scripts\python.exe atlas.py -h
.\venv\Scripts\python.exe atlas.py inventaire
.\venv\Scripts\python.exe atlas.py sante
.\venv\Scripts\python.exe atlas.py etat
.\venv\Scripts\python.exe atlas.py deployer
.\venv\Scripts\python.exe atlas.py nettoyer
```

Les deux premières commandes métier produisent `inventaire.csv` (séparateur point-virgule) et `rapport_sante.md` dans le répertoire courant. La commande `etat` lit la présence de chaque ressource. Un état inconnu indique un échec de lecture. La commande `deployer` applique la configuration puis relit l’adresse de la loopback et les cinq objets ACI attendus. La commande `nettoyer` supprime les deux ressources de l’étudiant et accepte leur absence.

## Mode Plan B

Les réponses enregistrées du professeur sont dans `planb/`. Exemple pour un seul lancement :

```powershell
cmd /c "set PLAN_B=1&& .\venv\Scripts\python.exe atlas.py etat"
```

En mode hors ligne, les lectures utilisent ces fichiers fixes. Le déploiement et la suppression donnent un aperçu local ; ils ne modifient ni la sandbox ni les enregistrements. L’inventaire et le rapport sont écrits dans le répertoire courant, y compris en Plan B.

## Démonstration et preuves

Séquence vidéo en direct (5 minutes) : `etat`, `deployer`, `deployer` à nouveau, `etat`, `nettoyer`. Expliquer comment le second déploiement conserve la configuration et comment un nettoyage répété traite les ressources déjà absentes. Les réponses sont dans `REPONSES.md` et les captures sont classées par niveau sous `preuves/`.
