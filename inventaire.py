import csv
from pathlib import Path

import requests

from commun import DELAI, PLAN_B, VERIFIER_TLS, executer, param, planb


def jeton():
    """Obtient le jeton qui permettra de lire l'inventaire du campus."""
    if PLAN_B:
        donnees = planb("dnac_token.json")
    else:
        url = param("DNAC_URL").rstrip("/") + "/dna/system/api/v1/auth/token"
        reponse = requests.post(
            url,
            auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
            timeout=DELAI,
            verify=VERIFIER_TLS,
        )
        reponse.raise_for_status()
        donnees = reponse.json()

    token = donnees.get("Token")
    if not isinstance(token, str) or not token.strip():
        raise SystemExit("La réponse ne contient pas de jeton valide.")
    return token


def lire(chemin, token, fichier_planb):
    """Lit la ressource demandée et extrait le champ response."""
    if PLAN_B:
        donnees = planb(fichier_planb)
    else:
        reponse = requests.get(
            param("DNAC_URL").rstrip("/") + chemin,
            headers={"X-Auth-Token": token, "Accept": "application/json"},
            timeout=DELAI,
            verify=VERIFIER_TLS,
        )
        reponse.raise_for_status()
        donnees = reponse.json()
    return donnees["response"]


def equipements(token):
    return lire("/dna/intent/api/v1/network-device", token, "dnac_network_device.json")


def afficher_inventaire():
    appareils = equipements(jeton())
    colonnes = ("Nom", "Adresse IP", "Modèle", "Version", "État")
    champs = ("hostname", "managementIpAddress", "platformId", "softwareVersion", "reachabilityStatus")
    lignes = [[appareil.get(champ) or "-" for champ in champs] for appareil in appareils]
    destination = Path("inventaire.csv")
    with destination.open("w", newline="", encoding="utf-8-sig") as fichier:
        csv.writer(fichier, delimiter=";").writerows([colonnes, *lignes])
    format_ligne = "{:<24} {:<18} {:<22} {:<16} {}"
    print(format_ligne.format(*colonnes))
    for ligne in lignes:
        print(format_ligne.format(*ligne))
    print(f"{len(appareils)} équipement(s) · fichier : {destination}")


if __name__ == "__main__":
    executer(afficher_inventaire)
