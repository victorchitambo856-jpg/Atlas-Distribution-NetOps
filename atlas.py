"""Outil NetOps du campus Atlas."""

import argparse

import requests

import datacenter
import inventaire
import routeur
import sante
from commun import ETUDIANT, PLAN_B, executer


def presence_loopback():
    donnees = routeur.lire_ressource("ietf-interfaces:interfaces", "restconf_interfaces.json")
    interfaces = donnees["ietf-interfaces:interfaces"]["interface"]
    return any(interface["name"] == routeur.nom_loopback() for interface in interfaces)


def presence_tenant():
    with requests.Session() as session:
        datacenter.connexion(session)
        return f"Atlas-{ETUDIANT}" in datacenter.lister_tenants(session)


def etat():
    if PLAN_B:
        print("Plan B : état des réponses enregistrées.")
    erreurs = []
    for nom, observer in ((routeur.nom_loopback(), presence_loopback), (f"Atlas-{ETUDIANT}", presence_tenant)):
        try:
            print(f"{nom} : {'présent' if observer() else 'absent'}")
        except (requests.RequestException, SystemExit) as erreur:
            print(f"{nom} : état inconnu")
            erreurs.append(f"{nom} : {erreur}")
    if erreurs:
        raise SystemExit("\n".join(erreurs))


def deployer():
    if PLAN_B:
        print("Plan B : aperçu du déploiement, sans modification de la sandbox.")
        routeur.creer()
        datacenter.deployer()
        return
    existait = presence_loopback()
    routeur.creer()
    routeur.verifier()
    print(f"{routeur.nom_loopback()} : {'déjà là' if existait else 'créée'}, configuration vérifiée")
    existait = presence_tenant()
    datacenter.deployer()
    datacenter.verifier()
    print(f"Atlas-{ETUDIANT} : {'déjà là' if existait else 'créé'}, objets vérifiés")


def nettoyer():
    routeur.supprimer()
    datacenter.supprimer()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commandes = parser.add_subparsers(dest="commande", required=True)
    for nom, action, aide in (
        ("inventaire", inventaire.afficher_inventaire, "Afficher les équipements et exporter inventaire.csv."),
        ("sante", sante.rapport_sante, "Écrire le rapport de santé du campus."),
        ("etat", etat, "Consulter la présence de la loopback et du tenant."),
        ("deployer", deployer, "Configurer puis vérifier la loopback et le tenant."),
        ("nettoyer", nettoyer, "Supprimer la loopback et le tenant de l’étudiant."),
    ):
        commandes.add_parser(nom, help=aide, description=aide).set_defaults(action=action)
    executer(parser.parse_args().action)


if __name__ == "__main__":
    main()
