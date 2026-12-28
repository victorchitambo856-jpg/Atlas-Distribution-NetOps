"""Gestion du tenant Atlas sur le contrôleur APIC."""
import argparse

import requests

from commun import DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer, numero_etudiant, param, planb


def connexion(session):
    session.verify = VERIFIER_TLS
    if PLAN_B:
        print("Plan B : réponses APIC enregistrées")
        return
    url = param("APIC_URL").rstrip("/")
    identifiants = {"name": param("APIC_USER"), "pwd": param("APIC_PASSWORD")}
    reponse = session.post(
        f"{url}/api/aaaLogin.json",
        json={"aaaUser": {"attributes": identifiants}},
        timeout=DELAI,
    )
    reponse.raise_for_status()
    print(f"Connexion APIC : HTTP {reponse.status_code}")


def lister_tenants(session):
    if PLAN_B:
        donnees = planb("aci_tenants.json")
    else:
        url = param("APIC_URL").rstrip("/")
        reponse = session.get(f"{url}/api/class/fvTenant.json", timeout=DELAI)
        reponse.raise_for_status()
        print(f"Liste des tenants : HTTP {reponse.status_code}")
        donnees = reponse.json()
    return [objet["fvTenant"]["attributes"]["name"] for objet in donnees["imdata"]]


def lister():
    with requests.Session() as session:
        connexion(session)
        noms = lister_tenants(session)
    print(f"Tenants ({len(noms)}) :")
    for nom in sorted(noms):
        print(f"  {nom}")
    tenant = f"Atlas-{ETUDIANT}"
    print(f"{tenant} : {'présent' if tenant in noms else 'absent'}")


def objet_aci(classe, *enfants, **attributs):
    contenu = {"attributes": attributs}
    if enfants:
        contenu["children"] = list(enfants)
    return {classe: contenu}


def modele_tenant():
    vrf = objet_aci("fvCtx", name="vrf-prod")
    domaine = objet_aci(
        "fvBD",
        objet_aci("fvRsCtx", tnFvCtxName="vrf-prod"),
        objet_aci("fvSubnet", ip=f"10.{100 + numero_etudiant()}.1.1/24"),
        name="bd-boutique",
    )
    entree = objet_aci("vzEntry", name="tcp-5432", etherT="ip", prot="tcp",
                       dFromPort="5432", dToPort="5432")
    filtre = objet_aci("vzFilter", entree, name="postgresql")
    sujet = objet_aci("vzSubj", objet_aci("vzRsSubjFiltAtt", tnVzFilterName="postgresql"), name="sql")
    contrat = objet_aci("vzBrCP", sujet, name="web-vers-db")
    groupes = []
    for nom, relation in (("web", "fvRsCons"), ("db", "fvRsProv")):
        groupes.append(objet_aci(
            "fvAEPg",
            objet_aci("fvRsBd", tnFvBDName="bd-boutique"),
            objet_aci(relation, tnVzBrCPName="web-vers-db"),
            name=nom,
        ))
    application = objet_aci("fvAp", *groupes, name="boutique")
    return objet_aci("fvTenant", vrf, domaine, filtre, contrat, application,
                     name=f"Atlas-{ETUDIANT}", descr=f"Projet NetOps, etudiant {ETUDIANT}")


def deployer():
    modele = modele_tenant()
    if PLAN_B:
        print(f"Plan B : modèle Atlas-{ETUDIANT} préparé, aucune requête envoyée.")
        return
    with requests.Session() as session:
        connexion(session)
        url = param("APIC_URL").rstrip("/")
        reponse = session.post(f"{url}/api/mo/uni.json", json=modele, timeout=DELAI)
        reponse.raise_for_status()
        print(f"Atlas-{ETUDIANT} : déployé (HTTP {reponse.status_code})")


def verifier_objets(tenant, donnees):
    attendus = {
        ("fvCtx", "vrf-prod"): "ctx-vrf-prod",
        ("fvBD", "bd-boutique"): "BD-bd-boutique",
        ("fvAEPg", "web"): "ap-boutique/epg-web",
        ("fvAEPg", "db"): "ap-boutique/epg-db",
        ("vzBrCP", "web-vers-db"): "brc-web-vers-db",
    }
    trouves = set()
    for objet in donnees["imdata"]:
        for classe, contenu in objet.items():
            attributs = contenu["attributes"]
            nom = attributs.get("name", "")
            print(f"  {classe}  {nom}")
            chemin = attendus.get((classe, nom))
            if chemin and attributs.get("dn") == f"uni/tn-{tenant}/{chemin}":
                trouves.add((classe, nom))
    manquants = [nom for classe, nom in attendus if (classe, nom) not in trouves]
    if manquants:
        raise SystemExit(f"{tenant} : objets manquants : {', '.join(manquants)}")
    print(f"{tenant} : 5 objets attendus vérifiés")


def verifier():
    if PLAN_B:
        print("Plan B : lecture de l'exemple enregistré Atlas-E07")
        verifier_objets("Atlas-E07", planb("aci_tenant_contenu.json"))
        return
    tenant = f"Atlas-{ETUDIANT}"
    with requests.Session() as session:
        connexion(session)
        url = param("APIC_URL").rstrip("/")
        reponse = session.get(
            f"{url}/api/mo/uni/tn-{tenant}.json",
            params={"query-target": "subtree", "target-subtree-class": "fvCtx,fvBD,fvAEPg,vzBrCP"},
            timeout=DELAI,
        )
        reponse.raise_for_status()
        verifier_objets(tenant, reponse.json())


def supprimer():
    tenant = f"Atlas-{ETUDIANT}"
    if PLAN_B:
        print(f"Plan B : aperçu local de la suppression de {tenant}.")
        return
    with requests.Session() as session:
        connexion(session)
        if tenant not in lister_tenants(session):
            print(f"{tenant} : déjà absent")
            return
        url = param("APIC_URL").rstrip("/")
        reponse = session.delete(f"{url}/api/mo/uni/tn-{tenant}.json", timeout=DELAI)
        reponse.raise_for_status()
        print(f"{tenant} : DELETE HTTP {reponse.status_code}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = {"lister": lister, "deployer": deployer, "verifier": verifier, "supprimer": supprimer}
    parser.add_argument("action", nargs="?", choices=actions)
    arguments = parser.parse_args()
    if arguments.action:
        executer(actions[arguments.action])
    else:
        for action in (lister, deployer, verifier):
            executer(action)
